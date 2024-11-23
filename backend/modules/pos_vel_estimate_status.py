class PosVelEstimateStatus():
    def __init__(self, base_module_class): 
        self.ulog_config = base_module_class.ulog_config
        self.vehicle_motion_state_ts = base_module_class.vehicle_motion_state_ts
        self.process_log_review_result = base_module_class.process_log_review_result
        self.hover_ts = base_module_class.hover_ts
        self.log_output=base_module_class.log_output
        self.vehicle_motion_ts = base_module_class.vehicle_motion_ts
        self.vehicle_local_position = base_module_class.ulog_dict["vehicle_local_position"]
        self.vehicle_local_position_setpoint = base_module_class.ulog_dict["vehicle_local_position_setpoint"]
    
    def _check_pos_estimate_tracking_err(self,  vehicle_local_position_index):
        pos_estimate_err_listdict_x=[]
        pos_estimate_err_listdict_y=[]
        pos_estimate_err_listdict_z=[]

        for index in vehicle_local_position_index:
            err_x = self.vehicle_local_position["x"][index] - self.vehicle_local_position_setpoint["x"][index]
            err_y = self.vehicle_local_position["y"][index] - self.vehicle_local_position_setpoint["y"][index]
            err_z = self.vehicle_local_position["z"][index] - self.vehicle_local_position_setpoint["z"][index] 
            print(self.vehicle_local_position_setpoint["x"])
            print(self.vehicle_local_position["x"][index], self.vehicle_local_position_setpoint["x"][index] , self.ulog_config.get_threshold("pos_estimate_err_x"))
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

    def process_data(self): 
        posvel_estimate_status_dict={}
        
        local_position_setpoint_indexes = self.vehicle_motion_state_ts.find_closest_timestamps_indexes(self.vehicle_local_position_setpoint["timestamp"], self.vehicle_motion_ts, "pos_estimate_sp status")

        setpoint_ts=[]
        for index in local_position_setpoint_indexes: 
            setpoint_ts.append(self.vehicle_local_position_setpoint["timestamp"])


        local_postion_setpoint_indexes = self.vehicle_motion_state_ts.find_closest_timestamps_indexes(self.vehicle_local_position["timestamp"], self.vehicle_motion_ts, "pos_estimate status")

        pos_estimate_err_listdict_x, pos_estimate_err_listdict_y, pos_estimate_err_listdict_z = self._check_pos_estimate_tracking_err(local_postion_setpoint_indexes)
        vel_estimate_err_listdict_x, vel_estimate_err_listdict_y, vel_estimate_err_listdict_z = self._check_vel_estimate_tracking_err(local_postion_setpoint_indexes)
        
        log_fault_data={}
        log_fault_data["pos_estimate_err_x"] = pos_estimate_err_listdict_x
        log_fault_data["pos_estimate_err_y"] = pos_estimate_err_listdict_y
        log_fault_data["pos_estimate_err_z"] = pos_estimate_err_listdict_z
        log_fault_data["vel_estimate_err_x"] = vel_estimate_err_listdict_x
        log_fault_data["vel_estimate_err_y"] = vel_estimate_err_listdict_y
        log_fault_data["vel_estimate_err_z"] = vel_estimate_err_listdict_z
        self.log_output.append(log_fault_data)

        posvel_estimate_status_dict = self.process_log_review_result.display_to_ui(pos_estimate_err_listdict_x, "disp_pos_estimate_err_x", posvel_estimate_status_dict)
        posvel_estimate_status_dict = self.process_log_review_result.display_to_ui(pos_estimate_err_listdict_y, "disp_pos_estimate_err_y", posvel_estimate_status_dict)
        posvel_estimate_status_dict = self.process_log_review_result.display_to_ui(pos_estimate_err_listdict_z, "disp_pos_estimate_err_z",posvel_estimate_status_dict)
        
        posvel_estimate_status_dict = self.process_log_review_result.display_to_ui(pos_estimate_err_listdict_x, "disp_vel_estimate_err_x", posvel_estimate_status_dict)
        posvel_estimate_status_dict = self.process_log_review_result.display_to_ui(pos_estimate_err_listdict_y, "disp_vel_estimate_err_y", posvel_estimate_status_dict)
        posvel_estimate_status_dict = self.process_log_review_result.display_to_ui(pos_estimate_err_listdict_z, "disp_vel_estimate_err_z",posvel_estimate_status_dict)
        
        posvel_estimate_status_dict["status"] = len(pos_estimate_err_listdict_x) == 0 and len(pos_estimate_err_listdict_y) == 0 and len(pos_estimate_err_listdict_z) == 0 \
                                                and len(vel_estimate_err_listdict_x) == 0 and len(vel_estimate_err_listdict_y) == 0 and len(vel_estimate_err_listdict_z) == 0

        return posvel_estimate_status_dict
        