# server.py
from flask import Flask, request
from flask_cors import CORS
from flask import Response
from pyulog import ULog

app = Flask(__name__)
CORS(app)

@app.route('/upload', methods=['POST'])
def upload_file():
    file = request.files['file']
    ulog_file = ULog(file.stream)
    output = ulog_file.get_default_parameters(0)
    output = "\n".join([str(msg) for msg in output])
    return Response(output, content_type='text/plain')

if __name__ == '__main__':
    app.run()