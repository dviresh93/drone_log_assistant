import math 
class EKFInnovationsStatus: 
    def __init__(self, base_module_class): 
        self.ulog_config = base_module_class.ulog_config
        self.vehicle_motion_state_ts = base_module_class.vehicle_motion_state_ts
        self.process_log_review_result = base_module_class.process_log_review_result
        self.log_output=base_module_class.log_output
        self.hover_ts = base_module_class.hover_ts
        self.vehicle_motion_ts = base_module_class.vehicle_motion_ts

        if self.ulog_config.drone_type=="altax": 
            self.ekf2_innovations = base_module_class.ulog_dict["ekf2_innovations"]
        if self.ulog_config.drone_type=="astro": 
            pass 
            
        # self.vehicle_local_position = base_module_class.ulog_dict["vehicle_local_position"]
        # self.vehicle_local_position_setpoint = base_module_class.ulog_dict["vehicle_local_position_setpoint"]

        # self.vehicle_global_position = base_module_class.ulog_dict["vehicle_global_position"] 
        # self.vehicle_gps_position = base_module_class.ulog_dict["vehicle_gps_position"]
        # self.vehicle_air_data = base_module_class.ulog_dict["vehicle_air_data"]

        # self.vehicle_attitude = base_module_class.ulog_dict["vehicle_attitude"]
        # self.vehicle_attitude_setpoint = base_module_class.ulog_dict["vehicle_attitude_setpoint"]
    
    def _check_mag_innovations(self, innovation_indexes): 
        mag_innov_err_x_listdict, mag_innov_err_y_listdict, mag_innov_err_z_listdict = [], [], []
        for idx in innovation_indexes:
            if self.ekf2_innovations["mag_innov[0]"][idx] > math.sqrt(self.ekf2_innovations["mag_innov_var[0]"][idx]) or \
                self.ekf2_innovations["mag_innov[0]"][idx] < -1*math.sqrt(self.ekf2_innovations["mag_innov_var[0]"][idx]): 
                tmp_dict={}
                tmp_dict[self.ekf2_innovations["timestamp"][idx]]=self.ekf2_innovations["mag_innov[0]"][idx]
                mag_innov_err_x_listdict.append(tmp_dict)
            if self.ekf2_innovations["mag_innov[1]"][idx] > math.sqrt(self.ekf2_innovations["mag_innov_var[1]"][idx]) or \
                self.ekf2_innovations["mag_innov[1]"][idx] < -1*math.sqrt(self.ekf2_innovations["mag_innov_var[1]"][idx]): 
                tmp_dict={}
                tmp_dict[self.ekf2_innovations["timestamp"][idx]]=self.ekf2_innovations["mag_innov[1]"][idx]
                mag_innov_err_y_listdict.append(tmp_dict)
            if self.ekf2_innovations["mag_innov[2]"][idx] > math.sqrt(self.ekf2_innovations["mag_innov_var[2]"][idx]) or \
                self.ekf2_innovations["mag_innov[2]"][idx] < -1*math.sqrt(self.ekf2_innovations["mag_innov_var[2]"][idx]): 
                tmp_dict={}
                tmp_dict[self.ekf2_innovations["timestamp"][idx]]=self.ekf2_innovations["mag_innov[2]"][idx]
                mag_innov_err_z_listdict.append(tmp_dict)
        return mag_innov_err_x_listdict, mag_innov_err_y_listdict, mag_innov_err_z_listdict

    def _check_heading_innovations(self, innovation_indexes): 
        heading_innov_err_listdict = []
        for idx in innovation_indexes: 
            if self.ekf2_innovations["heading_innov"][idx] > math.sqrt(self.ekf2_innovations["heading_innov_var"][idx]) or \
                self.ekf2_innovations["heading_innov"][idx] < -1*math.sqrt(self.ekf2_innovations["heading_innov_var"][idx]): 
                tmp_dict={}
                tmp_dict[self.ekf2_innovations["timestamp"][idx]]=self.ekf2_innovations["heading_innov"][idx]
                heading_innov_err_listdict.append(tmp_dict)
        return heading_innov_err_listdict

    def _check_position_innovations(self, innovation_indexes): 
        pos_innov_err_x_listdict, pos_innov_err_y_listdict, pos_innov_err_z_listdict = [], [], []
        for idx in innovation_indexes: 
            if self.ekf2_innovations["vel_pos_innov[3]"][idx] > math.sqrt(self.ekf2_innovations["vel_pos_innov_var[3]"][idx]) or \
                self.ekf2_innovations["vel_pos_innov[3]"][idx] < -1*math.sqrt(self.ekf2_innovations["vel_pos_innov_var[3]"][idx]): 
                tmp_dict={}
                tmp_dict[self.ekf2_innovations["timestamp"][idx]]=self.ekf2_innovations["vel_pos_innov[3]"][idx]
                pos_innov_err_x_listdict.append(tmp_dict)
            if self.ekf2_innovations["vel_pos_innov[4]"][idx] > math.sqrt(self.ekf2_innovations["vel_pos_innov_var[4]"][idx]) or \
                self.ekf2_innovations["vel_pos_innov[4]"][idx] < -1*math.sqrt(self.ekf2_innovations["vel_pos_innov_var[4]"][idx]): 
                tmp_dict={}
                tmp_dict[self.ekf2_innovations["timestamp"][idx]]=self.ekf2_innovations["vel_pos_innov[4]"][idx]
                pos_innov_err_y_listdict.append(tmp_dict)
            if self.ekf2_innovations["vel_pos_innov[5]"][idx] > math.sqrt(self.ekf2_innovations["vel_pos_innov_var[5]"][idx]) or \
                self.ekf2_innovations["vel_pos_innov[5]"][idx] < -1*math.sqrt(self.ekf2_innovations["vel_pos_innov_var[5]"][idx]): 
                tmp_dict={}
                tmp_dict[self.ekf2_innovations["timestamp"][idx]]=self.ekf2_innovations["vel_pos_innov[5]"][idx]
                pos_innov_err_z_listdict.append(tmp_dict)
        return pos_innov_err_x_listdict, pos_innov_err_y_listdict, pos_innov_err_z_listdict
    
    def _check_velocity_innovations(self, innovation_indexes): 
        vel_innov_err_x_listdict, vel_innov_err_y_listdict, vel_innov_err_z_listdict = [], [], []
        for idx in innovation_indexes: 
            if self.ekf2_innovations["vel_pos_innov[0]"][idx] > math.sqrt(self.ekf2_innovations["vel_pos_innov_var[0]"][idx]) or \
                self.ekf2_innovations["vel_pos_innov[0]"][idx] < -1*math.sqrt(self.ekf2_innovations["vel_pos_innov_var[0]"][idx]): 
                tmp_dict={}
                tmp_dict[self.ekf2_innovations["timestamp"][idx]]=self.ekf2_innovations["vel_pos_innov[0]"][idx]
                vel_innov_err_x_listdict.append(tmp_dict)
            if self.ekf2_innovations["vel_pos_innov[1]"][idx] > math.sqrt(self.ekf2_innovations["vel_pos_innov_var[1]"][idx]) or \
                self.ekf2_innovations["vel_pos_innov[1]"][idx] < -1*math.sqrt(self.ekf2_innovations["vel_pos_innov_var[1]"][idx]): 
                tmp_dict={}
                tmp_dict[self.ekf2_innovations["timestamp"][idx]]=self.ekf2_innovations["vel_pos_innov[1]"][idx]
                vel_innov_err_y_listdict.append(tmp_dict)
            if self.ekf2_innovations["vel_pos_innov[2]"][idx] > math.sqrt(self.ekf2_innovations["vel_pos_innov_var[2]"][idx]) or \
                self.ekf2_innovations["vel_pos_innov[2]"][idx] < -1*math.sqrt(self.ekf2_innovations["vel_pos_innov_var[2]"][idx]): 
                tmp_dict={}
                tmp_dict[self.ekf2_innovations["timestamp"][idx]]=self.ekf2_innovations["vel_pos_innov[2]"][idx]
                vel_innov_err_z_listdict.append(tmp_dict)
        return vel_innov_err_x_listdict, vel_innov_err_y_listdict, vel_innov_err_z_listdict

    def _process_innov_data_altax(self): 
        ekf_innovations_status_dict={}
        vehicle_inair_ts = self.hover_ts
        
        ekf2_innovations_indexes = self.vehicle_motion_state_ts.find_closest_timestamps_indexes(self.ekf2_innovations["timestamp"], vehicle_inair_ts)
        tmp_ts_arr=[]
        
        mag_innov_x_err_listdict, mag_innov_y_err_listdict, mag_innov_z_err_listdict = self._check_mag_innovations(ekf2_innovations_indexes)
        heading_innov_err_listdict = self._check_heading_innovations(ekf2_innovations_indexes)
        pos_innov_x_err_listdict, pos_innov_y_err_listdict, pos_innov_z_err_listdict = self._check_position_innovations(ekf2_innovations_indexes)
        vel_innov_x_err_listdict, vel_innov_y_err_listdict, vel_innov_z_err_listdict = self._check_velocity_innovations(ekf2_innovations_indexes)

        log_fault_data={}
        log_fault_data["mag_innov_x_err"] = mag_innov_x_err_listdict
        log_fault_data["mag_innov_y_err"] = mag_innov_y_err_listdict
        log_fault_data["mag_innov_z_err"] = mag_innov_z_err_listdict
        log_fault_data["pos_innov_x_err"] = pos_innov_x_err_listdict
        log_fault_data["pos_innov_y_err"] = pos_innov_y_err_listdict
        log_fault_data["pos_innov_z_err"] = pos_innov_z_err_listdict
        log_fault_data["vel_innov_x_err"] = vel_innov_x_err_listdict
        log_fault_data["vel_innov_y_err"] = vel_innov_y_err_listdict
        log_fault_data["vel_innov_z_err"] = vel_innov_z_err_listdict
        log_fault_data["heading_innov_err"] = heading_innov_err_listdict
        self.log_output.append(log_fault_data)

        ekf_innovations_status_dict = self.process_log_review_result.display_to_ui(mag_innov_x_err_listdict, "disp_mag_innov_x_err", ekf_innovations_status_dict)
        ekf_innovations_status_dict = self.process_log_review_result.display_to_ui(mag_innov_y_err_listdict, "disp_mag_innov_y_err", ekf_innovations_status_dict)
        ekf_innovations_status_dict = self.process_log_review_result.display_to_ui(mag_innov_z_err_listdict, "disp_mag_innov_z_err", ekf_innovations_status_dict)
        
        ekf_innovations_status_dict = self.process_log_review_result.display_to_ui(pos_innov_x_err_listdict, "disp_pos_innov_x_err", ekf_innovations_status_dict)
        ekf_innovations_status_dict = self.process_log_review_result.display_to_ui(pos_innov_y_err_listdict, "disp_pos_innov_y_err", ekf_innovations_status_dict)
        ekf_innovations_status_dict = self.process_log_review_result.display_to_ui(pos_innov_z_err_listdict, "disp_pos_innov_z_err", ekf_innovations_status_dict)

        ekf_innovations_status_dict = self.process_log_review_result.display_to_ui(vel_innov_x_err_listdict, "disp_vel_innov_x_err", ekf_innovations_status_dict)
        ekf_innovations_status_dict = self.process_log_review_result.display_to_ui(vel_innov_y_err_listdict, "disp_vel_innov_y_err", ekf_innovations_status_dict)
        ekf_innovations_status_dict = self.process_log_review_result.display_to_ui(vel_innov_z_err_listdict, "disp_vel_innov_z_err", ekf_innovations_status_dict)

        ekf_innovations_status_dict = self.process_log_review_result.display_to_ui(heading_innov_err_listdict, "disp_heading_innov_err", ekf_innovations_status_dict)
        
        
        ekf_innovations_status_dict["status"] = len(mag_innov_x_err_listdict) == 0 and len(mag_innov_y_err_listdict) == 0 and len(mag_innov_z_err_listdict) == 0 \
                                                    and len(pos_innov_x_err_listdict) == 0 and len(pos_innov_y_err_listdict) == 0 and len(pos_innov_z_err_listdict) == 0 \
                                                    and len(vel_innov_x_err_listdict) == 0 and len(vel_innov_y_err_listdict) == 0 and len(vel_innov_z_err_listdict) == 0 \
                                                    and len(heading_innov_err_listdict) == 0
        return ekf_innovations_status_dict

    def process_data(self): 
        ekf_innovations_status_dict={}
        if self.ulog_config.drone_type=="altax":
            ekf_innovations_status_dict = self._process_innov_data_altax()
        elif self.ulog_config.drone_type=="astro":
            print("not yet implemented")
        return ekf_innovations_status_dict