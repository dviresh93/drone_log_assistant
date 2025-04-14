# server.py
import logging
import os
import yaml
from flask import Flask, request, jsonify, Response, send_file
from flask_cors import CORS
from pyulog import ULog
from collections import OrderedDict
import glob
from datetime import datetime
import traceback
from typing import Dict, Any, List, Optional, Tuple, Union

from modules.process_ulog_callback import ProcessUlogCallback
from modules.ai_agent_callback import AiAgentCallback
from config.ulg_app_thr.constants import LOG_DIR, LOG_FILE_PATTERN
from modules.llm.chat_handler import ChatHandler

class UlogApiGateway:
    def __init__(self): 
        # Configure logging
        logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s') 
        
        # Configure Flask app
        self.app = Flask(__name__)
        CORS(self.app)
        self.logger = logging.getLogger(__name__)
        self.last_processed_data = None
        self.base_log_parser_module=None
        
        # Register routes
        self._register_routes()

    def _register_routes(self):
        self.app.route('/upload', methods=['POST'])(self.main_function)
        self.app.route('/download_app_log', methods=['GET'])(self.download_app_log)
        self.app.route('/download_batch_log', methods=['GET'])(self.download_batch_log)
        self.app.route('/download_param_diff', methods=['GET'])(self.download_param_diff)
        self.app.route('/get_ai_summary', methods=['GET'])(self.get_ai_summary)
        self.app.route('/landing_page_content', methods=['GET'])(self.get_landing_page_content)
        self.app.route('/api/chat/<flight_id>/history', methods=['GET'])(self.chat_history_endpoint)
        self.app.route('/api/chat/<flight_id>/message', methods=['POST'])(self.chat_message_endpoint)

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
    
    def get_ai_summary(self) -> Union[Response, Tuple[Response, int]]:
        """
        Generate an AI summary of the most recent log file.
        
        Returns:
            JSON Response with the summary and log filename or error
        """
        self.logger.info("=== Starting get_ai_summary ===")
        try:
            # # Use the utility method to get the latest file
            latest_file = self._get_latest_file()
            # if not latest_file:
            #     return jsonify({'error': 'No log files found'}), 404
                
            # # No need to manually set the log file, we'll pass it to the agent
            # self.logger.info(f"Found latest log file: {latest_file}")
            
            # Get the AI summary
            self.logger.info("Calling get_ai_generated_summary")
            ai_agent_callback = AiAgentCallback(self.base_log_parser_module)
            ai_summary = ai_agent_callback.get_ai_generated_summary()
            
            # Log a safe preview of the response
            self._log_response_preview(ai_summary)
            
            # Return the properly formatted response
            return jsonify({
                'summary': ai_summary,
                'log_file': os.path.basename(latest_file),
                'processing_mode': self.base_log_parser_module.processing_mode
            })
            
        except Exception as e:
            self.logger.error(f"Error getting AI summary: {str(e)}", exc_info=True)
            return jsonify({
                'error': f'Failed to generate AI summary',
                'details': str(e),
                'traceback': traceback.format_exc() if self.app.debug else None
            }), 500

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
            return jsonify(results)
                
        except Exception as e:
            self.logger.error(f'Error in upload route: {str(e)}', exc_info=True)
            return jsonify({'error': str(e)}), 500

    def chat_history_endpoint(self, flight_id):
        """Get chat history for a specific flight"""
        try:
            handler = ChatHandler(self.base_log_parser_module)
            messages, has_more = handler.get_chat_history(flight_id)
            
            # Map 'sender' field to 'role' for frontend compatibility if needed
            for message in messages:
                if 'sender' in message and 'role' not in message:
                    message['role'] = message['sender']
                    
            return jsonify({
                'messages': messages,
                'has_more': has_more
            })
        except Exception as e:
            self.logger.error(f"Error getting chat history for flight {flight_id}: {str(e)}", exc_info=True)
            return jsonify({"error": f"Failed to load chat history: {str(e)}"}), 500
            
    def chat_message_endpoint(self, flight_id):
        """Process a new chat message for a specific flight"""
        try:
            data = request.json
            message = data.get('message')
            
            if not message:
                return jsonify({"error": "No message provided"}), 400
                
            handler = ChatHandler(self.base_log_parser_module)
            result = handler.add_message(flight_id, message)
            
            return jsonify(result)
        except Exception as e:
            self.logger.error(f"Error processing chat message for flight {flight_id}: {str(e)}", exc_info=True)
            return jsonify({"error": f"Failed to process message: {str(e)}"}), 500

    def run(self, host='0.0.0.0', debug=True):
        self.app.run(host=host, debug=debug)

if __name__ == '__main__':
    ulog_api_gateway = UlogApiGateway()
    ulog_api_gateway.run()