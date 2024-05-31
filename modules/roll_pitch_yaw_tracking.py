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
        for index, flt_mode in enumerate(self.vehicle_status["nav_state"]): 
            if flt_mode != prev_flt_mode:
                if (flt_mode == 2 or flt_mode == 3 or flt_mode == 4 or flt_mode == 5):
                    if window_started is False:
                        window_ts.append(self.vehicle_status["timestamp"][index])
                        window_started = True
                        # print(window_ts)  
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
        print("vehicle attitude: ", len(self.vehicle_attitude["timestamp"]))
        print("vehicle setpoint:", len(self.vehicle_attitude_setpoint["timestamp"]))
        print("vehicle status:", len(self.vehicle_status["timestamp"]))

        print(self.vehicle_attitude["timestamp"][0:10])
        print(self.vehicle_attitude_setpoint["timestamp"][0:10])
        print(window_gates_ts[0])
        print("************************************************")

        # for setpoint_index, setpoint_ts in enumerate(self.vehicle_attitude_setpoint["timestamp"]):
        #     for att_index, att_ts in enumerate(self.vehicle_attitude["timestamp"]):
        #         if setpoint_ts 

        for index, ts in enumerate(self.vehicle_attitude["timestamp"]): 
            if ts >= window_gates_ts[window_index] and ts <= window_gates_ts[window_index+1]:
                # print(ts)
                tmp_roll_est, tmp_pitch_est, tmp_yaw_est = self.quaternion_to_euler(self.vehicle_attitude['q[0]'][index], self.vehicle_attitude['q[1]'][index], self.vehicle_attitude['q[2]'][index], self.vehicle_attitude['q[3]'][index])
                roll_est.append({"timestamp": ts, "value": tmp_roll_est})
                pitch_est.append({"timestamp": ts, "value": tmp_pitch_est})
                yaw_est.append({"timestamp":ts, "value": tmp_yaw_est})
            elif ts > window_gates_ts[window_index+1]:
                window_index+2
        
        window_index = 0
        for index, ts in enumerate(self.vehicle_attitude_setpoint["timestamp"]):
            ts = self.vehicle_attitude_setpoint["timestamp"][index] 
            if ts >= window_gates_ts[window_index] and ts <= window_gates_ts[window_index+1]:
                roll_setpoint.append({"timestamp": ts, "value": self.vehicle_attitude_setpoint['roll_body'][window_index]})
                pitch_setpoint.append({"timestamp": ts, "value": self.vehicle_attitude_setpoint['pitch_body'][window_index]})
                yaw_setpoint.append({"timestamp": ts, "value": self.vehicle_attitude_setpoint['yaw_body'][window_index]})
            elif ts > window_gates_ts[window_index+1]:
                window_index+2
            
                
        return roll_est, pitch_est, yaw_est, roll_setpoint, pitch_setpoint, yaw_setpoint

    def find_closest_timestamp(self, target, timestamps):
        pos = bisect_left(timestamps, target)
        if pos == 0:
            return timestamps[0]
        if pos == len(timestamps):
            return timestamps[-1]
        before = timestamps[pos - 1]
        after = timestamps[pos]
        if after - target < target - before:
            return after
        else:
            return before

    def compare_values(self, estimated_values, setpoint_values):
        count = 0 
        while count < 5: 
            # print(estimated_values[count])
            # print(setpoint_values[count])
            count +=1

        # estimated_ts = 
        # setpoint_ts = 
        # for value in estimated_values:

        #     closest_setpoint_ts = find_closest_timestamp(est_ts, setpoint_timestamps)
        # est_value = estimated_dict[est_ts]
        # setpoint_value = setpoint_dict[closest_setpoint_ts]
        # diff = est_value - setpoint_value
        # result.append({
        #     "timestamp": est_ts.isoformat(),
        #     "estimated_value": est_value,
        #     "setpoint_timestamp": closest_setpoint_ts.isoformat(),
        #     "setpoint_value": setpoint_value,
        #     "diff": diff
        # })


    def compute_diff(self, roll_est, pitch_est, yaw_est, roll_setpoint, pitch_setpoint, yaw_setpoint): 
        roll_diff, pitch_diff, yaw_diff = [],[],[]

        roll_diff = self.compare_values(roll_est, roll_setpoint)
        pitch_diff = self.compare_values(pitch_est, pitch_setpoint)
        yaw_diff = self.compare_values(yaw_est, yaw_setpoint)

        count = 0 
        while count < 10:
            # print(roll_est[count])
            # print(roll_setpoint[count])
            count +=1

        # if len(roll_est[) < len(roll_setpoint):
        #     roll_diff = def get_diff(len(roll_est[), roll_est, roll_setpoint, )
        # else: 
        #     roll_diff = def get_diff(len(roll_setpoint), roll_setpoint, roll_est)
        
        # i = 0
        # while i < max_index: 
        #     roll_est[]

        # if len(roll_est[) < len(roll_setpoint):
        #     for index, item in enumerate(roll_est): 
        #         if roll_est['timestamp'][index]
        # else: 
        #     ts_array = roll_est[
        # pitch

        # yaw


    def rollpitchyaw_tracking_check(self): 
        ts_in_auto = self.get_ts_auto_flt_modes()
        window_gates = self.extract_ts_window_gates(ts_in_auto)
        roll_est, pitch_est, yaw_est, roll_setpoint, pitch_setpoint, yaw_setpoint = self.extract_orientations_in_auto_fltmode(window_gates)
        print(len(roll_est), len(pitch_est), len(yaw_est), len(roll_setpoint), len(pitch_setpoint), len(yaw_setpoint))
        roll_diff, pitch_diff, yaw_diff = self.compute_diff(roll_est, pitch_est, yaw_est, roll_setpoint, pitch_setpoint, yaw_setpoint)
        return roll_diff, pitch_diff, yaw_diff

    def tracking_ok(self): 
        roll_pitch_yaw_tracking = {}
        self.rollpitchyaw_tracking_check()
        roll_ok, pitch_ok, yaw_ok = self.rollpitchyaw_tracking_check()

        roll_pitch_yaw_tracking["status"] = roll_ok and pitch_ok and yaw_ok        

        roll_pitch_yaw_tracking["value"] = {
            "roll_tracking_OK" : roll_ok, 
            "pitch_tracking_OK" : pitch_ok,
            "yaw_tracking_OK" : yaw_ok
        }

        return roll_pitch_yaw_tracking