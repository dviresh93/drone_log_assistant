# server.py
import logging
import os
import yaml
import json
from flask import Flask, request, jsonify, Response, send_file
from flask_cors import CORS
from pyulog import ULog
from collections import OrderedDict
import glob
from datetime import datetime, timedelta
import traceback
from typing import Dict, Any, List, Optional, Tuple, Union
import threading
import time
import subprocess
import signal
import json
from functools import lru_cache

from modules.process_ulog_callback import ProcessUlogCallback
from config.ulg_app_thr.constants import LOG_DIR, LOG_FILE_PATTERN
from modules.agents.streaming_orchestrator import StreamingOrchestrator

class UlogApiGateway:
    def __init__(self): 
        # Configure logging
        logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s') 
        
        # Configure Flask app
        self.app = Flask(__name__)
        CORS(self.app)
        self.logger = logging.getLogger(__name__)
        
        # Setup dedicated frontend logger
        self.setup_frontend_logger()
        self.last_processed_data = None
        self.base_log_parser_module=None
        self.model_ready = True  # Assume model is ready by default
        self.model_loading = False
        self.model_error = False
        self.model_thread = None
        self.model_load_start_time = None
        self.model_load_timeout = 600  # 10 minutes timeout for model loading
        self.optimized_model_name = None
        self.auto_summary_status = "idle"  # idle, generating, completed, failed
        self.auto_summary_result = None
        self.auto_summary_error = None
        
        # Set up data directory first
        self.data_dir = os.environ.get("DATA_DIR", os.path.join(os.path.dirname(__file__), "data"))
        os.makedirs(self.data_dir, exist_ok=True)
        
        # Initialize streaming orchestrator (single source of truth)
        self.logger.info("[INIT] Starting StreamingOrchestrator initialization")
        self.streaming_orchestrator = StreamingOrchestrator()
        
        # Flight ID to Orchestration ID mapping for unified chat system
        self.flight_to_orchestration_mapping = {}
        
        self.logger.info("StreamingOrchestrator initialized")
        
    def setup_frontend_logger(self):
        """Setup dedicated logger for frontend logs"""
        # Create logs directory if it doesn't exist
        logs_dir = os.path.join(os.path.dirname(__file__), "logs")
        os.makedirs(logs_dir, exist_ok=True)
        
        # Create frontend logger
        self.frontend_logger = logging.getLogger('frontend')
        self.frontend_logger.setLevel(logging.DEBUG)
        
        # Create file handler for frontend logs
        frontend_log_file = os.path.join(logs_dir, 'frontend.log')
        frontend_handler = logging.FileHandler(frontend_log_file)
        frontend_handler.setLevel(logging.DEBUG)
        
        # Create formatter
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        frontend_handler.setFormatter(formatter)
        
        # Add handler to logger
        self.frontend_logger.addHandler(frontend_handler)
        
        self.logger.info(f"Frontend logging initialized: {frontend_log_file}")
        
        # Initialize model status flags
        self.model_ready = True  # Assume model is ready by default
        self.model_loading = False
        self.model_error = False
        
        # Thread pool no longer needed - unified workflow handles async processing
        
        # Test the LLM client to ensure it's working
        try:
            # Get the LLM client
            self.get_llm_client()
        except Exception as e:
            self.logger.error(f"Error initializing LLM client: {str(e)}")
            self.model_ready = False
            self.model_error = True
        
        # Start model loading in background
        self.start_model_pull_thread()
        
        # Register routes
        self._register_routes()

    def start_model_pull_thread(self):
        """Start a background thread to pull and optimize the Ollama model with timeout"""
        def pull_model_task():
            self.model_loading = True
            self.model_load_start_time = datetime.now()
            self.logger.info(f"Starting model pull in background thread at {self.model_load_start_time}")
            
            try:
                # First pull the model
                process = subprocess.Popen(
                    ["python", "scripts/pull_ollama_model.py"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )
                
                # Monitor the process with timeout
                while process.poll() is None:
                    # Check if we've exceeded the timeout
                    if self.model_load_start_time is not None:
                        elapsed_time = datetime.now() - self.model_load_start_time
                        if elapsed_time.total_seconds() > self.model_load_timeout:
                            self.logger.error(f"Model pull timed out after {elapsed_time.total_seconds()} seconds")
                            process.terminate()
                            try:
                                process.wait(timeout=30)
                            except subprocess.TimeoutExpired:
                                process.kill()
                                self.logger.error("Had to force kill the model pull process")
                            
                            self.model_error = "Model loading timed out"
                            self.model_loading = False
                            return
                    
                    time.sleep(1)
                
                # Check pull result
                if process.returncode != 0:
                    stdout, stderr = process.communicate()
                    self.logger.error(f"Model pull failed: {stderr}")
                    self.model_error = f"Model pull failed: {stderr}"
                    self.model_loading = False
                    return
                
                self.logger.info("Model pull completed, now optimizing model")
                
                # Now optimize the model
                model = os.environ.get("OLLAMA_MODEL", "llama3.2:3b")
                base_url = os.environ.get("OLLAMA_BASE_URL", "http://ollama:11434")
                
                # Create a Modelfile with optimized parameters
                modelfile = f"""
FROM {model}
PARAMETER num_ctx 2048
PARAMETER num_gpu 1
PARAMETER num_thread 4
PARAMETER repeat_penalty 1.1
PARAMETER top_k 40
PARAMETER top_p 0.9
"""
                optimized_name = f"{model}-optimized"
                
                try:
                    import requests
                    response = requests.post(
                        f"{base_url}/api/create",
                        json={
                            "name": optimized_name,
                            "modelfile": modelfile
                        },
                        timeout=300  # 5 minutes timeout
                    )
                    
                    if response.status_code == 200:
                        self.logger.info(f"Successfully created optimized model: {optimized_name}")
                        self.optimized_model_name = optimized_name
                    else:
                        self.logger.warning(f"Failed to create optimized model: {response.status_code} - {response.text}")
                        self.logger.info("Will use the standard model instead")
                except Exception as e:
                    self.logger.warning(f"Error optimizing model: {str(e)}")
                    self.logger.info("Will use the standard model instead")
                
                # Mark model as ready
                self.model_ready = True
                self.model_loading = False
                
                # Calculate final elapsed time for logging
                final_elapsed_time = datetime.now() - self.model_load_start_time if self.model_load_start_time else None
                if final_elapsed_time:
                    self.logger.info(f"Model loading completed successfully after {final_elapsed_time.total_seconds()} seconds")
                else:
                    self.logger.info("Model loading completed successfully")
            
            except Exception as e:
                self.logger.error(f"Error during model pull: {str(e)}", exc_info=True)
                self.model_error = f"Error during model loading: {str(e)}"
                self.model_loading = False
            
            finally:
                # Log memory usage after model loading
                try:
                    import psutil
                    process = psutil.Process(os.getpid())
                    memory_info = process.memory_info()
                    self.logger.info(f"Memory usage after model loading: {memory_info.rss / 1024 / 1024:.2f} MB")
                except ImportError:
                    self.logger.info("psutil not installed, skipping memory usage logging")
        
        self.model_thread = threading.Thread(target=pull_model_task)
        self.model_thread.daemon = True  # Make thread a daemon so it exits when main thread exits
        self.model_thread.start()

    def _register_routes(self):
        self.app.route('/upload', methods=['POST'])(self.main_function)
        self.app.route('/download_app_log', methods=['GET'])(self.download_app_log)
        self.app.route('/download_batch_log', methods=['GET'])(self.download_batch_log)
        self.app.route('/download_param_diff', methods=['GET'])(self.download_param_diff)
        self.app.route('/get_ai_summary_stream', methods=['GET'])(self.get_ai_summary_stream)
        self.app.route('/landing_page_content', methods=['GET'])(self.get_landing_page_content)
        self.app.route('/api/chat/<flight_id>/message', methods=['POST'])(self.chat_message_endpoint)
        self.app.route('/api/chat/<flight_id>/stream', methods=['POST'])(self.chat_stream_endpoint)
        self.app.route('/health', methods=['GET'])(self.health_check)
        self.app.route('/model_status', methods=['GET'])(self.model_status)
        self.app.route('/admin/llm_logs', methods=['GET'])(self.view_llm_logs)
        self.app.route('/get_ai_summary_status', methods=['GET'])(self.get_ai_summary_status)
        self.app.route('/get_model_info', methods=['GET'])(self.get_model_info)
        self.app.route('/api/frontend_log', methods=['POST'])(self.frontend_log_endpoint)
        self.app.route('/api/frontend_logs', methods=['GET'])(self.view_frontend_logs)
        
        # New streaming orchestration endpoints
        self.app.route('/api/orchestration/<orchestration_id>/stream', methods=['GET'])(self.get_orchestration_stream)
        self.app.route('/api/orchestration/<orchestration_id>/chat', methods=['POST'])(self.orchestration_chat_endpoint)
        self.app.route('/api/orchestrations', methods=['GET'])(self.list_orchestrations)

    def _load_yaml_config(self, file_path):
        """Load YAML configuration file"""
        try:
            with open(file_path, 'r') as file:
                return yaml.safe_load(file)
        except Exception as e:
            self.logger.error(f"Error loading config file {file_path}: {e}")
            return None
    
    def get_landing_page_content(self):
        """Serve landing page content from configuration"""
        try:
            self.logger.info("Loading landing page content")
            file_path = os.path.join("config", "landing_page_content.yaml")
            config = self._load_yaml_config(file_path)
            
            if not config:
                return jsonify({"error": "Could not load landing page configuration"}), 500
            
            # Add supported versions from drone threshold files
            supported_versions = {}
            
            # Get Astro supported versions
            astro_path = os.path.join("config", "drone_thresholds", "astro.yaml")
            astro_config = self._load_yaml_config(astro_path)
            if astro_config and "fw_version" in astro_config:
                supported_versions["Astro"] = astro_config["fw_version"]
            
            # Get Alta supported versions
            alta_path = os.path.join("config", "drone_thresholds", "altax.yaml")
            alta_config = self._load_yaml_config(alta_path)
            if alta_config and "fw_version" in alta_config:
                supported_versions["AltaX"] = alta_config["fw_version"]
            
            config["supported_versions"] = supported_versions
            return jsonify(config)
            
        except Exception as e:
            self.logger.error(f"Error getting landing page content: {str(e)}", exc_info=True)
            return jsonify({"error": f"Failed to load landing page content: {str(e)}"}), 500

    def display_results_to_webpage(self, output):
        return Response(output, content_type='text/plain')

    def download_app_log(self):
        self.logger.debug("=== Starting download_app_log ===")
        try:
            # Get list of files in the log directory
            log_dir = "logs/ulog_parser_app_report/"
            files = glob.glob(f"{log_dir}/*.txt")
            
            if not files:
                self.logger.error("No log files found")
                return "No log files available", 404
                
            # Get the most recent file
            latest_file = max(files, key=os.path.getctime)
            self.logger.debug(f"Latest log file: {latest_file}")
            self.base_log_parser_module.log_files = latest_file
            
            
            # Add cache control headers to prevent caching
            response = send_file(
                latest_file,
                mimetype='text/plain',
                as_attachment=True,
                download_name=os.path.basename(latest_file)
            )
            response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
            # Don't add AI summary to headers
            # response.headers["X-AI-Summary"] = ai_summary
            
            self.logger.debug("Successfully prepared file for download")
            return response
            
        except Exception as e:
            self.logger.error(f"Error in download_app_log: {str(e)}", exc_info=True)
            return str(e), 500

    def _get_latest_file(self, directory: str = LOG_DIR, pattern: str = LOG_FILE_PATTERN) -> Optional[str]:
        """
        Get the most recent file matching the pattern in the directory.
        
        Args:
            directory: Directory to search in (defaults to LOG_DIR)
            pattern: File pattern to match (defaults to LOG_FILE_PATTERN)
            
        Returns:
            Path to the latest file or None if no files found
        """
        self.logger.info(f"Looking for files in: {directory}")
        
        if not os.path.exists(directory):
            self.logger.warning(f"Directory {directory} does not exist")
            return None
            
        files = glob.glob(f"{directory}/{pattern}")
        self.logger.info(f"Found {len(files)} files")
        
        if not files:
            self.logger.warning(f"No files found matching {pattern} in {directory}")
            return None
            
        latest_file = max(files, key=os.path.getctime)
        self.logger.info(f"Latest file: {latest_file}")
        return latest_file
    
    def download_batch_log(self) -> Union[Response, Tuple[Response, int]]:
        """
        Download the most recent batch log file.
        
        Returns:
            The log file as an attachment or error response
        """
        try:
            # Use the utility method to get the latest file
            log_file_path = self._get_latest_file()
            
            if not log_file_path:
                return jsonify({'error': 'No batch log files found'}), 404
                
            if os.path.exists(log_file_path):
                self.base_log_parser_module.log_files = log_file_path
                
                # Create response without AI summary in headers
                response = send_file(
                    log_file_path,
                    as_attachment=True,
                    download_name=os.path.basename(log_file_path)
                )
                return response
            else:
                return jsonify({'error': 'Log file not found'}), 404
                
        except Exception as e:
            self.logger.error(f"Error downloading batch log: {str(e)}", exc_info=True)
            return jsonify({'error': f'An error occurred while downloading the batch log: {str(e)}'}), 500
    

    def get_ai_summary_stream(self):
        """Get AI-generated summary with streaming response"""
        from flask import Response
        import json
        
        if not self.model_ready:
            status_message = "Model is still loading" if self.model_loading else "Model failed to load"
            if self.model_error:
                status_message = self.model_error
                
            def error_stream():
                yield f"data: {json.dumps({'error': True, 'message': f'LLM model is not available: {status_message}'})}\n\n"
            
            return Response(error_stream(), mimetype='text/event-stream')
        
        # Extract request parameters before entering the generator
        report_type = request.args.get('report_type', 'detailed')
        self.logger.info(f"Starting streaming AI summary with report_type: {report_type}")
        
        def generate_stream():
            try:
                # Send an immediate test chunk to verify streaming works
                test_chunk = {"chunk": "Starting analysis...", "test": True}
                yield f"data: {json.dumps(test_chunk)}\n\n"
                self.logger.info("📡 Sent test chunk")
                
                # Small delay to test if the frontend receives the test chunk
                import time
                time.sleep(1)
                
                # Create summarize agent and generate streaming summary
                from modules.llm.summarize_ai_agent import SummarizeUlogAgent
                summarize_agent = SummarizeUlogAgent(self.base_log_parser_module)
                
                for chunk_data in summarize_agent.generate_summary_stream(report_type=report_type):
                    sse_data = f"data: {json.dumps(chunk_data)}\n\n"
                    self.logger.info(f"📡 Sending SSE: {sse_data[:100]}...")
                    yield sse_data
                    
            except Exception as e:
                self.logger.error(f"Error in streaming AI summary: {str(e)}", exc_info=True)
                yield f"data: {json.dumps({'error': f'Error generating AI summary: {str(e)}'})}\n\n"
        
        from flask import stream_template
        
        response = Response(generate_stream(), mimetype='text/event-stream')
        response.headers['Cache-Control'] = 'no-cache'
        response.headers['Connection'] = 'keep-alive'
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
        response.headers['X-Accel-Buffering'] = 'no'
        response.headers['Content-Type'] = 'text/event-stream; charset=utf-8'
        # Disable buffering
        response.implicit_sequence_conversion = False
        return response

    def _log_response_preview(self, response: Any) -> None:
        """
        Create a safe preview of potentially large responses for logging.
        
        Args:
            response: The response to preview
        """
        if isinstance(response, str):
            preview = response[:100] + "..." if len(response) > 100 else response
        elif isinstance(response, dict):
            preview = str(list(response.keys()))
        else:
            preview = str(type(response))
        
        self.logger.info(f"Received AI summary: {preview}")

    def download_param_diff(self):
        try:
            if self.last_processed_data is None:
                self.logger.debug("No data has been processed yet")
                return jsonify({'error': 'No data has been processed yet'}), 400

            for result in self.last_processed_data:
                if result.get('key') == 'Param Diff check':
                    file_path = result.get('value', {}).get('value', {}).get('Download Report')
                    
                    if file_path and os.path.exists(file_path):
                        original_filename = os.path.basename(file_path)
                        return send_file(
                            file_path,
                            as_attachment=True,
                            download_name=original_filename
                        )

            return jsonify({'error': 'Parameter difference file not found'}), 404

        except Exception as e:
            self.logger.error(f"Error in download_param_diff: {str(e)}")
            return jsonify({'error': f'An error occurred while downloading the file: {str(e)}'}), 500

    def process_uploaded_files(self, request):
        all_files = []
        
        # Get direct file uploads
        direct_files = request.files.getlist('customerLog')
        all_files.extend(direct_files)
        
        # Handle uploaded directories
        for file_obj in request.files.getlist('customerLog'):
            if file_obj.filename.endswith('/'):  # It's a directory
                directory_path = file_obj.filename
                # Recursively get all .ulg files from the directory
                for root, dirs, files in os.walk(directory_path):
                    for file in files:
                        if file.endswith('.ulg'):
                            file_path = os.path.join(root, file)
                            all_files.append(file_path)
        
        return all_files

    def main_function(self):
        try:
            files = self.process_uploaded_files(request)

            if len(files) == 1:
                process_ulog_data = ProcessUlogCallback(
                    processing_mode="single", 
                    ulog_files=files
                )
            else:
                process_ulog_data = ProcessUlogCallback(
                    processing_mode="batch", 
                    ulog_files=files 
                )
                
            results, self.base_log_parser_module = process_ulog_data.get_results()
            with open('results.txt', 'w') as file:
                file.write(str(results))
            
            self.last_processed_data = results
            
            # Generate a flight ID for tracking
            flight_id = f"flight-{int(time.time() * 1000)}-{hash(str(results)) % 100000}"
            
            # Start autonomous orchestration (replaces manual workflow)
            self.logger.info(f"[ORCHESTRATION] Starting autonomous orchestration for flight {flight_id}")
            orchestration_id = self.streaming_orchestrator.start_orchestration(
                flight_id=flight_id,
                processed_results=results,
                base_log_parser_module=self.base_log_parser_module
            )
            
            # Store the flight_id → orchestration_id mapping for unified chat
            self.flight_to_orchestration_mapping[flight_id] = orchestration_id
            self.logger.info(f"[ORCHESTRATION] Mapped flight {flight_id} to orchestration {orchestration_id}")
            
            # Return results immediately with orchestration metadata
            results_with_metadata = results.copy() if isinstance(results, list) else results
            if isinstance(results_with_metadata, list):
                results_with_metadata.append({
                    "key": "_orchestration_metadata", 
                    "value": {
                        "flight_id": flight_id,
                        "orchestration_id": orchestration_id,
                        "orchestration_status": "started",
                        "stream_endpoint": f"/api/orchestration/{orchestration_id}/stream",
                        "chat_endpoint": f"/api/chat/{flight_id}/message",  # Use unified chat endpoint
                        "autonomous_agents": True
                    }
                })
            
            self.logger.info(f"[ORCHESTRATION] Upload complete, orchestration {orchestration_id} started")
            return jsonify(results_with_metadata)
                
        except Exception as e:
            self.logger.error(f'Error in upload route: {str(e)}', exc_info=True)
            return jsonify({'error': str(e)}), 500


    def get_ai_summary_status(self):
        """Get the status of auto-generated AI summary from workflow"""
        try:
            summary_status = self.chat_manager.get_ai_summary_status()
            return jsonify(summary_status)
        except Exception as e:
            self.logger.error(f"Error getting AI summary status: {str(e)}", exc_info=True)
            return jsonify({
                "status": "error",
                "result": None,
                "error": str(e)
            })

    def chat_history_endpoint(self, flight_id):
        """Get chat history for a specific flight from unified workflow state"""
        try:
            messages, has_more = self.chat_manager.get_chat_history(flight_id)
            
            return jsonify({
                'messages': messages,
                'has_more': has_more
            })
        except Exception as e:
            self.logger.error(f"Error getting chat history for flight {flight_id}: {str(e)}", exc_info=True)
            return jsonify({"error": f"Failed to load chat history: {str(e)}"}), 500
            
    def chat_message_endpoint(self, flight_id):
        """Unified chat endpoint that uses orchestration context when available"""
        self.logger.info(f"[UNIFIED_CHAT] Chat message endpoint called for flight_id: {flight_id}")
        
        if not self.model_ready:
            status_message = "I'm still loading my knowledge" if self.model_loading else "I couldn't load my knowledge base"
            if self.model_error:
                status_message = "I encountered an error while loading"
                
            self.logger.info(f"[UNIFIED_CHAT] Model not ready, returning error: {status_message}")
            return jsonify({
                "error": True,
                "message": f"LLM model is not available",
                "response": f"{status_message}. Please try again later."
            })
        
        try:
            data = request.json
            message = data.get('message')
            
            if not message:
                self.logger.error(f"[UNIFIED_CHAT] No message provided in request")
                return jsonify({"error": "No message provided"}), 400
            
            self.logger.info(f"[UNIFIED_CHAT] Processing chat message for flight {flight_id}: {message[:100]}...")
            
            # Check if there's an active orchestration for this flight
            orchestration_id = self.flight_to_orchestration_mapping.get(flight_id)
            
            if orchestration_id:
                self.logger.info(f"[UNIFIED_CHAT] Found orchestration {orchestration_id} for flight {flight_id}, using orchestration context")
                # Use orchestration system (has AI summary context)
                response_data = self.streaming_orchestrator.process_chat_message(orchestration_id, message)
                response_data["context_source"] = "orchestration"
                response_data["has_summary_context"] = True
            else:
                self.logger.info(f"[UNIFIED_CHAT] No orchestration found for flight {flight_id}, creating new orchestration")
                # Create new orchestration for this flight if none exists
                # This handles cases where chat is initiated without file upload
                orchestration_id = self.streaming_orchestrator.create_chat_only_orchestration(flight_id)
                self.flight_to_orchestration_mapping[flight_id] = orchestration_id
                response_data = self.streaming_orchestrator.process_chat_message(orchestration_id, message)
                response_data["context_source"] = "orchestration"
                response_data["has_summary_context"] = False
            
            self.logger.info(f"[UNIFIED_CHAT] Chat processing completed: {response_data.get('status')} via {response_data.get('context_source')}")
            return jsonify(response_data)
            
        except Exception as e:
            self.logger.error(f"[UNIFIED_CHAT] Error processing chat message for flight {flight_id}: {str(e)}", exc_info=True)
            return jsonify({"error": f"Failed to process message: {str(e)}"}), 500

    def chat_stream_endpoint(self, flight_id):
        """Streaming chat endpoint that returns responses as Server-Sent Events"""
        self.logger.info(f"[UNIFIED_CHAT_STREAM] Chat stream endpoint called for flight_id: {flight_id}")
        
        if not self.model_ready:
            status_message = "I'm still loading my knowledge" if self.model_loading else "I couldn't load my knowledge base"
            if self.model_error:
                status_message = "I encountered an error while loading"
                
            def error_stream():
                yield f"data: {json.dumps({'error': True, 'message': status_message})}\n\n"
            
            response = Response(error_stream(), mimetype='text/event-stream')
            response.headers['Cache-Control'] = 'no-cache'
            response.headers['Connection'] = 'keep-alive'
            response.headers['Access-Control-Allow-Origin'] = '*'
            response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
            response.headers['X-Accel-Buffering'] = 'no'
            response.headers['Content-Type'] = 'text/event-stream; charset=utf-8'
            return response
        
        try:
            data = request.json
            message = data.get('message')
            
            if not message:
                def error_stream():
                    yield f"data: {json.dumps({'error': True, 'message': 'No message provided'})}\n\n"
                return Response(error_stream(), mimetype='text/event-stream')
            
            self.logger.info(f"[UNIFIED_CHAT_STREAM] Processing streaming chat message for flight {flight_id}: {message[:100]}...")
            
            # Check if there's an active orchestration for this flight
            orchestration_id = self.flight_to_orchestration_mapping.get(flight_id)
            
            if orchestration_id:
                self.logger.info(f"[UNIFIED_CHAT_STREAM] Found orchestration {orchestration_id} for flight {flight_id}")
                stream_generator = self.streaming_orchestrator.process_chat_message_stream(orchestration_id, message)
            else:
                self.logger.info(f"[UNIFIED_CHAT_STREAM] No orchestration found for flight {flight_id}, creating new orchestration")
                # Create new orchestration for this flight if none exists
                orchestration_id = self.streaming_orchestrator.create_chat_only_orchestration(flight_id)
                self.flight_to_orchestration_mapping[flight_id] = orchestration_id
                stream_generator = self.streaming_orchestrator.process_chat_message_stream(orchestration_id, message)
            
            def generate_stream():
                try:
                    # Send initial confirmation
                    yield f"data: {json.dumps({'type': 'start', 'message': 'Processing your message...'})}\n\n"
                    
                    # Stream the response
                    for chunk_data in stream_generator:
                        sse_data = f"data: {json.dumps(chunk_data)}\n\n"
                        self.logger.info(f"[UNIFIED_CHAT_STREAM] Sending chunk: {chunk_data.get('chunk', '')[:50]}...")
                        yield sse_data
                        
                    # Send completion signal
                    yield f"data: {json.dumps({'type': 'complete', 'message': 'Response completed'})}\n\n"
                    
                except Exception as e:
                    self.logger.error(f"[UNIFIED_CHAT_STREAM] Error in stream generation: {str(e)}", exc_info=True)
                    yield f"data: {json.dumps({'error': True, 'message': f'Stream error: {str(e)}'})}\n\n"
            
            response = Response(generate_stream(), mimetype='text/event-stream')
            response.headers['Cache-Control'] = 'no-cache'
            response.headers['Connection'] = 'keep-alive'
            response.headers['Access-Control-Allow-Origin'] = '*'
            response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
            response.headers['X-Accel-Buffering'] = 'no'
            response.headers['Content-Type'] = 'text/event-stream; charset=utf-8'
            return response
            
        except Exception as e:
            self.logger.error(f"[UNIFIED_CHAT_STREAM] Error processing streaming chat message: {str(e)}", exc_info=True)
            
            def error_stream():
                yield f"data: {json.dumps({'error': True, 'message': f'Failed to process message: {str(e)}'})}\n\n"
            
            response = Response(error_stream(), mimetype='text/event-stream')
            response.headers['Cache-Control'] = 'no-cache'
            response.headers['Connection'] = 'keep-alive'
            response.headers['Access-Control-Allow-Origin'] = '*'
            response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
            response.headers['X-Accel-Buffering'] = 'no'
            response.headers['Content-Type'] = 'text/event-stream; charset=utf-8'
            return response

    def health_check(self):
        """Simple health check endpoint that always returns 200 OK"""
        return jsonify({"status": "ok", "message": "Service is running"})
    
    def model_status(self):
        """Endpoint to check if the model is ready with detailed status"""
        status_data = {
            "ready": self.model_ready,
            "loading": self.model_loading,
            "error": self.model_error
        }
        
        # Add timing information if loading
        if self.model_loading and self.model_load_start_time:
            elapsed_time = datetime.now() - self.model_load_start_time
            status_data["elapsed_seconds"] = elapsed_time.total_seconds()
            status_data["timeout_seconds"] = self.model_load_timeout
            
            # Estimate remaining time (very rough estimate)
            if elapsed_time.total_seconds() < 60:  # Less than a minute
                status_data["message"] = "Model loading just started"
            else:
                status_data["message"] = f"Model has been loading for {int(elapsed_time.total_seconds() / 60)} minutes"
        
        # Set appropriate status message
        if self.model_ready:
            status_data["status"] = "ready"
            status_data["message"] = "Model is loaded and ready"
        elif self.model_error:
            status_data["status"] = "error"
            # Message already set in model_error
        elif self.model_loading:
            status_data["status"] = "loading"
            # Message set above
        else:
            status_data["status"] = "not_started"
            status_data["message"] = "Model loading has not started"
        
        return jsonify(status_data)

    def get_model_name(self):
        """Get the name of the model to use (optimized if available)"""
        if self.optimized_model_name:
            return self.optimized_model_name
        return os.environ.get("OLLAMA_MODEL", "llama3.2:3b")

    def view_llm_logs(self):
        """View the LLM interaction logs"""
        # Check if user is authenticated (you may want to add proper auth)
        
        try:
            log_file = "logs/llm/llm_interactions.log"
            if not os.path.exists(log_file):
                return jsonify({"error": "Log file not found"}), 404
            
            # Get the last N lines (default 100)
            n_lines = request.args.get('lines', 100, type=int)
            
            with open(log_file, 'r') as f:
                # Read the last n_lines
                lines = f.readlines()[-n_lines:]
            
            # Parse the logs into structured data
            structured_logs = []
            for line in lines:
                try:
                    # Extract the JSON part
                    json_start = line.find('{')
                    if json_start != -1:
                        json_str = line[json_start:]
                        log_entry = json.loads(json_str)
                        structured_logs.append(log_entry)
                    else:
                        # If not JSON, just add the raw line
                        structured_logs.append({"raw": line.strip()})
                except json.JSONDecodeError:
                    structured_logs.append({"raw": line.strip()})
                
            return jsonify({"logs": structured_logs})
        except Exception as e:
            self.logger.error(f"Error retrieving LLM logs: {str(e)}")
            return jsonify({"error": str(e)}), 500


    def get_llm_client(self, instance_type="default"):
        """
        Get the appropriate LLM client based on the configured provider
        
        Args:
            instance_type: Type of instance ("chat", "summary", "default")
        
        Returns:
            LLM client instance
        """
        try:
            llm_provider = os.environ.get("LLM_PROVIDER", "ollama").lower()
            
            if llm_provider == "ollama":
                from modules.llm.ollama_client import OllamaClient
                
                # Get Ollama configuration from environment variables
                base_url = os.environ.get("OLLAMA_BASE_URL", "http://ollama:11434")
                model = os.environ.get("OLLAMA_MODEL", None)  # Let instance_name decide
                
                # Check if we're using the optimized model
                if model and model + "-optimized" in os.environ.get("OLLAMA_MODEL", ""):
                    model = os.environ.get("OLLAMA_MODEL")
                
                # Initialize and return the Ollama client with instance type
                return OllamaClient(
                    base_url=base_url,
                    model=model,
                    instance_name=instance_type
                )
            elif llm_provider == "openai":
                from modules.llm.openai_client import OpenAIClient
                
                # Get OpenAI configuration from environment variables
                api_key = os.environ.get("OPENAI_API_KEY")
                model = os.environ.get("OPENAI_MODEL", "gpt-3.5-turbo")
                
                # Initialize and return the OpenAI client
                return OpenAIClient(
                    api_key=api_key,
                    model=model
                )
            else:
                self.logger.error(f"Unsupported LLM provider: {llm_provider}")
                raise ValueError(f"Unsupported LLM provider: {llm_provider}")
        except Exception as e:
            self.logger.error(f"Error initializing LLM client: {str(e)}")
            raise

    def run(self, host='0.0.0.0', debug=True):
        self.app.run(host=host, debug=debug)

    def shutdown(self):
        """Shutdown the application gracefully"""
        self.logger.info("Shutting down the application")
        
        # Clear workflow state cache
        self.state_manager.clear_cache()
        
        self.logger.info("Application shutdown complete")

    def get_model_info(self):
        """Get information about the current AI model"""
        try:
            model_name = self.get_model_name()
            provider = os.environ.get("LLM_PROVIDER", "ollama").lower()
            
            # Clean up model name for display
            display_name = model_name
            if ":" in model_name:
                # For models like "llama3.2:3b", show as "Llama 3.2 (3B)"
                base, size = model_name.split(":", 1)
                if "llama" in base.lower():
                    version = base.replace("llama", "").replace(".", ".")
                    display_name = f"Llama {version} ({size.upper()})"
            
            return jsonify({
                "model_name": model_name,
                "display_name": display_name,
                "provider": provider.title(),
                "status": "ready" if self.model_ready else "loading"
            })
        except Exception as e:
            self.logger.error(f"Error getting model info: {str(e)}")
            return jsonify({
                "model_name": "Unknown",
                "display_name": "Unknown Model",
                "provider": "Unknown",
                "status": "error"
            })

    def frontend_log_endpoint(self):
        """Handle frontend logging requests"""
        try:
            log_data = request.json
            if not log_data:
                return jsonify({"error": "No log data provided"}), 400
            
            # Extract log information
            timestamp = log_data.get('timestamp', '')
            session_id = log_data.get('sessionId', 'unknown')
            component = log_data.get('component', 'unknown')
            level = log_data.get('level', 'info')
            message = log_data.get('message', '')
            data = log_data.get('data', None)
            
            # Format log message
            log_message = f"[FRONTEND] [{session_id}] [{component}] {message}"
            if data:
                log_message += f" | Data: {data}"
            
            # Log to dedicated frontend logger
            if level == 'error':
                self.frontend_logger.error(log_message)
            elif level == 'warn':
                self.frontend_logger.warning(log_message)
            elif level == 'debug':
                self.frontend_logger.debug(log_message)
            else:
                self.frontend_logger.info(log_message)
            
            return jsonify({"status": "logged"}), 200
            
        except Exception as e:
            self.logger.error(f"Error handling frontend log: {str(e)}")
            return jsonify({"error": "Failed to log"}), 500

    def view_frontend_logs(self):
        """View frontend logs"""
        try:
            logs_dir = os.path.join(os.path.dirname(__file__), "logs")
            frontend_log_file = os.path.join(logs_dir, 'frontend.log')
            
            if not os.path.exists(frontend_log_file):
                return jsonify({"logs": "No frontend logs found"}), 200
            
            # Read last 100 lines of the log file
            with open(frontend_log_file, 'r') as f:
                lines = f.readlines()
                last_lines = lines[-100:] if len(lines) > 100 else lines
                log_content = ''.join(last_lines)
            
            return jsonify({"logs": log_content}), 200
            
        except Exception as e:
            self.logger.error(f"Error reading frontend logs: {str(e)}")
            return jsonify({"error": "Failed to read logs"}), 500

    def get_orchestration_stream(self, orchestration_id):
        """Stream real-time updates from the orchestration process"""
        self.logger.info(f"[STREAM] Starting orchestration stream for {orchestration_id}")
        
        if not self.model_ready:
            def error_stream():
                yield f"data: {json.dumps({'error': True, 'message': 'LLM model is not available'})}\n\n"
            return Response(error_stream(), mimetype='text/event-stream')
        
        def generate_stream():
            try:
                # Send initial connection confirmation
                yield f"data: {json.dumps({'type': 'connection', 'message': 'Connected to orchestration stream', 'orchestration_id': orchestration_id})}\n\n"
                
                # Get the orchestration stream
                for update in self.streaming_orchestrator.get_orchestration_stream(orchestration_id):
                    # Format as Server-Sent Event
                    sse_data = f"data: {json.dumps(update)}\n\n"
                    self.logger.info(f"[STREAM] Sending update: {update.get('status', 'unknown')} - {update.get('message', '')[:100]}")
                    yield sse_data
                    
            except Exception as e:
                self.logger.error(f"[STREAM] Error in orchestration stream: {str(e)}", exc_info=True)
                yield f"data: {json.dumps({'error': True, 'message': f'Stream error: {str(e)}'})}\n\n"
        
        response = Response(generate_stream(), mimetype='text/event-stream')
        response.headers['Cache-Control'] = 'no-cache'
        response.headers['Connection'] = 'keep-alive'
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
        response.headers['X-Accel-Buffering'] = 'no'
        response.headers['Content-Type'] = 'text/event-stream; charset=utf-8'
        return response

    def orchestration_chat_endpoint(self, orchestration_id):
        """Handle chat messages through the orchestrated chat agent"""
        self.logger.info(f"[ORCHESTRATION] Chat message for orchestration {orchestration_id}")
        
        if not self.model_ready:
            return jsonify({
                "error": True,
                "message": "LLM model is not available",
                "response": "I'm still loading my knowledge. Please try again later."
            })
        
        try:
            data = request.json
            message = data.get('message')
            
            if not message:
                return jsonify({"error": "No message provided"}), 400
            
            self.logger.info(f"[ORCHESTRATION] Processing chat message: {message[:100]}...")
            
            # Process through streaming orchestrator
            response_data = self.streaming_orchestrator.process_chat_message(orchestration_id, message)
            
            self.logger.info(f"[ORCHESTRATION] Chat processing completed: {response_data.get('status')}")
            return jsonify(response_data)
            
        except Exception as e:
            self.logger.error(f"[ORCHESTRATION] Error processing chat message: {str(e)}", exc_info=True)
            return jsonify({"error": f"Failed to process message: {str(e)}"}), 500

    def list_orchestrations(self):
        """List all active orchestrations"""
        try:
            orchestrations = self.streaming_orchestrator.list_active_orchestrations()
            return jsonify({"orchestrations": orchestrations})
        except Exception as e:
            self.logger.error(f"Error listing orchestrations: {str(e)}", exc_info=True)
            return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    ulog_api_gateway = UlogApiGateway()
    ulog_api_gateway.run()