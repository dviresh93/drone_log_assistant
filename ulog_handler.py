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
    
    
    version = customer_ulg_file.msg_info_dict
    print(version['ver_sw'])
    print(version['ver_sw_release'])
    print(version['ver_vendor_sw_release'])
    print(version['ver_hw'])
    print(version['ver_hw_subtype'])
    print(version['sys_name'])
    print(version['sys_os_name'])
    print(version['ver_sw_branch'])
    print(version['sys_os_ver'])
    print(version['ver_oem'])
    print(version['sys_os_ver_release'])
    

        
    # print(customer_ulg_file.get_version_info_str)
    # extract the firmware version
    # fw_git = customer_params.get('ver_git', 'N/A')
    # fw_hw = customer_params.get('ver_hw', 'N/A')

    # if fw_git is not None:
    #     print(f"Firmware git hash: {fw_git.message}")
    # else:
    #     print("Firmware git hash: N/A")
    # print(f"Firmware version (git): {fw_git}")
    # print(f"Firmware version (hardware): {fw_hw}")
    # print(customer_params)
    # output = "\n".join([str(msg) for msg in customer_params])
    return compare_dicts(customer_params, default_params)

def compare_dicts(customerParamDict, defaultParamDict):
    keys1 = set(customerParamDict.keys())
    keys2 = set(defaultParamDict.keys())

    shared_keys = keys1 & keys2
    unique_to_customerParamDict = keys1 - keys2
    unique_to_defaultParamDict = keys2 - keys1

    output = ["<table><tr><th>Key</th><th>Customer Params</th><th>Default Params</th></tr>"]

    for key in shared_keys:
        if customerParamDict[key] != defaultParamDict[key]:
            output.append(f'<tr><td>{key}</td><td>{customerParamDict[key]}</td><td>{defaultParamDict[key]}</td></tr>')

    for key in unique_to_customerParamDict:
        output.append(f'<tr><td>{key}</td><td>{customerParamDict[key]}</td><td>N/A</td></tr>')

    for key in unique_to_defaultParamDict:
        output.append(f'<tr><td>{key}</td><td>N/A</td><td>{defaultParamDict[key]}</td></tr>')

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

@app.route('/upload', methods=['POST'])
def main_function():
    customer_log_file = request.files['customerLog']
    default_log_file = request.files['defaultLog']

    customer_ulg_file = ULog(customer_log_file.stream)
    default_ulg_file = ULog(default_log_file.stream)

    output1 = diff_params(customer_ulg_file, default_ulg_file)
    output2 = ulog_messages_parser(customer_ulg_file)

    print(output2)
    return jsonify({"output1": output1, "output2": output2})

if __name__ == '__main__':
    app.run()