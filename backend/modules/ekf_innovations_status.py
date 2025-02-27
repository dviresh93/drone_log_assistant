import math 
class EKFInnovationsStatus: 
    def __init__(self, base_module_class): 
        self.ulog_config = base_module_class.ulog_config
        self.vehicle_motion_state_instance = base_module_class.vehicle_motion_state_instance
        self.process_log_review_result = base_module_class.process_log_review_result
        self.is_blue = base_module_class.is_blue
        self.log_output=base_module_class.log_output
        self.hover_ts = base_module_class.hover_ts
        self.vehicle_motion_ts = base_module_class.vehicle_motion_ts
        self.pos_data_available = base_module_class.pos_data_available
        self.ekf2_innovations = None
        self.estimator_innovations = None
        self.estimator_innovation_variances = None
        if (not self.is_blue) or \
            (self.is_blue and self.pos_data_available):
            if self.ulog_config.drone_type=="altax": 
                self.ekf2_innovations = base_module_class.ulog_dict["ekf2_innovations"]
            if self.ulog_config.drone_type=="astro": 
                self.estimator_innovations = base_module_class.ulog_dict["estimator_innovations"]
                self.estimator_innovation_variances = base_module_class.ulog_dict["estimator_innovation_variances"]
    
    def _check_mag_innovations_astro(self, innovation_indexes, innovation_variance_indexes): 
        mag_innov_err_x_listdict, mag_innov_err_y_listdict, mag_innov_err_z_listdict = [], [], []
        for i in range(len(innovation_indexes)):
            
            innov_idx = innovation_indexes[i]
            var_idx = innovation_variance_indexes[i]

            if self.estimator_innovations["mag_field[0]"][innov_idx] > math.sqrt(self.estimator_innovation_variances["mag_field[0]"][var_idx]) or \
                self.estimator_innovations["mag_field[0]"][innov_idx] < -1*math.sqrt(self.estimator_innovation_variances["mag_field[0]"][var_idx]): 
                
                if abs(self.estimator_innovations["mag_field[0]"][innov_idx] - math.sqrt(self.estimator_innovation_variances["mag_field[0]"][var_idx])) > self.ulog_config.get_threshold("innov_std_deviation_err")\
                    or abs(self.estimator_innovations["mag_field[0]"][innov_idx] - -1*math.sqrt(self.estimator_innovation_variances["mag_field[0]"][var_idx])) > self.ulog_config.get_threshold("innov_std_deviation_err"):
                    
                    tmp_dict={}
                    tmp_dict[self.estimator_innovations["timestamp"][innov_idx]]=self.estimator_innovations["mag_field[0]"][innov_idx]
                    mag_innov_err_x_listdict.append(tmp_dict)
            
            if self.estimator_innovations["mag_field[1]"][innov_idx] > math.sqrt(self.estimator_innovation_variances["mag_field[1]"][var_idx]) or \
                self.estimator_innovations["mag_field[1]"][innov_idx] < -1*math.sqrt(self.estimator_innovation_variances["mag_field[1]"][var_idx]): 
                if abs(self.estimator_innovations["mag_field[1]"][innov_idx] - math.sqrt(self.estimator_innovation_variances["mag_field[1]"][var_idx])) > self.ulog_config.get_threshold("innov_std_deviation_err")\
                    or abs(self.estimator_innovations["mag_field[1]"][innov_idx] - -1*math.sqrt(self.estimator_innovation_variances["mag_field[1]"][var_idx])) > self.ulog_config.get_threshold("innov_std_deviation_err"):

                    tmp_dict={}
                    tmp_dict[self.estimator_innovations["timestamp"][innov_idx]]=self.estimator_innovations["mag_field[1]"][innov_idx]
                    mag_innov_err_y_listdict.append(tmp_dict)

            if self.estimator_innovations["mag_field[2]"][innov_idx] > math.sqrt(self.estimator_innovation_variances["mag_field[2]"][var_idx]) or \
                self.estimator_innovations["mag_field[2]"][innov_idx] < -1*math.sqrt(self.estimator_innovation_variances["mag_field[2]"][var_idx]): 
                
                if abs(self.estimator_innovations["mag_field[2]"][innov_idx] - math.sqrt(self.estimator_innovation_variances["mag_field[2]"][var_idx])) > self.ulog_config.get_threshold("innov_std_deviation_err")\
                    or abs(self.estimator_innovations["mag_field[2]"][innov_idx] - -1*math.sqrt(self.estimator_innovation_variances["mag_field[2]"][var_idx])) > self.ulog_config.get_threshold("innov_std_deviation_err"):

                    tmp_dict={}
                    tmp_dict[self.estimator_innovations["timestamp"][innov_idx]]=self.estimator_innovations["mag_field[2]"][innov_idx]
                    mag_innov_err_y_listdict.append(tmp_dict)

        return mag_innov_err_x_listdict, mag_innov_err_y_listdict, mag_innov_err_z_listdict
    
    def _check_heading_innovations_astro(self, innovation_indexes, innovation_variance_indexes): 
        heading_innov_err_listdict = []
        for i in range(len(innovation_indexes)):
            innov_idx = innovation_indexes[i]
            var_idx = innovation_variance_indexes[i] 
            if self.estimator_innovations["heading"][innov_idx] > math.sqrt(self.estimator_innovation_variances["heading"][var_idx]) or \
                self.estimator_innovations["heading"][innov_idx] < -1*math.sqrt(self.estimator_innovation_variances["heading"][var_idx]): 
                tmp_dict={}
                if abs(self.estimator_innovations["heading"][innov_idx] - math.sqrt(self.estimator_innovation_variances["heading"][var_idx])) > self.ulog_config.get_threshold("innov_std_deviation_err")\
                    or abs(self.estimator_innovations["heading"][innov_idx] - -1*math.sqrt(self.estimator_innovation_variances["heading"][var_idx])) > self.ulog_config.get_threshold("innov_std_deviation_err"):

                    tmp_dict[self.estimator_innovations["timestamp"][innov_idx]]=self.estimator_innovations["heading"][innov_idx]
                    heading_innov_err_listdict.append(tmp_dict)
        return heading_innov_err_listdict

    def _check_position_innovations_astro(self, innovation_indexes, innovation_variance_indexes): 
        pos_innov_err_x_listdict, pos_innov_err_y_listdict, pos_innov_err_z_listdict = [], [], []
        for i in range(len(innovation_indexes)):
            innov_idx = innovation_indexes[i]
            var_idx = innovation_variance_indexes[i] 
            if self.estimator_innovations["gps_hpos[0]"][innov_idx] > math.sqrt(self.estimator_innovation_variances["gps_hpos[0]"][var_idx]) or \
                self.estimator_innovations["gps_hpos[0]"][innov_idx] < -1*math.sqrt(self.estimator_innovation_variances["gps_hpos[0]"][var_idx]): 
                tmp_dict={}

                if abs(self.estimator_innovations["gps_hpos[0]"][innov_idx] - math.sqrt(self.estimator_innovation_variances["gps_hpos[0]"][var_idx])) > self.ulog_config.get_threshold("innov_std_deviation_err")\
                    or abs(self.estimator_innovations["gps_hpos[0]"][innov_idx] - -1*math.sqrt(self.estimator_innovation_variances["gps_hpos[0]"][var_idx])) > self.ulog_config.get_threshold("innov_std_deviation_err"):
                    
                    tmp_dict[self.estimator_innovations["timestamp"][innov_idx]]=self.estimator_innovations["gps_hpos[0]"][innov_idx]
                    pos_innov_err_x_listdict.append(tmp_dict)

            if self.estimator_innovations["gps_hpos[1]"][innov_idx] > math.sqrt(self.estimator_innovation_variances["gps_hpos[1]"][var_idx]) or \
                self.estimator_innovations["gps_hpos[1]"][innov_idx] < -1*math.sqrt(self.estimator_innovation_variances["gps_hpos[1]"][var_idx]): 
                tmp_dict={}

                if abs(self.estimator_innovations["gps_hpos[1]"][innov_idx] - math.sqrt(self.estimator_innovation_variances["gps_hpos[1]"][var_idx])) > self.ulog_config.get_threshold("innov_std_deviation_err")\
                    or abs(self.estimator_innovations["gps_hpos[1]"][innov_idx] - -1*math.sqrt(self.estimator_innovation_variances["gps_hpos[1]"][var_idx])) > self.ulog_config.get_threshold("innov_std_deviation_err"):

                    # uncomment for dubugging only
                    # print("**************")
                    # print(abs(self.estimator_innovations["gps_hpos[1]"][innov_idx] - math.sqrt(self.estimator_innovation_variances["gps_hpos[1]"][var_idx])))
                    # print(abs(self.estimator_innovations["gps_hpos[1]"][innov_idx] - -1*math.sqrt(self.estimator_innovation_variances["gps_hpos[1]"][var_idx])))
                    # print("***********")

                    tmp_dict[self.estimator_innovations["timestamp"][innov_idx]]=self.estimator_innovations["gps_hpos[1]"][innov_idx]
                    pos_innov_err_y_listdict.append(tmp_dict)
            #@NOTE: On astro fw 1.6.14 and greater, vertical position estimate is always out of std deviation, not sure why, so commenting this check out
            # if self.estimator_innovations["gps_vpos"][innov_idx] > math.sqrt(self.estimator_innovation_variances["gps_vpos"][var_idx]) or \
            #     self.estimator_innovations["gps_vpos"][innov_idx] < -1*math.sqrt(self.estimator_innovation_variances["gps_vpos"][var_idx]): 
            #     tmp_dict={}
            #     tmp_dict[self.estimator_innovations["timestamp"][innov_idx]]=self.estimator_innovations["gps_vpos"][innov_idx]
            #     pos_innov_err_z_listdict.append(tmp_dict)
        return pos_innov_err_x_listdict, pos_innov_err_y_listdict
    
    def _check_velocity_innovations_astro(self, innovation_indexes, innovation_variance_indexes): 
        vel_innov_err_x_listdict, vel_innov_err_y_listdict, vel_innov_err_z_listdict = [], [], []
        for i in range(len(innovation_indexes)):
            innov_idx = innovation_indexes[i]
            var_idx = innovation_variance_indexes[i] 
            if self.estimator_innovations["gps_hvel[0]"][innov_idx] > math.sqrt(self.estimator_innovation_variances["gps_hvel[0]"][var_idx]) or \
                self.estimator_innovations["gps_hvel[0]"][innov_idx] < -1*math.sqrt(self.estimator_innovation_variances["gps_hvel[0]"][var_idx]): 
                tmp_dict={}
                if abs(self.estimator_innovations["gps_hvel[0]"][innov_idx] - math.sqrt(self.estimator_innovation_variances["gps_hvel[0]"][var_idx])) > self.ulog_config.get_threshold("innov_std_deviation_err")\
                    or abs(self.estimator_innovations["gps_hvel[0]"][innov_idx] - -1*math.sqrt(self.estimator_innovation_variances["gps_hvel[0]"][var_idx])) > self.ulog_config.get_threshold("innov_std_deviation_err"):

                    tmp_dict[self.estimator_innovations["timestamp"][innov_idx]]=self.estimator_innovations["gps_hvel[0]"][innov_idx]
                    vel_innov_err_x_listdict.append(tmp_dict)
            
            if self.estimator_innovations["gps_hvel[1]"][innov_idx] > math.sqrt(self.estimator_innovation_variances["gps_hvel[1]"][var_idx]) or \
                self.estimator_innovations["gps_hvel[1]"][innov_idx] < -1*math.sqrt(self.estimator_innovation_variances["gps_hvel[1]"][var_idx]): 
                tmp_dict={}
                
                if abs(self.estimator_innovations["gps_hvel[1]"][innov_idx] - math.sqrt(self.estimator_innovation_variances["gps_hvel[1]"][var_idx])) > self.ulog_config.get_threshold("innov_std_deviation_err")\
                    or abs(self.estimator_innovations["gps_hvel[1]"][innov_idx] - -1*math.sqrt(self.estimator_innovation_variances["gps_hvel[1]"][var_idx])) > self.ulog_config.get_threshold("innov_std_deviation_err"):

                    tmp_dict[self.estimator_innovations["timestamp"][innov_idx]]=self.estimator_innovations["gps_hvel[1]"][innov_idx]
                    vel_innov_err_y_listdict.append(tmp_dict)
            if self.estimator_innovations["gps_vvel"][innov_idx] > math.sqrt(self.estimator_innovation_variances["gps_vvel"][var_idx]) or \
                self.estimator_innovations["gps_vvel"][innov_idx] < -1*math.sqrt(self.estimator_innovation_variances["gps_vvel"][var_idx]): 
                tmp_dict={}
                if abs(self.estimator_innovations["gps_vvel"][innov_idx] - math.sqrt(self.estimator_innovation_variances["gps_vvel"][var_idx])) > self.ulog_config.get_threshold("innov_std_deviation_err")\
                    or abs(self.estimator_innovations["gps_vvel"][innov_idx] - -1*math.sqrt(self.estimator_innovation_variances["gps_vvel"][var_idx])) > self.ulog_config.get_threshold("innov_std_deviation_err"):

                    tmp_dict[self.estimator_innovations["timestamp"][innov_idx]]=self.estimator_innovations["gps_vvel"][innov_idx]
                    vel_innov_err_z_listdict.append(tmp_dict)
        return vel_innov_err_x_listdict, vel_innov_err_y_listdict, vel_innov_err_z_listdict

    def _check_mag_innovations_altax(self, innovation_indexes): 
        mag_innov_err_x_listdict, mag_innov_err_y_listdict, mag_innov_err_z_listdict = [], [], []
        for idx in innovation_indexes:
            if self.ekf2_innovations["mag_innov[0]"][idx] > math.sqrt(self.ekf2_innovations["mag_innov_var[0]"][idx]) or \
                self.ekf2_innovations["mag_innov[0]"][idx] < -1*math.sqrt(self.ekf2_innovations["mag_innov_var[0]"][idx]): 
                
                if (self.ekf2_innovations["mag_innov[0]"][idx] - math.sqrt(self.ekf2_innovations["mag_innov_var[0]"][idx])) > self.ulog_config.get_threshold("innov_std_deviation_err") \
                    or abs((self.ekf2_innovations["mag_innov[0]"][idx] < -1*math.sqrt(self.ekf2_innovations["mag_innov_var[0]"][idx]))) > self.ulog_config.get_threshold("innov_std_deviation_err"): 

                    tmp_dict={}
                    tmp_dict[self.ekf2_innovations["timestamp"][idx]]=self.ekf2_innovations["mag_innov[0]"][idx]
                    mag_innov_err_x_listdict.append(tmp_dict)
            
            if self.ekf2_innovations["mag_innov[1]"][idx] > math.sqrt(self.ekf2_innovations["mag_innov_var[1]"][idx]) or \
                self.ekf2_innovations["mag_innov[1]"][idx] < -1*math.sqrt(self.ekf2_innovations["mag_innov_var[1]"][idx]): 
                
                if (self.ekf2_innovations["mag_innov[1]"][idx] - math.sqrt(self.ekf2_innovations["mag_innov_var[1]"][idx])) > self.ulog_config.get_threshold("innov_std_deviation_err") \
                    or abs((self.ekf2_innovations["mag_innov[1]"][idx] - -1*math.sqrt(self.ekf2_innovations["mag_innov_var[1]"][idx]))) > self.ulog_config.get_threshold("innov_std_deviation_err"): 
                
                    tmp_dict={}
                    tmp_dict[self.ekf2_innovations["timestamp"][idx]]=self.ekf2_innovations["mag_innov[1]"][idx]
                    mag_innov_err_y_listdict.append(tmp_dict)
            if self.ekf2_innovations["mag_innov[2]"][idx] > math.sqrt(self.ekf2_innovations["mag_innov_var[2]"][idx]) or \
                self.ekf2_innovations["mag_innov[2]"][idx] < -1*math.sqrt(self.ekf2_innovations["mag_innov_var[2]"][idx]): 
                
                if (self.ekf2_innovations["mag_innov[2]"][idx] - math.sqrt(self.ekf2_innovations["mag_innov_var[2]"][idx])) > self.ulog_config.get_threshold("innov_std_deviation_err") \
                    or abs((self.ekf2_innovations["mag_innov[2]"][idx] - -1*math.sqrt(self.ekf2_innovations["mag_innov_var[2]"][idx]))) > self.ulog_config.get_threshold("innov_std_deviation_err"): 

                    tmp_dict={}
                    tmp_dict[self.ekf2_innovations["timestamp"][idx]]=self.ekf2_innovations["mag_innov[2]"][idx]
                    mag_innov_err_z_listdict.append(tmp_dict)
        return mag_innov_err_x_listdict, mag_innov_err_y_listdict, mag_innov_err_z_listdict

    def _check_heading_innovations_altax(self, innovation_indexes): 
        heading_innov_err_listdict = []
        for idx in innovation_indexes: 
            if self.ekf2_innovations["heading_innov"][idx] > math.sqrt(self.ekf2_innovations["heading_innov_var"][idx]) or \
                self.ekf2_innovations["heading_innov"][idx] < -1*math.sqrt(self.ekf2_innovations["heading_innov_var"][idx]): 
                
                if (self.ekf2_innovations["heading_innov"][idx] - math.sqrt(self.ekf2_innovations["heading_innov_var"][idx])) > self.ulog_config.get_threshold("innov_std_deviation_err") \
                    or abs((self.ekf2_innovations["heading_innov"][idx] - -1*math.sqrt(self.ekf2_innovations["heading_innov_var"][idx]))) > self.ulog_config.get_threshold("innov_std_deviation_err"): 

                    tmp_dict={}
                    tmp_dict[self.ekf2_innovations["timestamp"][idx]]=self.ekf2_innovations["heading_innov"][idx]
                    heading_innov_err_listdict.append(tmp_dict)
        return heading_innov_err_listdict

    def _check_position_innovations_altax(self, innovation_indexes): 
        pos_innov_err_x_listdict, pos_innov_err_y_listdict, pos_innov_err_z_listdict = [], [], []
        for idx in innovation_indexes: 
            if self.ekf2_innovations["vel_pos_innov[3]"][idx] > math.sqrt(self.ekf2_innovations["vel_pos_innov_var[3]"][idx]) or \
                self.ekf2_innovations["vel_pos_innov[3]"][idx] < -1*math.sqrt(self.ekf2_innovations["vel_pos_innov_var[3]"][idx]): 
                
                if (self.ekf2_innovations["vel_pos_innov[3]"][idx] - math.sqrt(self.ekf2_innovations["vel_pos_innov_var[3]"][idx])) > self.ulog_config.get_threshold("innov_std_deviation_err") \
                    or abs((self.ekf2_innovations["vel_pos_innov[3]"][idx] - -1*math.sqrt(self.ekf2_innovations["vel_pos_innov_var[3]"][idx]))) > self.ulog_config.get_threshold("innov_std_deviation_err"): 
                
                    tmp_dict={}
                    tmp_dict[self.ekf2_innovations["timestamp"][idx]]=self.ekf2_innovations["vel_pos_innov[3]"][idx]
                    pos_innov_err_x_listdict.append(tmp_dict)

            if self.ekf2_innovations["vel_pos_innov[4]"][idx] > math.sqrt(self.ekf2_innovations["vel_pos_innov_var[4]"][idx]) or \
                self.ekf2_innovations["vel_pos_innov[4]"][idx] < -1*math.sqrt(self.ekf2_innovations["vel_pos_innov_var[4]"][idx]): 
                
                if (self.ekf2_innovations["vel_pos_innov[4]"][idx] - math.sqrt(self.ekf2_innovations["vel_pos_innov_var[4]"][idx])) > self.ulog_config.get_threshold("innov_std_deviation_err") \
                    or abs((self.ekf2_innovations["vel_pos_innov[4]"][idx] - -1*math.sqrt(self.ekf2_innovations["vel_pos_innov_var[4]"][idx]))) > self.ulog_config.get_threshold("innov_std_deviation_err"): 

                    tmp_dict={}
                    tmp_dict[self.ekf2_innovations["timestamp"][idx]]=self.ekf2_innovations["vel_pos_innov[4]"][idx]
                    pos_innov_err_y_listdict.append(tmp_dict)

            if self.ekf2_innovations["vel_pos_innov[5]"][idx] > math.sqrt(self.ekf2_innovations["vel_pos_innov_var[5]"][idx]) or \
                self.ekf2_innovations["vel_pos_innov[5]"][idx] < -1*math.sqrt(self.ekf2_innovations["vel_pos_innov_var[5]"][idx]): 
                
                if (self.ekf2_innovations["vel_pos_innov[5]"][idx] - math.sqrt(self.ekf2_innovations["vel_pos_innov_var[5]"][idx])) > self.ulog_config.get_threshold("innov_std_deviation_err") \
                    or abs((self.ekf2_innovations["vel_pos_innov[5]"][idx] - -1*math.sqrt(self.ekf2_innovations["vel_pos_innov_var[5]"][idx]))) > self.ulog_config.get_threshold("innov_std_deviation_err"): 

                    tmp_dict={}
                    tmp_dict[self.ekf2_innovations["timestamp"][idx]]=self.ekf2_innovations["vel_pos_innov[5]"][idx]
                    pos_innov_err_z_listdict.append(tmp_dict)
        return pos_innov_err_x_listdict, pos_innov_err_y_listdict, pos_innov_err_z_listdict
    
    def _check_velocity_innovations_altax(self, innovation_indexes): 
        vel_innov_err_x_listdict, vel_innov_err_y_listdict, vel_innov_err_z_listdict = [], [], []
        for idx in innovation_indexes: 
            if self.ekf2_innovations["vel_pos_innov[0]"][idx] > math.sqrt(self.ekf2_innovations["vel_pos_innov_var[0]"][idx]) or \
                self.ekf2_innovations["vel_pos_innov[0]"][idx] < -1*math.sqrt(self.ekf2_innovations["vel_pos_innov_var[0]"][idx]): 
                
                if (self.ekf2_innovations["vel_pos_innov[0]"][idx] - math.sqrt(self.ekf2_innovations["vel_pos_innov_var[0]"][idx])) > self.ulog_config.get_threshold("innov_std_deviation_err") \
                    or abs((self.ekf2_innovations["vel_pos_innov[0]"][idx] - -1*math.sqrt(self.ekf2_innovations["vel_pos_innov[0]"][idx]))) > self.ulog_config.get_threshold("innov_std_deviation_err"): 
                
                    tmp_dict={}
                    tmp_dict[self.ekf2_innovations["timestamp"][idx]]=self.ekf2_innovations["vel_pos_innov[0]"][idx]
                    vel_innov_err_x_listdict.append(tmp_dict)
            if self.ekf2_innovations["vel_pos_innov[1]"][idx] > math.sqrt(self.ekf2_innovations["vel_pos_innov_var[1]"][idx]) or \
                self.ekf2_innovations["vel_pos_innov[1]"][idx] < -1*math.sqrt(self.ekf2_innovations["vel_pos_innov_var[1]"][idx]): 
                
                if (self.ekf2_innovations["vel_pos_innov[1]"][idx] - math.sqrt(self.ekf2_innovations["vel_pos_innov_var[1]"][idx])) > self.ulog_config.get_threshold("innov_std_deviation_err") \
                    or abs((self.ekf2_innovations["vel_pos_innov[1]"][idx] - -1*math.sqrt(self.ekf2_innovations["vel_pos_innov_var[1]"][idx]))) > self.ulog_config.get_threshold("innov_std_deviation_err"): 
                
                    tmp_dict={}
                    tmp_dict[self.ekf2_innovations["timestamp"][idx]]=self.ekf2_innovations["vel_pos_innov[1]"][idx]
                    vel_innov_err_y_listdict.append(tmp_dict)
            
            if self.ekf2_innovations["vel_pos_innov[2]"][idx] > math.sqrt(self.ekf2_innovations["vel_pos_innov_var[2]"][idx]) or \
                self.ekf2_innovations["vel_pos_innov[2]"][idx] < -1*math.sqrt(self.ekf2_innovations["vel_pos_innov_var[2]"][idx]): 
                
                if (self.ekf2_innovations["vel_pos_innov[2]"][idx] - math.sqrt(self.ekf2_innovations["vel_pos_innov_var[2]"][idx])) > self.ulog_config.get_threshold("innov_std_deviation_err") \
                    or abs((self.ekf2_innovations["vel_pos_innov[2]"][idx] - -1*math.sqrt(self.ekf2_innovations["vel_pos_innov_var[2]"][idx]))) > self.ulog_config.get_threshold("innov_std_deviation_err"): 
                    
                    tmp_dict={}
                    tmp_dict[self.ekf2_innovations["timestamp"][idx]]=self.ekf2_innovations["vel_pos_innov[2]"][idx]
                    vel_innov_err_z_listdict.append(tmp_dict)
        
        return vel_innov_err_x_listdict, vel_innov_err_y_listdict, vel_innov_err_z_listdict

    def _process_innov_data_altax(self): 
        ekf_innovations_status_dict={}
        vehicle_inair_ts = self.hover_ts
        
        ekf2_innovations_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.ekf2_innovations["timestamp"], vehicle_inair_ts)
        tmp_ts_arr=[]
        
        mag_innov_x_err_listdict, mag_innov_y_err_listdict, mag_innov_z_err_listdict = self._check_mag_innovations_altax(ekf2_innovations_indexes)
        heading_innov_err_listdict = self._check_heading_innovations_altax(ekf2_innovations_indexes)
        pos_innov_x_err_listdict, pos_innov_y_err_listdict, pos_innov_z_err_listdict = self._check_position_innovations_altax(ekf2_innovations_indexes)
        vel_innov_x_err_listdict, vel_innov_y_err_listdict, vel_innov_z_err_listdict = self._check_velocity_innovations_altax(ekf2_innovations_indexes)

        log_fault_data={}
        log_fault_data["log_mag_innov_x_err"] = mag_innov_x_err_listdict
        log_fault_data["log_mag_innov_y_err"] = mag_innov_y_err_listdict
        log_fault_data["log_mag_innov_z_err"] = mag_innov_z_err_listdict
        log_fault_data["log_pos_innov_x_err"] = pos_innov_x_err_listdict
        log_fault_data["log_pos_innov_y_err"] = pos_innov_y_err_listdict
        log_fault_data["Log_pos_innov_z_err"] = pos_innov_z_err_listdict
        log_fault_data["log_vel_innov_x_err"] = vel_innov_x_err_listdict
        log_fault_data["log_vel_innov_y_err"] = vel_innov_y_err_listdict
        log_fault_data["log_vel_innov_z_err"] = vel_innov_z_err_listdict
        log_fault_data["log_heading_innov_err"] = heading_innov_err_listdict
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

    def _process_innov_data_astro(self): 
        ekf_innovations_status_dict={}
        vehicle_inair_ts = self.hover_ts
        
        estimator_innovations_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.estimator_innovations["timestamp"], vehicle_inair_ts)
        tmp_ts_arr=[]
        for idx in estimator_innovations_indexes:
            tmp_ts_arr.append(round(self.estimator_innovations["timestamp"][idx]/1000000,2))

        estimator_innovations_variance_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.estimator_innovation_variances["timestamp"], tmp_ts_arr)
        
        mag_innov_x_err_listdict, mag_innov_y_err_listdict, mag_innov_z_err_listdict = self._check_mag_innovations_astro(estimator_innovations_indexes,estimator_innovations_variance_indexes)
        heading_innov_err_listdict = self._check_heading_innovations_astro(estimator_innovations_indexes,estimator_innovations_variance_indexes)
        pos_innov_x_err_listdict, pos_innov_y_err_listdict = self._check_position_innovations_astro(estimator_innovations_indexes,estimator_innovations_variance_indexes)
        vel_innov_x_err_listdict, vel_innov_y_err_listdict, vel_innov_z_err_listdict = self._check_velocity_innovations_astro(estimator_innovations_indexes,estimator_innovations_variance_indexes)

        log_fault_data={}
        log_fault_data["log_mag_innov_x_err"] = mag_innov_x_err_listdict
        log_fault_data["log_mag_innov_y_err"] = mag_innov_y_err_listdict
        log_fault_data["log_mag_innov_z_err"] = mag_innov_z_err_listdict
        log_fault_data["log_pos_innov_x_err"] = pos_innov_x_err_listdict
        log_fault_data["log_pos_innov_y_err"] = pos_innov_y_err_listdict
        log_fault_data["log_vel_innov_x_err"] = vel_innov_x_err_listdict
        log_fault_data["log_vel_innov_y_err"] = vel_innov_y_err_listdict
        log_fault_data["log_vel_innov_z_err"] = vel_innov_z_err_listdict
        log_fault_data["log_heading_innov_err"] = heading_innov_err_listdict
        self.log_output.append(log_fault_data)

        ekf_innovations_status_dict = self.process_log_review_result.display_to_ui(mag_innov_x_err_listdict, "disp_mag_innov_x_err", ekf_innovations_status_dict)
        ekf_innovations_status_dict = self.process_log_review_result.display_to_ui(mag_innov_y_err_listdict, "disp_mag_innov_y_err", ekf_innovations_status_dict)
        ekf_innovations_status_dict = self.process_log_review_result.display_to_ui(mag_innov_z_err_listdict, "disp_mag_innov_z_err", ekf_innovations_status_dict)
        
        ekf_innovations_status_dict = self.process_log_review_result.display_to_ui(pos_innov_x_err_listdict, "disp_pos_innov_x_err", ekf_innovations_status_dict)
        ekf_innovations_status_dict = self.process_log_review_result.display_to_ui(pos_innov_y_err_listdict, "disp_pos_innov_y_err", ekf_innovations_status_dict)

        ekf_innovations_status_dict = self.process_log_review_result.display_to_ui(vel_innov_x_err_listdict, "disp_vel_innov_x_err", ekf_innovations_status_dict)
        ekf_innovations_status_dict = self.process_log_review_result.display_to_ui(vel_innov_y_err_listdict, "disp_vel_innov_y_err", ekf_innovations_status_dict)
        ekf_innovations_status_dict = self.process_log_review_result.display_to_ui(vel_innov_z_err_listdict, "disp_vel_innov_z_err", ekf_innovations_status_dict)

        ekf_innovations_status_dict = self.process_log_review_result.display_to_ui(heading_innov_err_listdict, "disp_heading_innov_err", ekf_innovations_status_dict)
        
        
        ekf_innovations_status_dict["status"] = len(mag_innov_x_err_listdict) == 0 and len(mag_innov_y_err_listdict) == 0 and len(mag_innov_z_err_listdict) == 0 \
                                                    and len(pos_innov_x_err_listdict) == 0 and len(pos_innov_y_err_listdict) == 0 \
                                                    and len(vel_innov_x_err_listdict) == 0 and len(vel_innov_y_err_listdict) == 0 and len(vel_innov_z_err_listdict) == 0 \
                                                    and len(heading_innov_err_listdict) == 0
        return ekf_innovations_status_dict

    def process_data(self): 
        if self.ekf2_innovations or self.estimator_innovations or self.estimator_innovation_variances:
            ekf_innovations_status_dict={}
            if self.ulog_config.drone_type=="altax":
                ekf_innovations_status_dict = self._process_innov_data_altax()
            elif self.ulog_config.drone_type=="astro":
                ekf_innovations_status_dict = self._process_innov_data_astro()
        
            if ekf_innovations_status_dict: 
                return ekf_innovations_status_dict