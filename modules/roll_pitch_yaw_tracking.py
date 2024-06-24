import numpy as np 
import datetime
import math 
class RollPitchYawTracking: 
    def __init__(self, *args, **kwargs):
        self.ards = args
        self.vehicle_attitude = kwargs.get('vehicle_attitude')
        self.vehicle_attitude_setpoint = kwargs.get('vehicle_attitude_setpoint')
        self.vehicle_status = kwargs.get('vehicle_status')
        self.vehicle_land_detected = kwargs.get('vehicle_land_detected')

    def quaternion_to_euler(self, w, x, y, z):
        # Roll (x-axis rotation)
        t0 = +2.0 * (w * x + y * z)
        t1 = +1.0 - 2.0 * (x * x + y * y)
        roll = np.arctan2(t0, t1)
        
        # Pitch (y-axis rotation)
        t2 = +2.0 * (w * y - z * x)
        # Clamping the pitch calculation to the range [-1, 1] to avoid out of range errors in asin
        t2 = np.clip(t2, -1.0, 1.0)
        pitch = np.arcsin(t2)
        
        # Yaw (z-axis rotation)
        t3 = +2.0 * (w * z + x * y)
        t4 = +1.0 - 2.0 * (y * y + z * z)
        yaw = np.arctan2(t3, t4)
        
        return roll, pitch, yaw  # Returns roll, pitch, yin radians        

    def get_ts_auto_flt_modes(self): 
        #TODO: wrap the logic below into a function, to be used across
        prev_flt_mode = None
        auto_flt_mode_ts = []
        nonauto_flt_mode_ts = []
        window_ts =[]
        window_index = 0
        window_started = False
        flt_mode = None
        for index, ts in enumerate(self.vehicle_status["timestamp"]):  
            flt_mode = self.vehicle_status["nav_state"][index-1]   
            if flt_mode != prev_flt_mode:
                if (flt_mode == 2 or flt_mode == 3 or flt_mode == 4 or flt_mode == 5):
                    if window_started is False:
                        window_ts.append(self.vehicle_status["timestamp"][index])
                        window_started = True
                else: 
                    if window_started is True: 
                        window_ts.append(self.vehicle_status["timestamp"][index])
                        window_started = False
                
            elif (index == len(self.vehicle_status["nav_state"])-1) and (window_started is True):
                window_ts.append(self.vehicle_status["timestamp"][index])
                window_started = False

            prev_flt_mode = flt_mode
        return window_ts
    # slice and get the setpoint only  when they are in auto modes 
    # ts: timestamps that need to get sliced
    # window_ts: auto mode ts
    def extract_ts_window_gates(self, window_ts):
        sliced_ts = []
        index = 0
        while(index < len(window_ts)):
            start_ts = window_ts[index]
            end_ts = window_ts[index+1]
            index = index+2
        return window_ts        

    def extract_orientations_in_auto_fltmode(self, window_gates_ts):
        window_index = 0
        rollpitchyaw_auto_fltmode_ts = []
        roll_est, pitch_est, yaw_est, roll_setpoint, pitch_setpoint, yaw_setpoint = [], [], [], [], [], []
        print("window gates",window_gates_ts)
        print("vehicle attitude: ", len(self.vehicle_attitude["timestamp"]))
        print("vehicle setpoint:", len(self.vehicle_attitude_setpoint["timestamp"]))
        print("vehicle status:", len(self.vehicle_status["timestamp"]))

        vehicle_attitude_setpoint_auto_list = [] # setpoint values getting sent to the drone
        vehicle_attitude_auto_list = [] #raw quaternions from the drone, getting published at a higher rate
        
        for index,ts in enumerate(self.vehicle_attitude["timestamp"]):
            if ts >= window_gates_ts[window_index] and ts <= window_gates_ts[window_index+1]:
                tmp_vehicle_attitude_auto_dict = {"timestamp": None, "roll": None, "pitch": None, "yaw": None}
                tmp_roll_est, tmp_pitch_est, tmp_yaw_est = self.quaternion_to_euler(self.vehicle_attitude['q[0]'][index], self.vehicle_attitude['q[1]'][index], self.vehicle_attitude['q[2]'][index], self.vehicle_attitude['q[3]'][index])
                tmp_vehicle_attitude_auto_dict["timestamp"] = self.vehicle_attitude["timestamp"][index]
                tmp_vehicle_attitude_auto_dict["roll"] = tmp_roll_est
                tmp_vehicle_attitude_auto_dict["pitch"] = tmp_pitch_est
                tmp_vehicle_attitude_auto_dict["yaw"]= tmp_yaw_est
                vehicle_attitude_auto_list.append(tmp_vehicle_attitude_auto_dict)
            elif ts > window_gates_ts[window_index+1]:
                window_index+2

        window_index = 0
        for index, ts in enumerate(self.vehicle_attitude_setpoint["timestamp"]):
            if ts >= window_gates_ts[window_index] and ts <= window_gates_ts[window_index+1]:
                tmp_vehicle_attitude_setpoint_auto_dict = {"timestamp": None, "roll": None, "pitch": None, "yaw": None}
                tmp_roll_est, tmp_pitch_est, tmp_yaw_est = self.quaternion_to_euler(self.vehicle_attitude['q[0]'][index], self.vehicle_attitude['q[1]'][index], self.vehicle_attitude['q[2]'][index], self.vehicle_attitude['q[3]'][index])
                tmp_vehicle_attitude_setpoint_auto_dict["timestamp"] = self.vehicle_attitude_setpoint["timestamp"][index]
                tmp_vehicle_attitude_setpoint_auto_dict["roll"] = self.vehicle_attitude_setpoint['roll_body'][index]
                tmp_vehicle_attitude_setpoint_auto_dict["pitch"] = self.vehicle_attitude_setpoint['pitch_body'][index]
                tmp_vehicle_attitude_setpoint_auto_dict["yaw"] = self.vehicle_attitude_setpoint['pitch_body'][index]
                vehicle_attitude_setpoint_auto_list.append(tmp_vehicle_attitude_setpoint_auto_dict)
            elif ts > window_gates_ts[window_index+1]:
                window_index+2

        vehicle_attitude_auto_list = vehicle_attitude_auto_list[::-1]
        vehicle_attitude_setpoint_auto_list = vehicle_attitude_setpoint_auto_list[::-1]
        return vehicle_attitude_auto_list, vehicle_attitude_setpoint_auto_list
    
    def check_tracking(self, raw_data_from_drone_list, setpoint_data_list, key): 
        index = 1
        tracking_ok = True
        tracking_threshold = 0.0872665 # rad, 5 degrees
        with open("testrun.csv", 'a') as file: 
            for value in setpoint_data_list:
                while (int(value["timestamp"]) - int(raw_data_from_drone_list[index]["timestamp"]))/ 1000000 <= 0.1: 
                    tracking_ok = abs((value[key] - raw_data_from_drone_list[index][key]))<tracking_threshold
                    index+=1
                    file.write(str(value[key] - raw_data_from_drone_list[index][key])+"\n")
                    if not tracking_ok: 
                        print("not tracking", (value[key] - raw_data_from_drone_list[index][key]))
                        print(index)
                        return tracking_ok, (value[key] - raw_data_from_drone_list[index][key])
        return tracking_ok, None

    def rollpitchyaw_tracking_check(self): 
        ts_in_auto = self.get_ts_auto_flt_modes()
        window_gates = self.extract_ts_window_gates(ts_in_auto)
        vehicle_attitude_auto_list, vehicle_attitude_setpoint_auto_list = self.extract_orientations_in_auto_fltmode(window_gates)
        
        roll_ok, err_roll_value = self.check_tracking(vehicle_attitude_auto_list, vehicle_attitude_setpoint_auto_list, "roll")
        pitch_ok, err_pitch_value = self.check_tracking(vehicle_attitude_auto_list, vehicle_attitude_setpoint_auto_list, "pitch")
        yaw_ok, err_yaw_value = self.check_tracking(vehicle_attitude_auto_list, vehicle_attitude_setpoint_auto_list, "yaw")
        
        return roll_ok, pitch_ok, yaw_ok, err_roll_value, err_pitch_value, err_yaw_value
        
    def tracking_ok(self): 
        roll_pitch_yaw_tracking = {}
        roll_ok, pitch_ok, yaw_ok, err_roll_value, err_pitch_value, err_yaw_value = self.rollpitchyaw_tracking_check()
        
        roll_pitch_yaw_tracking["status"] = bool(roll_ok and pitch_ok and yaw_ok)      

        # only display error values, when there is incorrect data
        if roll_pitch_yaw_tracking["status"] == False: 
            roll_pitch_yaw_tracking["value"] = {
                "roll_err_val" : err_roll_value, 
                "pitch_pitch" : err_pitch_value,
                "yaw_tracking_OK" : err_yaw_value
            }
        return roll_pitch_yaw_tracking