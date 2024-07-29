# server.py
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask import Response
from pyulog import ULog
from collections import OrderedDict

from modules.process_ulog_data import ProcessUlogData

app = Flask(__name__)
CORS(app)

def display_results_to_webpage(output):
    return Response(output, content_type='text/plain')

@app.route('/upload', methods=['POST'])
def main_function():
    customer_log_file = request.files['customerLog']
    customer_ulog_file_object = ULog(customer_log_file.stream)

    process_ulog_data =  ProcessUlogData(ulog_file_object=customer_ulog_file_object)
    results = process_ulog_data.get_results()
    
    return jsonify(results)

if __name__ == '__main__':
    app.run()