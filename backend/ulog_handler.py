# server.py
import logging
import os
from flask import Flask, request, jsonify, Response, send_file
from flask_cors import CORS
from pyulog import ULog
from collections import OrderedDict

from modules.process_ulog_data import ProcessUlogData

# Configure logging
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s %(levelname)s %(message)s')

app = Flask(__name__)
CORS(app)

last_processed_data = None

def display_results_to_webpage(output):
    return Response(output, content_type='text/plain')

@app.route('/download_app_log', methods=['GET'])
def download_app_log():
    try:
        directory = "logs/ulog_parser_app_report/"
        
        if not os.path.exists(directory):
            return jsonify({'error': 'Log directory not found'}), 404
            
        # Get list of all log files in the directory
        log_files = [f for f in os.listdir(directory) if f.endswith('.txt')]
        
        if not log_files:
            return jsonify({'error': 'No log files found'}), 404
            
        # Sort files by modification time to get the most recent one
        latest_log = max(log_files, key=lambda x: os.path.getmtime(os.path.join(directory, x)))
        log_file_path = os.path.join(directory, latest_log)
        
        if os.path.exists(log_file_path):
            print(f"Found latest log file: {log_file_path}")
            return send_file(
                log_file_path,
                as_attachment=True,
                download_name=latest_log
            )
        else:
            return jsonify({'error': 'Log file not found'}), 404
            
    except Exception as e:
        print(f"Error in download_app_log: {str(e)}")
        return jsonify({'error': f'An error occurred while downloading the application log: {str(e)}'}), 500

@app.route('/download_batch_log', methods=['GET'])
def download_batch_log():
    try:
        directory = "logs/ulog_parser_app_report/"
        
        if not os.path.exists(directory):
            return jsonify({'error': 'Log directory not found'}), 404
            
        # Get list of all batch log files in the directory
        log_files = [f for f in os.listdir(directory) if 'batch' in f and f.endswith('.txt')]
        
        if not log_files:
            return jsonify({'error': 'No batch log files found'}), 404
            
        # Sort files by modification time to get the most recent one
        latest_log = max(log_files, key=lambda x: os.path.getmtime(os.path.join(directory, x)))
        log_file_path = os.path.join(directory, latest_log)
        print("latest_log", latest_log)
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

@app.route('/download_param_diff', methods=['GET'])
def download_param_diff():
    try:
        if last_processed_data is None:
            print("No data has been processed yet")  # Debug log
            return jsonify({'error': 'No data has been processed yet'}), 400

        print("Looking for Param Diff in results")  # Debug log
        for result in last_processed_data:
            if result.get('key') == 'Param Diff check':
                file_path = result.get('value', {}).get('value', {}).get('Download Report')
                print(f"Found file path: {file_path}")  # Debug log
                
                if file_path and os.path.exists(file_path):
                    print(f"File exists, attempting to send: {file_path}")  # Debug log
                    
                    # Use the original uploaded filename for the download
                    original_filename = os.path.basename(file_path)  # Get the original filename
                    return send_file(
                        file_path,
                        as_attachment=True,
                        download_name=original_filename  # Set the download name to the original filename
                    )
                else:
                    print(f"File path invalid or file doesn't exist: {file_path}")  # Debug log

        print("Parameter difference file not found in results")  # Debug log
        return jsonify({'error': 'Parameter difference file not found'}), 404

    except Exception as e:
        print(f"Error in download_param_diff: {str(e)}")  # Debug log
        return jsonify({'error': f'An error occurred while downloading the file: {str(e)}'}), 500

@app.route('/upload', methods=['POST'])
def main_function():
    global last_processed_data
    try:
        # Debug logging
        files = request.files.getlist('customerLog')
        logging.info('Number of files received: %d', len(files))

        if len(files) == 1:
            # Single file processing - existing logic
            logging.info('Processing mode: Single')
            
            # customer_ulog_file_object = ULog(customer_log_file.stream)
            process_ulog_data = ProcessUlogData(
                processing_mode = "single", 
                ulog_files = files
            )
            results = process_ulog_data.get_results()
            last_processed_data = results
            
            logging.info('Single file processing completed successfully')
            return jsonify(results)
        else:
            # Batch processing with detailed logging
            logging.info('Processing mode: Batch')

            process_ulog_data = ProcessUlogData(
                processing_mode = "batch", 
                ulog_files = files 
            )
            results = process_ulog_data.get_results()
            last_processed_data = results
            
            logging.info('Batch file processing completed successfully')
            return jsonify(results)
            
    except Exception as e:
        logging.error('Error in upload route: %s', e, exc_info=True)
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # specifying host=0.0.0.0 is important because, by default it listens to 127.0.0.1

    # If you do not explicitly set the host address to 0.0.0.0 in your Flask application
    # it will default to 127.0.0.1 (localhost).This means the application will only be 
    # accessible from within the container itself and not from the host machine or any 
    # other external network.
    # 
    # So i open application my browser, and backend is to listen at 127.0.0.1, it will never 
    # get the file from my browser, because the application is running outside the docker container

    # thats why its important to set host=0.0.0;0
    app.run(host='0.0.0.0', debug=True)