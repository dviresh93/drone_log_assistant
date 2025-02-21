# server.py
import logging
import os
from flask import Flask, request, jsonify, Response, send_file
from flask_cors import CORS
from pyulog import ULog
from collections import OrderedDict
import glob
from datetime import datetime

from modules.process_ulog_data import ProcessUlogData

class UlogHandler:
    def __init__(self): 
        # Configure logging
        logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s') 
        
        # Configure Flask app
        self.app = Flask(__name__)
        CORS(self.app)
        self.logger = logging.getLogger(__name__)
        self.last_processed_data = None
        
        # Register routes
        self._register_routes()

    def _register_routes(self):
        self.app.route('/upload', methods=['POST'])(self.main_function)
        self.app.route('/download_app_log', methods=['GET'])(self.download_app_log)
        self.app.route('/download_batch_log', methods=['GET'])(self.download_batch_log)
        self.app.route('/download_param_diff', methods=['GET'])(self.download_param_diff)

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
                return send_file(
                    log_file_path,
                    as_attachment=True,
                    download_name=latest_log
                )
            else:
                return jsonify({'error': 'Log file not found'}), 404
                
        except Exception as e:
            return jsonify({'error': f'An error occurred while downloading the batch log: {str(e)}'}), 500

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
                
            results = process_ulog_data.get_results()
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