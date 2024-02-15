# server.py
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask import Response
from pyulog import ULog


from modules.accel_status import AccelStatus
from modules.gyro_status import GyroStatus  # Assuming you meant GyroStatus instead of gyroStatus for consistency
from modules.battery_status import BatteryStatus
from modules.manual_control_setpoints import ManualControlSetpoint
from modules.check_firmware_status import FirmwareInfo  # Assuming the file name was a typo and should be check_firmware_status.py
from modules.actuator_status import ActuatorStatus
from modules.parse_logged_messages import LoggedMessages
from modules.gps_status import GpsStatus


app = Flask(__name__)
CORS(app)

# thresholds -obsolte still keeping them 
ACCEL_READING_MAX = 25
ACCEL_READING_MIN = -25

BAT_VOLTAGE_MAX_V = 4.2 # per cell 
BAT_VOLTAGE_MIN_V = 2.5 # per cell 

log_inspect_dict = {}
data_dict = {}

time_of_crash = None

def display_results_to_webpage(output):
    return Response(output, content_type='text/plain')

def ulog_messages_parser(ulog_file): 
    for m in ulog_file.logged_messages:
        print(m)
        m1, s1 = divmod(int(m.timestamp/1e6), 60)
        h1, m1 = divmod(m1, 60)
        return "{:d}:{:02d}:{:02d} {:}: {:}".format(
            h1, m1, s1, m.log_level_str(), m.message)

def create_dict_from_ulg(ulg_file):
    bat_count=0
    for data in ulg_file.data_list:
        if "battery_status" in data.name: 
            # having to handle this battery by battery basis because in data.name - both the 
            # battery are tagged as 'battery_status', so i am creating a counter variable that 
            # seperates out batteries 
            if bat_count == 0: 
                data_dict["battery_status_0"] = data.data
                bat_count+=1
            elif bat_count == 1: 
                data_dict["battery_status_1"] = data.data
                bat_count+=1
        if "actuator_outputs" in data.name: 
            if data.data['noutputs'][0] == 8: 
                data_dict['actuator_outputs_0'] = data.data
            elif data.data['noutputs'][1] == 4: 
                data_dict['actuator_outputs_1'] = data.data
        else: 
            data_dict[data.name] = data.data

    if bat_count != 2: 
        print("2 BATTERIES NOT PRESENT!!") 
        return False
    else: 
        bat_count = 0

    return ulg_file

def battery_status_to_html(battery_check_output):
    # TODO: put them inside a utility class
    output = ["<table><tr><th>Battery</th><th>Status</th></tr>"]
    for battery, status in battery_check_output.items():
        output.append(f'<tr><td>{battery}</td><td>{status}</td></tr>')
    output.append("</table>")
    return ''.join(output)

def gps_status_to_html(gps_status_dict):
    # TODO: put them inside a utility class
    output = ["<table><tr><th>GPS Check</th><th>Status</th></tr>"]
    for check, status in gps_status_dict.items():
        output.append(f'<tr><td>{check}</td><td>{status}</td></tr>')
    output.append("</table>")
    return ''.join(output)

def acc_status_to_html(accel_status_dict):
    # TODO: put them inside a utility class
    output = ["<table><tr><th>Accelerometer Check</th><th>Status</th></tr>"]
    for check, status in accel_status_dict.items():
        output.append(f'<tr><td>{check}</td><td>{status}</td></tr>')
    output.append("</table>")
    return ''.join(output)

@app.route('/upload', methods=['POST'])
def main_function():

    customer_ulg_file = None
    customer_log_file = None
    customer_log_file = request.files['customerLog']
    ulg_dict = {}

    customer_ulg_file = ULog(customer_log_file.stream)

    # get all the contents from ulg file in form of dict
    # and preprocess the data
    ulg_dict = create_dict_from_ulg(customer_ulg_file)
    
    #TODO: see if this makes sense for it to be here
    accel_status_instance = AccelStatus(data = data_dict['sensor_combined'])
    gyro_status_instance = GyroStatus(data = data_dict['sensor_combined'])
    battery_status_instance = BatteryStatus(bat0_data = data_dict['battery_status_0'], bat1_data = data_dict['battery_status_1'])
    manual_control_setpoints_instance = ManualControlSetpoint(data = data_dict['manual_control_setpoint'])
    check_firmware_status_instance = FirmwareInfo()
    actuator_status_instance = ActuatorStatus(data = data_dict['actuator_outputs_0'])
    parse_logged_messages_instance = LoggedMessages()
    gps_status_instance = GpsStatus(data = data_dict['vehicle_gps_position'])


    # check gps 
    gps_check_output= gps_status_instance.gps_ok() 
    # check if battery data is present 
    battery_status_dict = battery_status_instance.batteries_ok()
    output2 = battery_status_to_html(battery_status_dict)

    gps_status_dict = gps_status_instance.gps_ok()
    output3 = gps_status_to_html(gps_status_dict)

    accel_status_dict = accel_status_instance.accel_ok()
    output4 = acc_status_to_html(accel_status_dict)

    results = {
        "battery_status_dict": battery_status_instance.batteries_ok(),
        "gps_status_dict": gps_status_instance.gps_ok(),
        "accel_status_dict": accel_status_instance.accel_ok(),
    }
    



    # gyro_status_dict = gyro_status_instance.gyro_ok()
    # output1 = gps_status_to_html(gps_status_dict)
    # actuator_check_output = accel_status_instance.actuator_outputs_ok()
    # accel_noise_output = accel_status_instance.accels_ok()
    # gyro_noise_output = gyro_status_instance.gyro_ok()

    # get portions of log where it is hovering 
    # check actuator outputs
    # check mag data
    # check ram usage 
    # check estimator
    # check battery data
    # check and track manual control 
    # check and track local position data values 
    # check accel and gyro noise 

    # output1: param_diff
    # output2: logged msgs
    # output3: fw diff
    # output4: crash time
    # return jsonify({"output1": output1, "output2": output2, "output3": output3, "output4": output4})
    # return jsonify({"output2": output2, "output3": output3, "output4": output4})
    # return jsonify({"ouetput2": output2, "output3": output3, "output4": output4})
    # return jsonify(results)
    return jsonify({
        "battery_status_dict": battery_status_dict,
        "gps_status_dict": gps_status_dict,
        "accel_status_dict": accel_status_dict
    })

if __name__ == '__main__':
    app.run()