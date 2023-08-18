# server.py
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask import Response
from pyulog import ULog

app = Flask(__name__)
CORS(app)

def diff_params(customer_ulg_file, default_ulg_file):
    # this is how u access the ulog params
    customer_params = customer_ulg_file.initial_parameters 
    default_params = default_ulg_file.initial_parameters
    
    return compare_params(customer_params, default_params)

def compare_params(customerParamDict, defaultParamDict):
    keys1 = set(customerParamDict.keys())
    keys2 = set(defaultParamDict.keys())

    shared_keys = keys1 & keys2
    # unique_to_customerParamDict = keys1 - keys2
    # unique_to_defaultParamDict = keys2 - keys1

    output = ["<table><tr><th>Key</th><th>Customer Params</th><th>Default Params</th></tr>"]

    for key in shared_keys:
        if customerParamDict[key] != defaultParamDict[key]:
            output.append(f'<tr><td>{key}</td><td>{customerParamDict[key]}</td><td>{defaultParamDict[key]}</td></tr>')

    # for key in unique_to_customerParamDict:
    #     output.append(f'<tr><td>{key}</td><td>{customerParamDict[key]}</td><td>N/A</td></tr>')

    # for key in unique_to_defaultParamDict:
    #     output.append(f'<tr><td>{key}</td><td>N/A</td><td>{defaultParamDict[key]}</td></tr>')

    output.append("</table>")
    return ''.join(output)

def compare_fw(customerParamDict, defaultParamDict):
    output = ["<table><tr><th>Key</th><th>Customer FW</th><th>Default FW</th></tr>"]
    
    for key in customerParamDict.keys():
        
        if key not in customerParamDict.keys():
            output.append(f'<tr><td>{key}</td><td>N/A</td><td>{defaultParamDict[key]}</td></tr>')
        elif key not in defaultParamDict.keys():
            output.append(f'<tr><td>{key}</td><td>{customerParamDict[key]}</td><td>N/A</td></tr>')
        else: 
            output.append(f'<tr><td>{key}</td><td>{customerParamDict[key]}</td><td>{defaultParamDict[key]}</td></tr>')
    output.append("</table>")
    return ''.join(output)

def display_results_to_webpage(output):
    return Response(output, content_type='text/plain')

def ulog_messages_parser(ulog_file): 
    for m in ulog_file.logged_messages:
        print(m)
        m1, s1 = divmod(int(m.timestamp/1e6), 60)
        h1, m1 = divmod(m1, 60)
        return "{:d}:{:02d}:{:02d} {:}: {:}".format(
            h1, m1, s1, m.log_level_str(), m.message)

def fw_check(customer_ulg_file, default_ulg_file):
    customer_param_dict = customer_ulg_file.msg_info_dict
    default_param_dict = default_ulg_file.msg_info_dict
    
    return compare_fw(customer_param_dict, default_param_dict)

def process_data(customer_ulg_file):
    # Create empty lists to store the timestamps and accelerometer data
    timestamps_to_plot = []
    output = ["<table><tr><th>Timestamp</th><th>accel_0</th><th>accel_1</th><th>accel_2</th></tr>"]

    # Iterate over the data_list
    for data in customer_ulg_file.data_list:
        if data.name == 'sensor_combined':
            # Get the timestamps and accelerometer data
            timestamps = data.data['timestamp']
            accel_0_data = data.data['accelerometer_m_s2[0]']
            accel_1_data = data.data['accelerometer_m_s2[1]']
            accel_2_data = data.data['accelerometer_m_s2[2]']
            
            # Iterate over the accelerometer data
            for i in range(len(timestamps)):
                # Check if any 'accelerometer_m_s2' field is greater than 25
                if accel_0_data[i] > 25 or accel_1_data[i] > 25 or accel_2_data[i] > 25:
                    timestamps_to_plot.append(timestamps[i])
                    output.append(f'<tr><td>{timestamps[i]}</td><td>{accel_0_data[i]}</td><td>{accel_1_data[i]}</td><td>{accel_2_data[i]}</td></tr>')


    # Combine the table and the plot
    return ''.join(output)

@app.route('/upload', methods=['POST'])
def main_function():
    customer_log_file = request.files['customerLog']
    default_log_file = request.files['defaultLog']

    customer_ulg_file = ULog(customer_log_file.stream)
    default_ulg_file = ULog(default_log_file.stream)

    output1 = diff_params(customer_ulg_file, default_ulg_file)
    output2 = ulog_messages_parser(customer_ulg_file)
    output3 = fw_check(customer_ulg_file, default_ulg_file)
    output4 = process_data(customer_ulg_file)

    print(output4)
    return jsonify({"output1": output1, "output2": output2, "output3": output3, "output4": output4})

if __name__ == '__main__':
    app.run()