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

from modules.process_ulog_data import ProcessUlogData
from modules.ai_agent_endpoint import AiAgentEndpoint

class UlogHandler:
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
            
            # Don't add AI summary to headers - it contains newlines
            # ai_summary = self._get_ai_generated_summary()
            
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

    def download_batch_log(self):
        try:
            directory = "logs/ulog_parser_app_report/"
            
            if not os.path.exists(directory):
                return jsonify({'error': 'Log directory not found'}), 404
                
            log_files = [f for f in os.listdir(directory) if f.endswith('.txt')]

            if not log_files:
                return jsonify({'error': 'No batch log files found'}), 404
                
            latest_log = max(log_files, key=lambda x: os.path.getmtime(os.path.join(directory, x)))
            log_file_path = os.path.join(directory, latest_log)
            
            if os.path.exists(log_file_path):
                self.base_log_parser_module.log_files = log_file_path
                # Don't add AI summary to headers
                # ai_summary = self._get_ai_generated_summary()
                
                # Create response without AI summary in headers
                response = send_file(
                    log_file_path,
                    as_attachment=True,
                    download_name=latest_log
                )
                # Don't add AI summary to headers
                # response.headers["X-AI-Summary"] = ai_summary
                return response
            else:
                return jsonify({'error': 'Log file not found'}), 404
                
        except Exception as e:
            return jsonify({'error': f'An error occurred while downloading the batch log: {str(e)}'}), 500

    def get_ai_summary(self):
        self.logger.info("=== Starting get_ai_summary ===")
        try:
            # Get list of files in the log directory
            log_dir = "logs/ulog_parser_app_report/"
            self.logger.info(f"Looking for log files in: {log_dir}")
            files = glob.glob(f"{log_dir}/*.txt")
            self.logger.info(f"Found {len(files)} log files")
            
            if not files:
                self.logger.error("No log files found")
                return jsonify({'error': 'No log files found'}), 404
                
            # Get the most recent file
            latest_file = max(files, key=os.path.getctime)
            self.logger.info(f"Latest log file: {latest_file}")
            
            # Make sure base_log_parser_module is initialized
            if not hasattr(self, 'base_log_parser_module') or self.base_log_parser_module is None:
                self.logger.warning("base_log_parser_module is None, initializing a new instance")
                from modules.process_ulog_data import ProcessUlogData
                self.base_log_parser_module = ProcessUlogData(processing_mode="single")
            
            self.base_log_parser_module.log_files = latest_file
            self.logger.info(f"Set log_files to: {self.base_log_parser_module.log_files}")
            
            # Get the AI summary
            self.logger.info("Calling _get_ai_generated_summary")
            ai_summary = self._get_ai_generated_summary()
            
            # Safely log the summary
            if isinstance(ai_summary, str):
                preview = ai_summary[:100] + "..." if len(ai_summary) > 100 else ai_summary
            elif isinstance(ai_summary, dict):
                preview = str(list(ai_summary.keys()))
            else:
                preview = str(type(ai_summary))
            
            self.logger.info(f"Received AI summary: {preview}")
            
            # Return the properly formatted response
            response_data = {
                'summary': ai_summary,
                'log_file': os.path.basename(latest_file)
            }
            
            if isinstance(ai_summary, str):
                summary_length = len(ai_summary)
            elif isinstance(ai_summary, dict):
                summary_length = len(str(ai_summary))
            else:
                summary_length = 0
            
            self.logger.info(f"Sending response with summary length: {summary_length}")
            
            return jsonify(response_data)
            
        except Exception as e:
            self.logger.error(f"Error getting AI summary: {str(e)}", exc_info=True)
            return jsonify({'error': str(e), 'traceback': traceback.format_exc()}), 500

    def _get_ai_generated_summary(self): 
        self.logger.info("=== Starting _get_ai_generated_summary ===")
        try:
            self.logger.info("Creating AiAgentEndpoint instance")
            ai_agent_class = AiAgentEndpoint(self.base_log_parser_module)
            
            self.logger.info("Calling process_ulog_results_ai")
            ai_response = ai_agent_class.process_ulog_results_ai()
            
            print("reponse from llm")
            print(ai_response)
            print("************************************")

            self.logger.info(f"Raw AI processing type: {type(ai_response)}")
            
            # Check if we got a Pydantic model (has model_dump method)
            if hasattr(ai_response, 'model_dump'):
                self.logger.info("Response is a Pydantic model, converting to dict")
                return ai_response.model_dump()
                
            # If the response is a string (fallback from parsing error)
            elif isinstance(ai_response, str):
                self.logger.info("AI response is a string")
                return ai_response
                
            # If it's a LangChain message object with content
            elif hasattr(ai_response, 'content'):
                self.logger.info("AI response is a LangChain message")
                return ai_response.content
                
            # If it's a dict with a 'text' field (from older LangChain)
            elif isinstance(ai_response, dict) and 'text' in ai_response:
                self.logger.info("Extracting 'text' field from ai response dict")
                return ai_response['text']
                
            # For any other type of response
            else:
                self.logger.info(f"Converting AI response of type {type(ai_response)} to string")
                return str(ai_response)
            
        except Exception as e:
            self.logger.error(f"Error generating AI response: {str(e)}", exc_info=True)
            return f"Error generating summary: {str(e)}"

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
                process_ulog_data = ProcessUlogData(
                    processing_mode="single", 
                    ulog_files=files
                )
            else:
                process_ulog_data = ProcessUlogData(
                    processing_mode="batch", 
                    ulog_files=files 
                )
                
            results, self.base_log_parser_module = process_ulog_data.get_results()
            self.last_processed_data = results
            return jsonify(results)
                
        except Exception as e:
            self.logger.error(f'Error in upload route: {str(e)}', exc_info=True)
            return jsonify({'error': str(e)}), 500

    def run(self, host='0.0.0.0', debug=True):
        self.app.run(host=host, debug=debug)

if __name__ == '__main__':
    ulog_handler = UlogHandler()
    ulog_handler.run()