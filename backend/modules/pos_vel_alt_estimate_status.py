import numpy as np

class PosVelAltEstimateStatus():
    def __init__(self, base_module_class): 
        self.base_module_class = base_module_class
        self.ulog_config = base_module_class.ulog_config
        self.vehicle_motion_state_instance = base_module_class.vehicle_motion_state_instance
        self.process_log_review_result = base_module_class.process_log_review_result
        self.is_blue = base_module_class.is_blue
        self.log_output=base_module_class.log_output
        self.vehicle_motion_ts = base_module_class.vehicle_motion_ts
        self.hover_ts = base_module_class.hover_ts
        self.vehicle_not_landed_indexes = base_module_class.vehicle_not_landed_indexes

        self.vehicle_local_position = None 
        self.vehicle_local_position_setpoint = None

        self.vehicle_global_position = None  
        self.vehicle_gps_position = None 
        self.vehicle_air_data = None 

        self.vehicle_attitude = None 
        self.vehicle_attitude_setpoint = None 
    def _check_pos_estimate_tracking_err(self, local_position_indexes, local_position_setpoint_indexes):
        pos_estimate_err_listdict_x=[]
        pos_estimate_err_listdict_y=[]
        pos_estimate_err_listdict_z=[]

        for idx in range(len(local_position_indexes)):
            lp_idx = local_position_indexes[idx]
            lp_sp_idx = local_position_setpoint_indexes[idx]
            err_x = self.vehicle_local_position["x"][lp_idx] - self.vehicle_local_position_setpoint["x"][lp_sp_idx]
            err_y = self.vehicle_local_position["y"][lp_idx] - self.vehicle_local_position_setpoint["y"][lp_sp_idx]
            err_z = self.vehicle_local_position["z"][lp_idx] - self.vehicle_local_position_setpoint["z"][lp_sp_idx] 

            if abs(err_x) > self.ulog_config.get_threshold("pos_estimate_err_x"):
                err_dict={}
                err_dict[self.vehicle_local_position["timestamp"][lp_idx]] = err_x
                pos_estimate_err_listdict_x.append(err_dict)
            elif abs(err_y) > self.ulog_config.get_threshold("pos_estimate_err_y"):
                err_dict={}
                err_dict[self.vehicle_local_position["timestamp"][lp_idx]] = err_y
                pos_estimate_err_listdict_y.append(err_dict)
            elif abs(err_z) > self.ulog_config.get_threshold("pos_estimate_err_z"):
                err_dict={}
                err_dict[self.vehicle_local_position["timestamp"][lp_idx]] = err_z
                pos_estimate_err_listdict_z.append(err_dict)

        return pos_estimate_err_listdict_x, pos_estimate_err_listdict_y, pos_estimate_err_listdict_z

    def _check_vel_estimate_tracking_err(self, local_position_indexes, local_position_setpoint_indexes):
        vel_estimate_err_listdict_x=[]
        vel_estimate_err_listdict_y=[]
        vel_estimate_err_listdict_z=[]

        for idx in range(len(local_position_indexes)):
            lp_idx = local_position_indexes[idx]
            lp_sp_idx = local_position_setpoint_indexes[idx]
        
            err_x = self.vehicle_local_position["x"][lp_idx] - self.vehicle_local_position_setpoint["x"][lp_sp_idx]
            err_y = self.vehicle_local_position["y"][lp_idx] - self.vehicle_local_position_setpoint["y"][lp_sp_idx]
            err_z = self.vehicle_local_position["z"][lp_idx] - self.vehicle_local_position_setpoint["z"][lp_sp_idx] 
            
            if abs(err_x) > self.ulog_config.get_threshold("vel_estimate_err_x"):
                err_dict={}
                err_dict[self.vehicle_local_position["timestamp"][lp_idx]] = err_x
                vel_estimate_err_listdict_x.append(err_dict)
            elif abs(err_y) > self.ulog_config.get_threshold("vel_estimate_err_y"):
                err_dict={}
                err_dict[self.vehicle_local_position["timestamp"][lp_idx]] = err_y
                vel_estimate_err_listdict_y.append(err_dict)
            elif abs(err_z) > self.ulog_config.get_threshold("vel_estimate_err_z"):
                err_dict={}
                err_dict[self.vehicle_local_position["timestamp"][lp_idx]] = err_z
                vel_estimate_err_listdict_z.append(err_dict)

        return vel_estimate_err_listdict_x, vel_estimate_err_listdict_y, vel_estimate_err_listdict_z
        
    def _fusedgps_alt_tracking(self, fused_alt_indexes, gps_indexes): 
        # here we are checking to see if the fused altitude estimate alings with real fps data
        ref_fused_idx = fused_alt_indexes[0]
        ref_gps_idx = gps_indexes[0]

        ref_fused_alt = self.vehicle_global_position["alt"][ref_fused_idx]
        ref_gps_alt = self.vehicle_gps_position["alt"][ref_gps_idx]
        
        alt_tracking_err_listdict=[]
        for idx in range(len(fused_alt_indexes)):
            temp_dict={}

            fused_alt_idx = fused_alt_indexes[idx]
            gps_alt_idx = gps_indexes[idx]

            fused_alt = abs(self.vehicle_global_position["alt"][fused_alt_idx] - ref_fused_alt)
            gps_alt = abs((self.vehicle_gps_position["alt"][gps_alt_idx] - ref_gps_alt)/1000)

            alt_tracking_err = abs(fused_alt - gps_alt)
            if alt_tracking_err > self.ulog_config.get_threshold("fusedgps_tracking_err"): 
                temp_dict[self.vehicle_global_position["timestamp"][fused_alt_idx]]=alt_tracking_err
                alt_tracking_err_listdict.append(temp_dict)

        return alt_tracking_err_listdict
    
    def _vehicle_angle_tracking(self, vehicle_attitude_indexes, vehicle_attitude_sp_indexes): 
        for idx in range(len(vehicle_attitude_indexes)): 
            roll_tracking_err_listdict=[]
            pitch_tracking_err_listdict=[]
            yaw_tracking_err_listdict=[]

            vehicle_attitude_idx =  vehicle_attitude_indexes[idx]
            vehicle_attitude_sp_idx = vehicle_attitude_sp_indexes[idx]

            q = [self.vehicle_attitude["q[0]"][vehicle_attitude_idx],
                self.vehicle_attitude["q[1]"][vehicle_attitude_idx], 
                self.vehicle_attitude["q[2]"][vehicle_attitude_idx], 
                self.vehicle_attitude["q[3]"][vehicle_attitude_idx]]
            
            q_sp = [self.vehicle_attitude_setpoint["q_d[0]"][vehicle_attitude_sp_idx],
                self.vehicle_attitude_setpoint["q_d[1]"][vehicle_attitude_sp_idx], 
                self.vehicle_attitude_setpoint["q_d[2]"][vehicle_attitude_sp_idx], 
                self.vehicle_attitude_setpoint["q_d[3]"][vehicle_attitude_sp_idx]]

            roll, pitch, yaw = self._quat_to_rpy(q)
            roll_sp, pitch_sp, yaw_sp = self._quat_to_rpy(q_sp)
            
            roll_tracking_err = abs(roll - roll_sp)
            pitch_tracking_err = abs(pitch - pitch_sp)
            yaw_tracking_err = abs(yaw - yaw_sp)

            if (roll_tracking_err > self.ulog_config.get_threshold("roll_tracking_err")): 
                temp_dict={}
                temp_dict[self.vehicle_attitude["timestamp"][vehicle_attitude_idx]] = roll_tracking_err
                roll_tracking_err_listdict.append(temp_dict)

            if (pitch_tracking_err > self.ulog_config.get_threshold("pitch_tracking_err")): 
                temp_dict={}
                temp_dict[self.vehicle_attitude["timestamp"][vehicle_attitude_idx]] = pitch_tracking_err
                pitch_tracking_err_listdict.append(temp_dict)

            if (yaw_tracking_err > self.ulog_config.get_threshold("yaw_tracking_err")): 
                temp_dict={}
                temp_dict[self.vehicle_attitude["timestamp"][vehicle_attitude_idx]] = yaw_tracking_err
                yaw_tracking_err_listdict.append(temp_dict)

        return roll_tracking_err_listdict, pitch_tracking_err_listdict, yaw_tracking_err_listdict
    
    import numpy as np

    def _quat_to_rpy(self, q):
        """
        Convert quaternion to roll, pitch, yaw angles in radians.
        Input quaternion format: [w, x, y, z]
        Returns: roll, pitch, yaw (in radians)
        """
        # Extract quaternion components
        w, x, y, z = q
        
        # Roll (x-axis rotation)
        sinr_cosp = 2 * (w * x + y * z)
        cosr_cosp = 1 - 2 * (x * x + y * y)
        roll = np.arctan2(sinr_cosp, cosr_cosp)
        
        # Pitch (y-axis rotation)
        sinp = 2 * (w * y - z * x)
        pitch = np.arcsin(sinp)
        
        # Yaw (z-axis rotation)
        siny_cosp = 2 * (w * z + x * y)
        cosy_cosp = 1 - 2 * (y * y + z * z)
        yaw = np.arctan2(siny_cosp, cosy_cosp)
        
        return roll, pitch, yaw


    def _get_local_position_setpoint_indexes(self, timestamps):
            local_position_setpoint_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.vehicle_local_position_setpoint["timestamp"], timestamps)
            tmp_ts = []
            for idx in local_position_setpoint_indexes: 
                tmp_ts.append(self.vehicle_local_position_setpoint["timestamp"][idx]/1000000)
            local_position_indexs = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.vehicle_local_position["timestamp"], tmp_ts)
            return local_position_indexs, local_position_setpoint_indexes
    
    def _get_vehicle_attitude_indexes(self, timestamps):
        vehicle_attitude_sp_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.vehicle_attitude_setpoint["timestamp"], timestamps)
        temp_ts = []
        for idx in vehicle_attitude_sp_indexes: 
            temp_ts.append(self.vehicle_attitude_setpoint["timestamp"][idx]/1000000)
        vehicle_attitude_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.vehicle_attitude["timestamp"], temp_ts)
        return vehicle_attitude_indexes, vehicle_attitude_sp_indexes

    def _get_fused_gps_indexes(self, timestamps): 
        temp_ts_arr=[]
        global_position_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.vehicle_global_position["timestamp"], timestamps)
    
        for index in global_position_indexes: 
            temp_ts_arr.append(self.vehicle_global_position["timestamp"][index]/1000000)
        gps_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.vehicle_gps_position["timestamp"], temp_ts_arr)
        return global_position_indexes, gps_indexes

    # @TODO: need to implement: Roll/pitch/yaw rates tracking, no more than ~20% overshoot.
    # def _rpy_rate_tracking(self,vehicle_attitude_indexes, vehicle_attitude_sp_indexes):
    #      vehicle_rates_setpoint
    #     roll_rate_err_listdict=[]
    #     pitch_rate_err_listdict=[]
    #     yaw_rate_err_listdict=[]
        
    #     roll_rate=[0]
    #     pitch_rate=[0]
    #     yaw_rate=[0]

    #     roll_arr=[]
    #     pitch_arr=[]
    #     yaw_arr=[]
    #     for i in range(1,len(vehicle_attitude_indexes) - 1):  # -1 because we need pairs of measurements
    #         vehicle_attitude_idx = vehicle_attitude_indexes[i]
    #         q = [self.vehicle_attitude["q[0]"][vehicle_attitude_idx],
    #             self.vehicle_attitude["q[1]"][vehicle_attitude_idx], 
    #             self.vehicle_attitude["q[2]"][vehicle_attitude_idx], 
    #             self.vehicle_attitude["q[3]"][vehicle_attitude_idx]]

    #         roll, pitch, yaw = self._quat_to_rpy(q)
    #         roll_arr.append(roll)
    #         pitch_arr.append(pitch)
    #         yaw_arr.append(yaw)
            
    #         # delta_angle = self.vehicle_attitude['roll'][i] - self.vehicle_attitude['roll'][i-1] 
    #         # dt = (self.vehicle_attitude['timestamp'][i] - self.vehicle_attitude['timestamp'][i-1])/1000000
    #         # roll_rate.append(delta_angle/dt)


        # for i in range(1, len(roll_arr)-1):
        #     delta_angle = roll_arr[i] - roll_arr[i-1] 
        #     dt = (self.vehicle_attitude['timestamp'][vehicle_attitude_indexes[i]] - self.vehicle_attitude['timestamp'][vehicle_attitude_indexes[i-1]])/1000000
        #     roll_rate.append(delta_angle/dt)
            
        # for i in range(1, len(roll_rate)-1): 
        #     thr = roll_rate[i-1]+(roll_rate[i-1]*0.2)
        #     if (roll_rate[i] > thr):
        #         print(roll_rate[i-1], roll_rate[i], roll_rate[i+1])

        # return roll_rate_err_listdict, pitch_rate_err_listdict, yaw_rate_err_listdict

    def _process_data_with_no_hover_ts(self):
        posvelalt_estimate_status_dict={}
        log_fault_data={}

        # get timestamp index
        timestamps = self.vehicle_motion_ts
        global_position_indexes, gps_indexes = self._get_fused_gps_indexes(timestamps)
        
        # process data
        fusedgps_err_listdict = self._fusedgps_alt_tracking(global_position_indexes, gps_indexes)

        # log results,from processing 
        
        log_fault_data["log_fusedgps_tracking_err"] = fusedgps_err_listdict
        self.log_output.append(log_fault_data)

        # create a dict to be displayed to UI
        posvelalt_estimate_status_dict = self.process_log_review_result.display_to_ui(fusedgps_err_listdict, "disp_fusedgps_tracking_err", posvelalt_estimate_status_dict)
        
        posvelalt_estimate_status_dict["status"] = len(fusedgps_err_listdict) == 0
                                                    # and len(yaw_rate_tracking_err_listdict) and len(roll_rate_tracking_err_listdict) == 0 and len(pitch_rate_tracking_err_listdict) \
        return posvelalt_estimate_status_dict
    
    def _process_data_with_hover_ts(self):
        posvelalt_estimate_status_dict={}
        timestamps = self.hover_ts + self.vehicle_motion_ts
        log_fault_data={}

        # get timestamp index
        local_position_indexes, local_position_setpoint_indexes = self._get_local_position_setpoint_indexes(timestamps) 
        global_position_indexes, gps_indexes = self._get_fused_gps_indexes(timestamps)
        vehicle_attitude_indexes, vehicle_attitude_sp_indexes = self._get_vehicle_attitude_indexes(timestamps)
        
        # process data
        pos_estimate_err_listdict_x, pos_estimate_err_listdict_y, pos_estimate_err_listdict_z = self._check_pos_estimate_tracking_err(local_position_indexes, local_position_setpoint_indexes)
        vel_estimate_err_listdict_x, vel_estimate_err_listdict_y, vel_estimate_err_listdict_z = self._check_vel_estimate_tracking_err(local_position_indexes, local_position_setpoint_indexes)
        roll_tracking_err_listdict, pitch_tracking_err_listdict, yaw_tracking_err_listdict = self._vehicle_angle_tracking(vehicle_attitude_indexes, vehicle_attitude_sp_indexes)
        # roll_rate_tracking_err_listdict, pitch_rate_tracking_err_listdict, yaw_rate_tracking_err_listdict = self._rpy_rate_tracking(vehicle_attitude_indexes, vehicle_attitude_sp_indexes)
        fusedgps_err_listdict = self._fusedgps_alt_tracking(global_position_indexes, gps_indexes)

        # log results,from processing 
        log_fault_data["log_pos_estimate_err_x"] = pos_estimate_err_listdict_x
        log_fault_data["log_pos_estimate_err_y"] = pos_estimate_err_listdict_y
        log_fault_data["log_pos_estimate_err_z"] = pos_estimate_err_listdict_z
        log_fault_data["log_vel_estimate_err_x"] = vel_estimate_err_listdict_x
        log_fault_data["log_vel_estimate_err_y"] = vel_estimate_err_listdict_y
        log_fault_data["log_vel_estimate_err_z"] = vel_estimate_err_listdict_z
        log_fault_data["log_roll_tracking_err"] = roll_tracking_err_listdict
        log_fault_data["log_pitch_tracking_err"] = pitch_tracking_err_listdict
        log_fault_data["log_yaw_tracking_err"] = yaw_tracking_err_listdict
        log_fault_data["log_fusedgps_tracking_err"] = fusedgps_err_listdict
        # log_fault_data["roll_rate_tracking_err"] = roll_rate_tracking_err_listdict
        # log_fault_data["pitch_rate_tracking_err"] = pitch_rate_tracking_err_listdict
        # log_fault_data["yaw_rate_tracking_err"] = yaw_rate_tracking_err_listdict
        self.log_output.append(log_fault_data)
        print("log_fault_data")
        print(log_fault_data)
        print("**********************************")

        # create a dict to be displayed to UI
        posvelalt_estimate_status_dict = self.process_log_review_result.display_to_ui(pos_estimate_err_listdict_x, "disp_pos_estimate_err_x", posvelalt_estimate_status_dict)
        posvelalt_estimate_status_dict = self.process_log_review_result.display_to_ui(pos_estimate_err_listdict_y, "disp_pos_estimate_err_y", posvelalt_estimate_status_dict)
        posvelalt_estimate_status_dict = self.process_log_review_result.display_to_ui(pos_estimate_err_listdict_z, "disp_pos_estimate_err_z", posvelalt_estimate_status_dict)
        
        posvelalt_estimate_status_dict = self.process_log_review_result.display_to_ui(pos_estimate_err_listdict_x, "disp_vel_estimate_err_x", posvelalt_estimate_status_dict)
        posvelalt_estimate_status_dict = self.process_log_review_result.display_to_ui(pos_estimate_err_listdict_y, "disp_vel_estimate_err_y", posvelalt_estimate_status_dict)
        posvelalt_estimate_status_dict = self.process_log_review_result.display_to_ui(pos_estimate_err_listdict_z, "disp_vel_estimate_err_z", posvelalt_estimate_status_dict)

        posvelalt_estimate_status_dict = self.process_log_review_result.display_to_ui(roll_tracking_err_listdict, "disp_roll_tracking_err", posvelalt_estimate_status_dict)
        posvelalt_estimate_status_dict = self.process_log_review_result.display_to_ui(pitch_tracking_err_listdict, "disp_pitch_tracking_err", posvelalt_estimate_status_dict)
        posvelalt_estimate_status_dict = self.process_log_review_result.display_to_ui(yaw_tracking_err_listdict, "disp_yaw_tracking_err", posvelalt_estimate_status_dict)

        posvelalt_estimate_status_dict = self.process_log_review_result.display_to_ui(fusedgps_err_listdict, "disp_fusedgps_tracking_err", posvelalt_estimate_status_dict)

        # posvelalt_estimate_status_dict = self.process_log_review_result.display_to_ui(roll_rate_tracking_err_listdict, "disp_roll_rate_tracking_err", posvelalt_estimate_status_dict)
        # posvelalt_estimate_status_dict = self.process_log_review_result.display_to_ui(pitch_rate_tracking_err_listdict, "disp_pitch_rate_tracking_err", posvelalt_estimate_status_dict)
        # posvelalt_estimate_status_dict = self.process_log_review_result.display_to_ui(yaw_rate_tracking_err_listdict, "disp_yaw_rate_tracking_err", posvelalt_estimate_status_dict)
        
        
        posvelalt_estimate_status_dict["status"] = len(pos_estimate_err_listdict_x) == 0 and len(pos_estimate_err_listdict_y) == 0 and len(pos_estimate_err_listdict_z) == 0 \
                                                    and len(vel_estimate_err_listdict_x) == 0 and len(vel_estimate_err_listdict_y) == 0 and len(vel_estimate_err_listdict_z) == 0 \
                                                    and len(roll_tracking_err_listdict) == 0 and len(pitch_tracking_err_listdict) == 0 and len(yaw_tracking_err_listdict) == 0 \
                                                    and len(fusedgps_err_listdict) == 0
                                                    # and len(yaw_rate_tracking_err_listdict) and len(roll_rate_tracking_err_listdict) == 0 and len(pitch_rate_tracking_err_listdict) \
        return posvelalt_estimate_status_dict

    def process_data(self): 
        # try:
        # Initialize empty dictionaries
        posvelalt_estimate_status_dict = {
            "status": False,
            "value_status": {},
            "value": {"message": "No data available"}
        }

        # Check if we should skip processing
        if len(self.hover_ts) == 0 or (self.ulog_config.drone_type == "astro" and self.is_blue):
            return posvelalt_estimate_status_dict

        # Validate required data exists
        required_topics = [
            "vehicle_local_position",
            "vehicle_local_position_setpoint",
            "vehicle_global_position",
            "vehicle_gps_position",
            "vehicle_air_data",
            "vehicle_attitude",
            "vehicle_attitude_setpoint"
        ]

        # Check if all required topics exist
        for topic in required_topics:
            if topic not in self.base_module_class.ulog_dict or self.base_module_class.ulog_dict[topic] is None:
                posvelalt_estimate_status_dict["value"]["message"] = f"Missing required topic: {topic}"
                return posvelalt_estimate_status_dict

        # Only process if we have enough flight data
        if len(self.vehicle_not_landed_indexes) > 10:
            # Assign all the required data
            self.vehicle_local_position = self.base_module_class.ulog_dict["vehicle_local_position"]
            self.vehicle_local_position_setpoint = self.base_module_class.ulog_dict["vehicle_local_position_setpoint"]
            self.vehicle_global_position = self.base_module_class.ulog_dict["vehicle_global_position"]
            self.vehicle_gps_position = self.base_module_class.ulog_dict["vehicle_gps_position"]
            self.vehicle_air_data = self.base_module_class.ulog_dict["vehicle_air_data"]
            self.vehicle_attitude = self.base_module_class.ulog_dict["vehicle_attitude"]
            self.vehicle_attitude_setpoint = self.base_module_class.ulog_dict["vehicle_attitude_setpoint"]

            # Process data based on hover timestamps
            if self.hover_ts is not None:
                posvelalt_estimate_status_dict = self._process_data_with_hover_ts()
            elif self.vehicle_motion_ts is not None or (self.ulog_config.drone_type == "astro" and self.is_blue):
                posvelalt_estimate_status_dict = self._process_data_with_no_hover_ts()
            print('posvelalt_estimate_status_dict')
            print(posvelalt_estimate_status_dict["status"])
            return posvelalt_estimate_status_dict

        # except Exception as e:
        #     return {
        #         "status": False,
        #         "value_status": {},
        #         "value": {
        #             "message": f"Error processing position/velocity/altitude data: {str(posvelalt_estimate_status_dict)}"
        #         }
        #     }
            