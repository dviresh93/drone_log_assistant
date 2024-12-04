class PosVelAltEstimateStatus():
    def __init__(self, base_module_class): 
        self.ulog_config = base_module_class.ulog_config
        self.vehicle_motion_state_ts = base_module_class.vehicle_motion_state_ts
        self.process_log_review_result = base_module_class.process_log_review_result
        self.log_output=base_module_class.log_output
        self.vehicle_motion_ts = base_module_class.vehicle_motion_ts
        self.hover_ts = base_module_class.hover_ts

        self.vehicle_local_position = base_module_class.ulog_dict["vehicle_local_position"]
        self.vehicle_local_position_setpoint = base_module_class.ulog_dict["vehicle_local_position_setpoint"]

        self.vehicle_global_position = base_module_class.ulog_dict["vehicle_global_position"] 
        self.vehicle_gps_position = base_module_class.ulog_dict["vehicle_gps_position"]
        self.vehicle_air_data = base_module_class.ulog_dict["vehicle_air_data"]

    def _check_pos_estimate_tracking_err(self,  vehicle_local_position_index):
        pos_estimate_err_listdict_x=[]
        pos_estimate_err_listdict_y=[]
        pos_estimate_err_listdict_z=[]

        for index in vehicle_local_position_index:
            err_x = self.vehicle_local_position["x"][index] - self.vehicle_local_position_setpoint["x"][index]
            err_y = self.vehicle_local_position["y"][index] - self.vehicle_local_position_setpoint["y"][index]
            err_z = self.vehicle_local_position["z"][index] - self.vehicle_local_position_setpoint["z"][index] 

            if abs(err_x) > self.ulog_config.get_threshold("pos_estimate_err_x"):
                err_dict={}
                err_dict[self.vehicle_local_position["timestamp"][index]] = err_x
                pos_estimate_err_listdict_x.append(err_dict)
            elif abs(err_y) > self.ulog_config.get_threshold("pos_estimate_err_y"):
                err_dict={}
                err_dict[self.vehicle_local_position["timestamp"][index]] = err_y
                pos_estimate_err_listdict_y.append(err_dict)
            elif abs(err_z) > self.ulog_config.get_threshold("pos_estimate_err_z"):
                err_dict={}
                err_dict[self.vehicle_local_position["timestamp"][index]] = err_z
                pos_estimate_err_listdict_z.append(err_dict)

        return pos_estimate_err_listdict_x, pos_estimate_err_listdict_y, pos_estimate_err_listdict_z

    def _check_vel_estimate_tracking_err(self,  vehicle_local_position_index):
        vel_estimate_err_listdict_x=[]
        vel_estimate_err_listdict_y=[]
        vel_estimate_err_listdict_z=[]

        for index in vehicle_local_position_index:
            err_x = self.vehicle_local_position["x"][index] - self.vehicle_local_position_setpoint["x"][index]
            err_y = self.vehicle_local_position["y"][index] - self.vehicle_local_position_setpoint["y"][index]
            err_z = self.vehicle_local_position["z"][index] - self.vehicle_local_position_setpoint["z"][index] 
            
            if abs(err_x) > self.ulog_config.get_threshold("vel_estimate_err_x"):
                err_dict={}
                err_dict[self.vehicle_local_position["timestamp"][index]] = err_x
                vel_estimate_err_listdict_x.append(err_dict)
            elif abs(err_y) > self.ulog_config.get_threshold("vel_estimate_err_y"):
                err_dict={}
                err_dict[self.vehicle_local_position["timestamp"][index]] = err_y
                vel_estimate_err_listdict_y.append(err_dict)
            elif abs(err_z) > self.ulog_config.get_threshold("vel_estimate_err_z"):
                err_dict={}
                err_dict[self.vehicle_local_position["timestamp"][index]] = err_z
                vel_estimate_err_listdict_z.append(err_dict)

        return vel_estimate_err_listdict_x, vel_estimate_err_listdict_y, vel_estimate_err_listdict_z
        
    def _fusedgps_alt_tracking(self, fused_alt_indexes, gps_indexes): 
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
                temp_dict[int(self.vehicle_global_position["timestamp"][fused_alt])]=alt_tracking_err
                alt_tracking_err_listdict.append(temp_dict)

        return alt_tracking_err_listdict

    def _get_local_position_setpoint_indexes(self): 
            local_position_setpoint_indexes = self.vehicle_motion_state_ts.find_closest_timestamps_indexes(self.vehicle_local_position_setpoint["timestamp"], self.hover_ts)
            return local_position_setpoint_indexes
    
    def _get_fused_gps_indexes(self): 
        temp_ts_arr=[]
        vehicle_inair_ts = self.hover_ts + self.vehicle_motion_ts
        global_position_indexes = self.vehicle_motion_state_ts.find_closest_timestamps_indexes(self.vehicle_global_position["timestamp"], vehicle_inair_ts)
    
        for index in global_position_indexes: 
            temp_ts_arr.append(self.vehicle_global_position["timestamp"][index]/1000000)
        gps_indexes = self.vehicle_motion_state_ts.find_closest_timestamps_indexes(self.vehicle_gps_position["timestamp"], temp_ts_arr)
        print("indexes==>", len(gps_indexes), len(global_position_indexes))
        return global_position_indexes, gps_indexes

    def process_data(self): 
        posvelalt_estimate_status_dict={}
        local_position_setpoint_indexes = self._get_local_position_setpoint_indexes() 
        global_position_indexes, gps_indexes = self._get_fused_gps_indexes()

        pos_estimate_err_listdict_x, pos_estimate_err_listdict_y, pos_estimate_err_listdict_z = self._check_pos_estimate_tracking_err(local_position_setpoint_indexes)
        vel_estimate_err_listdict_x, vel_estimate_err_listdict_y, vel_estimate_err_listdict_z = self._check_vel_estimate_tracking_err(local_position_setpoint_indexes)
        fusedgps_err_listdict = self._fusedgps_alt_tracking(global_position_indexes, gps_indexes)
        log_fault_data={}
        log_fault_data["pos_estimate_err_x"] = pos_estimate_err_listdict_x
        log_fault_data["pos_estimate_err_y"] = pos_estimate_err_listdict_y
        log_fault_data["pos_estimate_err_z"] = pos_estimate_err_listdict_z
        log_fault_data["vel_estimate_err_x"] = vel_estimate_err_listdict_x
        log_fault_data["vel_estimate_err_y"] = vel_estimate_err_listdict_y
        log_fault_data["vel_estimate_err_z"] = vel_estimate_err_listdict_z
        log_fault_data["alt_tracking_err"] = fusedgps_err_listdict
        self.log_output.append(log_fault_data)

        posvelalt_estimate_status_dict = self.process_log_review_result.display_to_ui(pos_estimate_err_listdict_x, "disp_pos_estimate_err_x", posvelalt_estimate_status_dict)
        posvelalt_estimate_status_dict = self.process_log_review_result.display_to_ui(pos_estimate_err_listdict_y, "disp_pos_estimate_err_y", posvelalt_estimate_status_dict)
        posvelalt_estimate_status_dict = self.process_log_review_result.display_to_ui(pos_estimate_err_listdict_z, "disp_pos_estimate_err_z", posvelalt_estimate_status_dict)
        
        posvelalt_estimate_status_dict = self.process_log_review_result.display_to_ui(pos_estimate_err_listdict_x, "disp_vel_estimate_err_x", posvelalt_estimate_status_dict)
        posvelalt_estimate_status_dict = self.process_log_review_result.display_to_ui(pos_estimate_err_listdict_y, "disp_vel_estimate_err_y", posvelalt_estimate_status_dict)
        posvelalt_estimate_status_dict = self.process_log_review_result.display_to_ui(pos_estimate_err_listdict_z, "disp_vel_estimate_err_z", posvelalt_estimate_status_dict)

        posvelalt_estimate_status_dict = self.process_log_review_result.display_to_ui(fusedgps_err_listdict, "disp_fusedgps_tracking_err", posvelalt_estimate_status_dict)
        
        posvelalt_estimate_status_dict["status"] = len(pos_estimate_err_listdict_x) == 0 and len(pos_estimate_err_listdict_y) == 0 and len(pos_estimate_err_listdict_z) == 0 \
                                                    and len(vel_estimate_err_listdict_x) == 0 and len(vel_estimate_err_listdict_y) == 0 and len(vel_estimate_err_listdict_z) == 0 \
                                                    and len(fusedgps_err_listdict) == 0

        return posvelalt_estimate_status_dict
        