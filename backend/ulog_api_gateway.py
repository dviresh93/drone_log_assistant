# server.py
import logging
import os
import yaml
import json
from flask import Flask, request, jsonify, Response, send_file
from flask_cors import CORS
from flask_socketio import SocketIO, emit, join_room, leave_room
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
import asyncio
import atexit
import sys
from functools import lru_cache

from modules.process_ulog_callback import ProcessUlogCallback
from config.ulg_app_thr.constants import LOG_DIR, LOG_FILE_PATTERN
from modules.simple_session_manager import SimpleSessionManager

class UlogApiGateway:
    def __init__(self): 
        # Configure logging
        logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s') 
        
        # Configure Flask app
        self.app = Flask(__name__)
        CORS(self.app)
        self.logger = logging.getLogger(__name__)
        
        # Initialize SocketIO for WebSocket support - disable verbose logging for performance
        self.socketio = SocketIO(self.app, cors_allowed_origins="*", logger=False, engineio_logger=False)
        self.logger.info("[INIT] SocketIO initialized for WebSocket support")
        
        # Setup dedicated frontend logger
        self.setup_frontend_logger()
        # Simplified model status - models are pre-warmed
        self.model_ready = self._check_model_ready()
        
        # Set up data directory first
        self.data_dir = os.environ.get("DATA_DIR", os.path.join(os.path.dirname(__file__), "data"))
        os.makedirs(self.data_dir, exist_ok=True)
        
        # Initialize Simple Session Manager (replaces complex LangGraph orchestrator)
        self.logger.info("[INIT] Starting SimpleSessionManager initialization")
        self.session_manager = SimpleSessionManager(websocket_emitter=self.emit_websocket_event)
        
        self.logger.info("SimpleSessionManager initialized")
        
        # Initialize lazy singleton for agentic chat agent
        self._agentic_chat_agent = None
        self.logger.info("[INIT] Agentic chat agent set to lazy initialization mode")
        
        # Setup signal handlers for graceful shutdown
        self._setup_signal_handlers()
        
        # Register cleanup on exit
        atexit.register(self.shutdown)
        
    def _setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        def signal_handler(signum, frame):
            self.logger.info(f"Received signal {signum}, initiating graceful shutdown...")
            try:
                # Perform graceful shutdown
                self.shutdown()
                self.logger.info("Graceful shutdown completed")
                # Exit normally after cleanup
                sys.exit(0)
            except Exception as e:
                self.logger.error(f"Error during graceful shutdown: {e}")
                # Only use force exit if graceful shutdown fails
                sys.exit(1)
        
        # Register handlers for common shutdown signals
        signal.signal(signal.SIGTERM, signal_handler)
        signal.signal(signal.SIGINT, signal_handler)
        
        # Handle SIGUSR1 for graceful reload (if needed)
        def reload_handler(signum, frame):
            self.logger.info("Received reload signal, restarting application...")
            try:
                self.shutdown()
                self.logger.info("Shutdown completed, restarting...")
                # Restart the application
                os.execv(sys.executable, ['python'] + sys.argv)
            except Exception as e:
                self.logger.error(f"Error during reload: {e}")
                sys.exit(1)
        
        signal.signal(signal.SIGUSR1, reload_handler)
        
        self.logger.info("Signal handlers configured for graceful shutdown")
    
    def get_agentic_chat_agent(self):
        """Get or create the agentic chat agent (lazy singleton pattern)"""
        if self._agentic_chat_agent is None:
            try:
                # Import AgenticChatAgent
                from modules.agents.agentic_chat_agent import AgenticChatAgent
                
                # Create singleton instance
                self._agentic_chat_agent = AgenticChatAgent()
                self.logger.info("[GATEWAY] Initialized agentic chat agent (singleton)")
                
            except Exception as e:
                self.logger.error(f"[GATEWAY] Failed to initialize agentic chat agent: {e}")
                raise e
                
        return self._agentic_chat_agent
    
    def reset_agentic_chat_agent(self):
        """Reset the agentic chat agent (useful for development/debugging)"""
        if self._agentic_chat_agent is not None:
            self.logger.info("[GATEWAY] Resetting agentic chat agent")
            self._agentic_chat_agent = None
        else:
            self.logger.info("[GATEWAY] Agentic chat agent already reset")
    
    def _check_model_ready(self) -> bool:
        """Simple check if optimized model exists"""
        try:
            import requests
            response = requests.get(f"{os.environ.get('OLLAMA_BASE_URL', 'http://ollama:11434')}/api/tags", timeout=5)
            models = response.json().get('models', [])
            model_name = os.environ.get('OLLAMA_MODEL', 'llama3.2:1b')
            model_available = any(model_name == model.get('name', '') for model in models)
            self.logger.info(f"[MODEL_CHECK] Looking for model: {model_name}, found: {model_available}")
            self.logger.info(f"[MODEL_CHECK] Available models: {[m.get('name') for m in models]}")
            return model_available
        except Exception as e:
            self.logger.warning(f"Could not check model status: {e}")
            return True  # Assume ready to avoid blocking
    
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
        
        # Register routes
        self._register_routes()
        
        # Register WebSocket events
        self._register_websocket_events()


    def _register_routes(self):
        self.app.route('/upload', methods=['POST'])(self.main_function)
        self.app.route('/download_app_log', methods=['GET'])(self.download_app_log)
        self.app.route('/download_batch_log', methods=['GET'])(self.download_batch_log)
        self.app.route('/download_param_diff', methods=['GET'])(self.download_param_diff)
        self.app.route('/landing_page_content', methods=['GET'])(self.get_landing_page_content)
        # Only use streaming chat endpoint - non-streaming endpoint removed for production clarity
        self.app.route('/api/chat/<flight_id>/message/stream', methods=['POST'])(self.chat_message_stream_endpoint)
        self.app.route('/health', methods=['GET'])(self.health_check)
        self.app.route('/agent_status', methods=['GET'])(self.agent_status)
        self.app.route('/model_status', methods=['GET'])(self.model_status)
        self.app.route('/refresh_model_status', methods=['POST'])(self.refresh_model_status)
        self.app.route('/admin/llm_logs', methods=['GET'])(self.view_llm_logs)
        self.app.route('/get_model_info', methods=['GET'])(self.get_model_info)
        self.app.route('/api/frontend_log', methods=['POST'])(self.frontend_log_endpoint)
        self.app.route('/api/frontend_logs', methods=['GET'])(self.view_frontend_logs)
        
        # LangGraph orchestration endpoints - now using flight_id as session key
        self.app.route('/api/orchestration/<flight_id>/status', methods=['GET'])(self.get_orchestration_status_endpoint)
        self.app.route('/api/orchestrations', methods=['GET'])(self.list_orchestrations)
        
        # AI Summary endpoints (summary auto-triggers after processing, but frontend may still call request)
        self.app.route('/api/summary/<flight_id>/request', methods=['POST'])(self.request_summary_endpoint)
        self.app.route('/api/summary/<flight_id>/status', methods=['GET'])(self.get_summary_status_endpoint)

    def _register_websocket_events(self):
        """Register WebSocket event handlers"""
        self.logger.info("[WS] Registering WebSocket event handlers")
        
        @self.socketio.on('connect')
        def handle_connect():
            """Handle WebSocket connection"""
            self.logger.info(f"[WS] Client connected: {request.sid}")
            emit('connected', {'status': 'connected', 'sid': request.sid})
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            """Handle WebSocket disconnection"""
            self.logger.info(f"[WS] Client disconnected: {request.sid}")
        
        @self.socketio.on('join_flight')
        def handle_join_flight(data):
            """Join a flight room for real-time updates"""
            flight_id = data.get('flight_id')
            if flight_id:
                join_room(flight_id)
                self.logger.info(f"[WS] Client {request.sid} joined flight room: {flight_id}")
                emit('joined_flight', {'flight_id': flight_id, 'status': 'joined'}, room=flight_id)
            else:
                self.logger.error(f"[WS] Invalid flight_id in join request: {data}")
                emit('error', {'message': 'Invalid flight_id'})
        
        @self.socketio.on('leave_flight')
        def handle_leave_flight(data):
            """Leave a flight room"""
            flight_id = data.get('flight_id')
            if flight_id:
                leave_room(flight_id)
                self.logger.info(f"[WS] Client {request.sid} left flight room: {flight_id}")
                emit('left_flight', {'flight_id': flight_id, 'status': 'left'})
            else:
                self.logger.error(f"[WS] Invalid flight_id in leave request: {data}")
                emit('error', {'message': 'Invalid flight_id'})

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
            # Note: base_log_parser_module is now stored in orchestrator sessions
            
            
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
            # Get the most recent session data from session manager
            stats = self.session_manager.get_orchestrator_stats()
            sessions = stats.get('sessions', [])
            
            if not sessions:
                self.logger.debug("No processing sessions available")
                return jsonify({'error': 'No data has been processed yet'}), 400
            
            # Get the most recent session (temporary approach)
            latest_flight_id = sessions[-1].get('flight_id')
            if not latest_flight_id:
                return jsonify({'error': 'No valid session found'}), 400
                
            session_data = self.session_manager.get_unified_status(latest_flight_id)
            
            if not session_data or not session_data.get('results'):
                return jsonify({'error': 'No processed data available'}), 400
            
            processed_results = session_data['results']
            for result in processed_results:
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
        """
        Main upload function with orchestrator-driven processing.
        """
        try:
            # Process uploaded files
            files = self.process_uploaded_files(request)
            
            if not files:
                self.logger.error("[UPLOAD] No files provided")
                return jsonify({'error': 'No files provided'}), 400
            
            # Generate a flight ID for tracking
            flight_id = f"flight-{int(time.time() * 1000)}-{len(files)}"
            
            self.logger.info(f"[UPLOAD] Starting upload for flight {flight_id} with {len(files)} file(s)")
            
            # Create session (simple approach)
            returned_flight_id = self.session_manager.create_session(flight_id)
            
            self.logger.info(f"[UPLOAD] Created session for flight {flight_id}")
            
            # Save uploaded files to disk first (Flask FileStorage streams close after request)
            saved_files = []
            for file_obj in files:
                try:
                    if hasattr(file_obj, 'filename') and hasattr(file_obj, 'save'):  # Flask FileStorage
                        # Handle uploaded file objects with robust path handling
                        original_path = file_obj.filename.replace('\\', '/').lstrip('/')
                        
                        # Skip non-.ulg files
                        if not original_path.lower().endswith('.ulg'):
                            self.logger.warning(f"[UPLOAD] Skipping non-ULG file: {original_path}")
                            continue
                        
                        # Create safe filename preserving directory structure
                        safe_filename = f"{flight_id}_{original_path}"
                        file_path = os.path.join(self.data_dir, safe_filename)
                        
                        # Ensure directory exists
                        os.makedirs(os.path.dirname(file_path), exist_ok=True)
                        
                        # Save file
                        file_obj.save(file_path)
                        saved_files.append(file_path)
                        self.logger.info(f"[UPLOAD] Saved: {original_path} → {file_path}")
                        
                    elif isinstance(file_obj, str):
                        # Handle file paths
                        if file_obj.lower().endswith('.ulg'):
                            saved_files.append(file_obj)
                            self.logger.info(f"[UPLOAD] Added existing file: {file_obj}")
                        else:
                            self.logger.warning(f"[UPLOAD] Skipping non-ULG file path: {file_obj}")
                            
                except Exception as e:
                    self.logger.error(f"[UPLOAD] Error saving file {getattr(file_obj, 'filename', file_obj)}: {e}")
                    # Continue with other files instead of failing completely
            
            # Create ProcessUlogCallback to handle processing with saved file paths
            if len(saved_files) == 1:
                process_ulog_data = ProcessUlogCallback(
                    processing_mode="single", 
                    ulog_files=saved_files
                )
            else:
                process_ulog_data = ProcessUlogCallback(
                    processing_mode="batch", 
                    ulog_files=saved_files 
                )
            
            # Get the file path for processing
            file_path = saved_files[0] if len(saved_files) == 1 else saved_files
            
            # Trigger processing through session manager
            self.logger.info(f"[UPLOAD] Starting processing through session manager for flight {flight_id}")
            processing_started = self.session_manager.start_processing(
                flight_id=flight_id,
                file_path=file_path,
                processor_instance=process_ulog_data
            )
            
            if not processing_started:
                self.logger.error(f"[UPLOAD] Failed to start processing for flight {flight_id}")
                return jsonify({
                    'error': 'Failed to start processing',
                    'flight_id': flight_id,
                    'session_id': flight_id  # session_id is now the same as flight_id
                }), 500
            
            # Return immediately with processing status - frontend will poll for updates
            self.logger.info(f"[UPLOAD] Processing started for flight {flight_id}, returning polling info")
            
            # Return processing started response with polling information
            response_data = {
                "upload_status": "success",
                "processing_status": "started", 
                "message": f"Upload successful. Processing started for flight {flight_id}",
                "flight_id": flight_id,
                "session_id": flight_id,  # session_id is now the same as flight_id
                "polling": {
                    "status_endpoint": f"/api/orchestration/{flight_id}/status",
                    "recommended_interval_ms": 1000,
                    "poll_for_key": "processing_status",
                    "complete_when": "completed"
                },
                "endpoints": {
                    "chat": f"/api/chat/{flight_id}/message",
                    "summary_status": f"/api/summary/{flight_id}/status"
                }
            }
            
            self.logger.info(f"[UPLOAD] Upload response sent for flight {flight_id}, frontend should start polling")
            return jsonify(response_data)
                
        except Exception as e:
            self.logger.error(f'[UPLOAD] Error in upload route: {str(e)}', exc_info=True)
            return jsonify({
                'error': f'Upload failed: {str(e)}',
                'upload_status': 'error'
            }), 500

    # REMOVED: chat_message_endpoint - Production cleanup
    # The non-streaming chat endpoint has been removed to eliminate confusion between
    # dual chat systems. Frontend should only use the streaming endpoint:
    # POST /api/chat/<flight_id>/message/stream
    # 
    # This endpoint was using session_manager.process_chat_message() which had
    # different logic than the agentic chat agent, causing inconsistent responses.

    def chat_message_stream_endpoint(self, flight_id):
        """Streaming chat endpoint that provides real-time response chunks"""
        self.logger.info(f"[STREAMING_CHAT] 🔄 Streaming chat endpoint called for flight_id: {flight_id}")
        
        # Force refresh model status on each chat request as temporary fix
        current_model_ready = self._check_model_ready()
        if current_model_ready != self.model_ready:
            self.logger.info(f"[STREAMING_CHAT] 🔄 Model status updated: {self.model_ready} -> {current_model_ready}")
            self.model_ready = current_model_ready
        
        if not self.model_ready:
            self.logger.info(f"[STREAMING_CHAT] 🔄 Model not ready")
            return jsonify({
                "error": True,
                "message": "LLM model is not available",
                "response": "Model is not ready. Please try again in a moment."
            })
        
        try:
            data = request.json
            self.logger.info(f"[STREAMING_CHAT] 🔄 Request data: {data}")
            message = data.get('message')
            
            if not message:
                self.logger.error(f"[STREAMING_CHAT] No message provided in request")
                return jsonify({"error": "No message provided"}), 400
            
            self.logger.info(f"[STREAMING_CHAT] 🔄 Processing streaming chat for flight {flight_id}: {message[:100]}...")
            
            # Check if session exists in session manager
            if not self.session_manager.get_unified_status(flight_id).get('exists', False):
                self.logger.info(f"[STREAMING_CHAT] 🔄 No session found for flight {flight_id}")
                return jsonify({
                    "error": "Flight session not found",
                    "message": f"I don't have context for flight {flight_id}. Please upload and process a flight log first."
                }), 404
            
            # Create a streaming response
            def generate():
                chat_agent = None
                try:
                    # Get cached agentic chat agent (singleton)
                    chat_agent = self.get_agentic_chat_agent()
                    self.logger.info("[STREAMING_CHAT] Using cached agentic chat agent")
                    
                    # Get session data
                    session = self.session_manager.sessions.get(flight_id)
                    if session:
                        # Inject context
                        if session.get('base_log_parser_module'):
                            chat_agent.base_log_parser_module = session['base_log_parser_module']
                        if session.get('processing_results'):
                            chat_agent.processed_results = session['processing_results']
                        if session.get('summary_result'):
                            chat_agent.summary_context = session['summary_result']
                    
                    # For now, pass minimal context - agents can get more context dynamically via MCP
                    context = {"flight_id": flight_id}
                    
                    # Process message with streaming
                    import asyncio
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    
                    try:
                        # Process message with agentic system
                        response = loop.run_until_complete(chat_agent.process_message(message, context))
                        
                        # RESPONSE TRACE: Log what we're about to send to frontend
                        response_trace_id = f"frontend_{int(time.time() * 1000)}"
                        self.logger.info(f"[FRONTEND_TRACE:{response_trace_id}] Preparing response for frontend:")
                        self.logger.info(f"[FRONTEND_TRACE:{response_trace_id}]   - Message: {message[:100]}...")
                        self.logger.info(f"[FRONTEND_TRACE:{response_trace_id}]   - Response length: {len(response.primary_response)} chars")
                        self.logger.info(f"[FRONTEND_TRACE:{response_trace_id}]   - Confidence: {response.overall_confidence}")
                        self.logger.info(f"[FRONTEND_TRACE:{response_trace_id}]   - Tools used: {response.tools_consulted}")
                        self.logger.info(f"[FRONTEND_TRACE:{response_trace_id}] FRONTEND RESPONSE: {response.primary_response[:300]}...")
                        
                        # Format response for streaming
                        chunk_data = {
                            "chunk": response.primary_response,
                            "status": "success",
                            "confidence": response.overall_confidence,
                            "knowledge_gaps": response.knowledge_gaps,
                            "synthesis_notes": response.synthesis_notes,
                            "tools_consulted": response.tools_consulted,
                            "response_time": response.total_response_time,
                            "timestamp": datetime.now().isoformat(),
                            "complete": True
                        }
                        
                        self.logger.info(f"[FRONTEND_TRACE:{response_trace_id}] Sending chunk to frontend via SSE")
                        yield f"data: {json.dumps(chunk_data)}\n\n"
                            
                    except Exception as e:
                        self.logger.error(f"[STREAMING_CHAT] Error in async processing: {str(e)}", exc_info=True)
                    finally:
                        loop.close()
                        
                except Exception as e:
                    self.logger.error(f"[STREAMING_CHAT] 🔄 Error in streaming: {str(e)}", exc_info=True)
                    error_chunk = {
                        "chunk": "I'm sorry, I encountered an error processing your message. Please try again.",
                        "status": "error",
                        "error": str(e),
                        "timestamp": datetime.now().isoformat(),
                        "complete": True
                    }
                    yield f"data: {json.dumps(error_chunk)}\n\n"
                finally:
                    # Agentic chat agent doesn't need cleanup
                    pass
            
            return Response(generate(), mimetype='text/event-stream', headers={
                'Cache-Control': 'no-cache',
                'Connection': 'keep-alive'
            })
            
        except Exception as e:
            self.logger.error(f"[STREAMING_CHAT] 🔄 Error processing streaming chat for flight {flight_id}: {str(e)}", exc_info=True)
            return jsonify({"error": f"Failed to process message: {str(e)}"}), 500

    # Streaming chat endpoint removed - use regular /api/chat/<flight_id>/message instead
    # The fake streaming added 80+ lines of complexity with no real streaming benefit
    
    def health_check(self):
        """Simple health check endpoint that always returns 200 OK"""
        return jsonify({"status": "ok", "message": "Service is running"})
    
    def agent_status(self):
        """Check the status of the agentic chat agent"""
        agent_initialized = self._agentic_chat_agent is not None
        return jsonify({
            "agent_initialized": agent_initialized,
            "status": "initialized" if agent_initialized else "not_initialized",
            "message": "Agentic chat agent status"
        })
    
    def model_status(self):
        """Endpoint to check if the model is ready - simplified"""
        return jsonify({
            "ready": self.model_ready,
            "status": "ready" if self.model_ready else "not_ready",
            "message": "Model is pre-warmed and ready" if self.model_ready else "Model not available"
        })

    def refresh_model_status(self):
        """Endpoint to force refresh the model status"""
        old_status = self.model_ready
        self.model_ready = self._check_model_ready()
        self.logger.info(f"Model status refreshed: {old_status} -> {self.model_ready}")
        return jsonify({
            "refreshed": True,
            "old_status": old_status,
            "new_status": self.model_ready,
            "message": f"Model status updated from {old_status} to {self.model_ready}"
        })

    def get_model_name(self):
        """Get the name of the model to use"""
        return os.environ.get("OLLAMA_MODEL", "llama3.2:1b")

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

    def emit_websocket_event(self, flight_id: str, event_type: str, data: dict):
        """Emit WebSocket event to a specific flight room"""
        try:
            payload = {
                'type': event_type,
                'timestamp': datetime.now().isoformat(),
                'data': data
            }
            self.socketio.emit(event_type, payload, room=flight_id)
        except Exception as e:
            self.logger.error(f"[WS] Failed to emit {event_type} event to flight {flight_id}: {e}")
    
    def run(self, host='0.0.0.0', debug=False):
        """Run the Flask application with SocketIO"""
        self.logger.info(f"Starting ULog API Gateway with WebSocket support on {host}:5000")
        
        try:
            # Set SocketIO to handle shutdown gracefully
            self.socketio.run(
                self.app, 
                host=host, 
                port=5000, 
                debug=debug, 
                allow_unsafe_werkzeug=True,
                use_reloader=False  # Disable reloader to prevent duplicate processes
            )
        except KeyboardInterrupt:
            self.logger.info("Received keyboard interrupt, shutting down...")
            self.shutdown()
        except Exception as e:
            self.logger.error(f"Error running application: {e}")
            self.shutdown()
            raise

    def shutdown(self):
        """Shutdown the application gracefully"""
        self.logger.info("Shutting down the application")
        
        try:
            # Stop SocketIO server first
            if hasattr(self, 'socketio') and self.socketio:
                self.logger.info("Stopping SocketIO server...")
                self.socketio.stop()
            
            # Shutdown session manager (this will stop background threads)
            if hasattr(self, 'session_manager') and self.session_manager:
                self.logger.info("Shutting down session manager...")
                self.session_manager.shutdown()
            
            # Close any open file handles
            self.logger.info("Closing file handles...")
            
            # Stop Flask development server if running
            if hasattr(self, 'app') and self.app:
                self.logger.info("Stopping Flask application...")
                # Flask doesn't have a built-in stop method, but we can close any open connections
            
            # Force cleanup of any remaining threads
            self.logger.info("Cleaning up remaining threads...")
            for thread in threading.enumerate():
                if thread != threading.main_thread() and thread.is_alive():
                    self.logger.warning(f"Thread {thread.name} still alive, attempting to terminate...")
                    # Note: We can't force kill threads in Python, but we can log them
            
            self.logger.info("Application shutdown complete")
            
        except Exception as e:
            self.logger.error(f"Error during shutdown: {e}")
            # Continue with shutdown even if there are errors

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


    # Session-based chat endpoint removed - use flight-based /api/chat/<flight_id>/message instead

    def list_orchestrations(self):
        """List all active sessions (simplified)"""
        try:
            # Get sessions from session manager directly (no mapping needed)
            stats = self.session_manager.get_orchestrator_stats()
            sessions = []
            for session_info in stats.get('sessions', []):
                flight_id = session_info.get('flight_id')
                if flight_id:
                    status = self.session_manager.get_session_status(flight_id)
                    sessions.append({
                        'flight_id': flight_id,
                        'session_id': flight_id,  # session_id same as flight_id now
                        'status': status.get('status', 'unknown'),
                        'has_summary': status.get('has_summary', False)
                    })
            return jsonify({"sessions": sessions})
        except Exception as e:
            self.logger.error(f"Error listing sessions: {str(e)}", exc_info=True)
            return jsonify({"error": str(e)}), 500

    def request_summary_endpoint(self, flight_id):
        """
        API endpoint for AI Summary page to request summary generation.
        Since summary auto-triggers, this mostly just returns the current status.
        """
        self.logger.info(f"[SUMMARY_REQUEST] Summary requested for flight {flight_id}")
        
        if not self.model_ready:
            return jsonify({
                "status": "error", 
                "message": "LLM model is not available",
                "summary_result": None
            })
        
        try:
            # Since summary auto-triggers, just check if it's already available or generating
            status_info = self.session_manager.get_summary_status(flight_id)
            
            if status_info.get('has_summary'):
                # Summary already exists
                return jsonify({
                    'status': 'completed',
                    'message': 'Summary already available',
                    'summary_result': status_info.get('summary_result')
                })
            elif status_info.get('summary_status') == 'generating':
                # Summary is being generated
                return jsonify({
                    'status': 'generating', 
                    'message': 'Summary generation in progress',
                    'summary_result': None
                })
            elif status_info.get('processing_status') != 'completed':
                # Processing not complete yet
                return jsonify({
                    'status': 'waiting',
                    'message': 'Waiting for processing to complete',
                    'summary_result': None
                })
            else:
                # Try to trigger summary as fallback
                result = self.session_manager.request_summary(flight_id)
                return jsonify(result)
                
        except Exception as e:
            self.logger.error(f"[SUMMARY_REQUEST] Error: {str(e)}", exc_info=True)
            return jsonify({
                "status": "error", 
                "message": f"Failed to request summary: {str(e)}",
                "summary_result": None
            }), 500

    def get_summary_status_endpoint(self, flight_id):
        """
        API endpoint for AI Summary page to check summary generation status.
        Used for showing spinner/results in the UI.
        Includes fallback to trigger summary if somehow not auto-triggered.
        """
        try:
            # Get status from session manager
            status_info = self.session_manager.get_summary_status(flight_id)
            
            # Fallback: If processing is complete but summary hasn't started, trigger it
            if (status_info.get('processing_status') == 'completed' and 
                status_info.get('summary_status') == 'idle' and 
                not status_info.get('has_summary')):
                
                self.logger.warning(f"[SUMMARY_STATUS] Processing complete but summary not started for {flight_id}, triggering fallback")
                # Trigger summary as fallback
                fallback_result = self.session_manager.request_summary(flight_id)
                if fallback_result.get('status') in ['completed', 'generating']:
                    # Re-get status after triggering
                    status_info = self.session_manager.get_summary_status(flight_id)
            
            # Add model readiness info
            status_info['model_ready'] = self.model_ready
            
            return jsonify(status_info)
            
        except Exception as e:
            self.logger.error(f"[SUMMARY_STATUS] Error getting summary status: {str(e)}", exc_info=True)
            return jsonify({
                "status": "error",
                "error": str(e),
                "model_ready": self.model_ready
            }), 500
    
    def get_orchestration_status_endpoint(self, flight_id):
        """
        Unified status endpoint for frontend polling.
        Returns comprehensive status info AND processed results when ready.
        """
        try:
            self.logger.debug(f"[ORCHESTRATION_STATUS] Status request for flight {flight_id}")
            
            # Get unified status from session manager
            status_info = self.session_manager.get_unified_status(flight_id)
            
            # Add model readiness information
            status_info['model_info'] = {
                'ready': self.model_ready,
                'status': 'ready' if self.model_ready else 'not_ready'
            }
            
            # Add flight mapping (simplified - flight_id IS the session key now)
            status_info['flight_mapping'] = {
                'flight_id': flight_id,
                'chat_endpoint': f'/api/chat/{flight_id}/message'
            }
            
            # Results are already included by orchestrator.get_unified_status() in the 'results' field
            # No need to add them separately here
            
            self.logger.debug(f"[ORCHESTRATION_STATUS] Returning status: {status_info.get('status')}")
            return jsonify(status_info)
            
        except Exception as e:
            self.logger.error(f"[ORCHESTRATION_STATUS] Error getting orchestration status: {str(e)}", exc_info=True)
            return jsonify({
                'status': 'error',
                'exists': False,
                'error': str(e),
                'message': f'Error retrieving orchestration status: {str(e)}'
            }), 500
    
    # Duplicate session-based chat endpoint removed - consolidated to flight-based chat
    
    def list_orchestrations(self):
        """
        List all active orchestration sessions for debugging.
        """
        try:
            stats = self.session_manager.get_orchestrator_stats()
            
            # Flight mapping is no longer needed - flight_id IS the session key
            return jsonify({
                'status': 'success',
                'orchestrator_stats': stats,
                'note': 'flight_id now serves as session_id directly'
            })
            
        except Exception as e:
            self.logger.error(f"[LIST_ORCHESTRATIONS] Error: {str(e)}", exc_info=True)
            return jsonify({
                'status': 'error',
                'error': str(e)
            }), 500

if __name__ == '__main__':
    ulog_api_gateway = UlogApiGateway()
    ulog_api_gateway.run()# Force reload: Thu Aug 14 10:37:47 AM PDT 2025
