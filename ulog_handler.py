# server.py
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask import Response
from pyulog import ULog

app = Flask(__name__)
CORS(app)

def parse_ulog_output(ulog_file):
    # this is how u access the ulog params
    output = ulog_file.initial_parameters
    print(output)
    output = "\n".join([str(msg) for msg in output])
    return output

def display_results_to_webpage(output):
    return Response(output, content_type='text/plain')

def ulog_messages_parser(ulog_file): 
    for m in ulog_file.logged_messages:
        m1, s1 = divmod(int(m.timestamp/1e6), 60)
        h1, m1 = divmod(m1, 60)
        return "{:d}:{:02d}:{:02d} {:}: {:}".format(
            h1, m1, s1, m.log_level_str(), m.message)



@app.route('/upload', methods=['POST'])
def main_function():
    file = request.files['file']
    ulog_file = ULog(file.stream)
    output1 = parse_ulog_output(ulog_file)
    output2 = ulog_messages_parser(ulog_file)
    return jsonify({"output1": output1, "output2": output2})


if __name__ == '__main__':
    app.run()