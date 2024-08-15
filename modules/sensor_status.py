class SensorStatus: 
    def __init__(self, base_module_class):
        self.ulog_config = base_module_class.ulog_config
        self.vehicle_motion_state_ts = base_module_class.vehicle_motion_state_ts
        self.process_log_review_result = base_module_class.process_log_review_result
        self.hover_ts = base_module_class.hover_ts

        self.sensors_combined_dict = base_module_class.ulog_dict["sensor_combined"]
        self.fastforward_ts_arr = base_module_class.vehicle_motion_ts
        
        self.log_output=base_module_class.log_output

    def _check_raw_accel_data_fastforward(self, fastforward_ts_indexes): 
        
        accel_fault_x_ff_listdict=[]
        accel_fault_y_ff_listdict=[]
        accel_fault_z_ff_listdict=[]

        for index in fastforward_ts_indexes: 
            if self.sensors_combined_dict["accelerometer_m_s2[0]"][index] < self.ulog_config.get_threshold("accel_noise_fastforward")[0] or \
                self.sensors_combined_dict["accelerometer_m_s2[0]"][index] > self.ulog_config.get_threshold("accel_noise_fastforward")[1]: 
                tmp_dict={}
                tmp_dict[self.sensors_combined_dict["timestamp"][index]]=self.sensors_combined_dict["accelerometer_m_s2[0]"][index]
                accel_fault_x_ff_listdict.append(tmp_dict)
            if self.sensors_combined_dict["accelerometer_m_s2[1]"][index] < self.ulog_config.get_threshold("accel_noise_fastforward")[0] or \
                self.sensors_combined_dict["accelerometer_m_s2[1]"][index] > self.ulog_config.get_threshold("accel_noise_fastforward")[1]:
                    tmp_dict={}
                    tmp_dict[self.sensors_combined_dict["timestamp"][index]]=self.sensors_combined_dict["accelerometer_m_s2[1]"][index]
                    accel_fault_y_ff_listdict.append(tmp_dict)

            if self.sensors_combined_dict["accelerometer_m_s2[2]"][index] < self.ulog_config.get_threshold("accel_noise_fastforward")[0] or \
                self.sensors_combined_dict["accelerometer_m_s2[2]"][index] > self.ulog_config.get_threshold("accel_noise_fastforward")[1]:
                    tmp_dict={}
                    tmp_dict[self.sensors_combined_dict["timestamp"][index]]=self.sensors_combined_dict["accelerometer_m_s2[2]"][index]
                    accel_fault_z_ff_listdict.append(tmp_dict)
        return accel_fault_x_ff_listdict, accel_fault_y_ff_listdict, accel_fault_z_ff_listdict

    def _check_accel_gyro_data_hover(self, hover_ts_indexes): 

        gyro_fault_x_hover_listdict = []
        gyro_fault_y_hover_listdict = []
        gyro_fault_z_hover_listdict = []

        accel_fault_x_hover_listdict = []
        accel_fault_y_hover_listdict = []
        accel_fault_z_hover_listdict = []

        for index in hover_ts_indexes: 
            if self.sensors_combined_dict["accelerometer_m_s2[0]"][index] < self.ulog_config.get_threshold("accel_noise_hover")[0] or \
                self.sensors_combined_dict["accelerometer_m_s2[0]"][index] > self.ulog_config.get_threshold("accel_noise_hover")[1]: 
                        tmp_dict={}
                        tmp_dict[self.sensors_combined_dict["timestamp"][index]] = self.sensors_combined_dict["accelerometer_m_s2[0]"][index]
                        accel_fault_x_hover_listdict.append(tmp_dict)
            
            if self.sensors_combined_dict["accelerometer_m_s2[1]"][index] < self.ulog_config.get_threshold("accel_noise_hover")[0] or \
                self.sensors_combined_dict["accelerometer_m_s2[1]"][index] > self.ulog_config.get_threshold("accel_noise_hover")[1]: 
                        tmp_dict={}
                        tmp_dict[self.sensors_combined_dict["timestamp"][index]] = self.sensors_combined_dict["accelerometer_m_s2[1]"][index]
                        accel_fault_y_hover_listdict.append(tmp_dict)

            if self.sensors_combined_dict["accelerometer_m_s2[2]"][index] < self.ulog_config.get_threshold("accel_noise_hover")[0] or \
                self.sensors_combined_dict["accelerometer_m_s2[2]"][index] > self.ulog_config.get_threshold("accel_noise_hover")[1]: 
                        tmp_dict={}
                        tmp_dict[self.sensors_combined_dict["timestamp"][index]] = self.sensors_combined_dict["accelerometer_m_s2[2]"][index]
                        accel_fault_z_hover_listdict.append(tmp_dict)

            if self.sensors_combined_dict["gyro_rad[0]"][index] < self.ulog_config.get_threshold("gyro_noise_hover")[0] or \
                self.sensors_combined_dict["gyro_rad[0]"][index] > self.ulog_config.get_threshold("gyro_noise_hover")[1]: 
                        tmp_dict={}
                        tmp_dict[self.sensors_combined_dict["timestamp"][index]] = self.sensors_combined_dict["gyro_rad[0]"][index]
                        gyro_fault_x_hover_listdict.append(tmp_dict)
            
            if self.sensors_combined_dict["gyro_rad[1]"][index] < self.ulog_config.get_threshold("gyro_noise_hover")[0] or \
                self.sensors_combined_dict["gyro_rad[1]"][index] > self.ulog_config.get_threshold("gyro_noise_hover")[1]: 
                        tmp_dict={}
                        tmp_dict[self.sensors_combined_dict["timestamp"][index]] = self.sensors_combined_dict["gyro_rad[1]"][index]
                        gyro_fault_y_hover_listdict.append(tmp_dict)
            
            if self.sensors_combined_dict["gyro_rad[2]"][index] < self.ulog_config.get_threshold("gyro_noise_hover")[0] or \
                self.sensors_combined_dict["gyro_rad[2]"][index] > self.ulog_config.get_threshold("gyro_noise_hover")[1]: 
                        tmp_dict={}
                        tmp_dict[self.sensors_combined_dict["timestamp"][index]] = self.sensors_combined_dict["gyro_rad[2]"][index]
                        gyro_fault_z_hover_listdict.append(tmp_dict)

        return accel_fault_x_hover_listdict, accel_fault_y_hover_listdict, accel_fault_z_hover_listdict, gyro_fault_x_hover_listdict, gyro_fault_y_hover_listdict, gyro_fault_z_hover_listdict        
    
    def process_data(self): 
        hover_ts_indexes = self.vehicle_motion_state_ts.find_closest_timestamps_indexes(self.sensors_combined_dict["timestamp"], self.hover_ts, "sensor status")
        fastforward_ts_indexes = self.vehicle_motion_state_ts.find_closest_timestamps_indexes(self.sensors_combined_dict["timestamp"], self.fastforward_ts_arr, "sensor status")
    
        accel_fault_x_hover_listdict, accel_fault_y_hover_listdict, accel_fault_z_hover_listdict, gyro_fault_x_hover_listdict, gyro_fault_y_hover_listdict, gyro_fault_z_hover_listdict = self._check_accel_gyro_data_hover(hover_ts_indexes)       
        accel_fault_x_ff_listdict, accel_fault_y_ff_listdict, accel_fault_z_ff_listdict = self._check_raw_accel_data_fastforward(fastforward_ts_indexes)
        
        sensor_status_dict={}
        
        combined_accel_hover = accel_fault_x_hover_listdict + accel_fault_y_hover_listdict + accel_fault_z_hover_listdict
        combined_gyro_hover = gyro_fault_x_hover_listdict + gyro_fault_y_hover_listdict + gyro_fault_z_hover_listdict
        combined_accel_ff = accel_fault_x_ff_listdict + accel_fault_y_ff_listdict + accel_fault_z_ff_listdict

        log_fault_data={}
        log_fault_data["combined_accel_hover"] = combined_accel_hover
        log_fault_data["combined_gyro_hover"] = combined_gyro_hover
        log_fault_data["combined_accel_ff"] = combined_accel_ff
        self.log_output.append(log_fault_data)

        sensor_status_dict = self.process_log_review_result.display_to_ui(combined_accel_hover, "disp_accel_noise_data_hover", sensor_status_dict)
        sensor_status_dict = self.process_log_review_result.display_to_ui(combined_gyro_hover, "disp_gyro_noise_data_hover", sensor_status_dict)
        sensor_status_dict = self.process_log_review_result.display_to_ui(combined_accel_ff, "disp_accel_noise_data_fastforward",sensor_status_dict)
        sensor_status_dict["status"] = len(combined_accel_hover) == 0 and len(combined_gyro_hover) == 0 and len(combined_accel_ff) == 0

        return sensor_status_dict
