import numpy as np
from modules.health_check.base_health_check import BaseHealthCheck

class SensorStatus(BaseHealthCheck):
    def get_required_topics(self):
        return [
            "sensor_combined",
            "vehicle_magnetometer",
            "vehicle_imu",
            "vehicle_imu_status",
            "vehicle_air_data",
            "estimator_status"
        ]

    def __init__(self, base_module_class):
        super().__init__(base_module_class)
        self.ulog_config = base_module_class.ulog_config
        self.vehicle_motion_state_instance = base_module_class.vehicle_motion_state_instance
        self.process_log_review_result = base_module_class.process_log_review_result
        self.log_output = base_module_class.log_output
        self.hover_ts = base_module_class.hover_ts
        self.fastforward_ts = base_module_class.fastforward_ts
        self.vehicle_motion_ts = base_module_class.vehicle_motion_ts

        if not self.validation_result:
            self.sensor_combined = self.topic_data["sensor_combined"]
            self.vehicle_magnetometer = self.topic_data["vehicle_magnetometer"]
            self.vehicle_imu = self.topic_data["vehicle_imu"]
            self.vehicle_imu_status = self.topic_data["vehicle_imu_status"]
            self.vehicle_air_data = self.topic_data["vehicle_air_data"]
            self.estimator_status = self.topic_data["estimator_status"]

    def _check_raw_accel_data_fastforward(self, fastforward_ts_indexes): 
        
        accel_fault_x_ff_listdict=[]
        accel_fault_y_ff_listdict=[]
        accel_fault_z_ff_listdict=[]

        for index in fastforward_ts_indexes: 
            if self.sensor_combined["accelerometer_m_s2[0]"][index] < self.ulog_config.get_threshold("accel_noise_fastforward")[0] or \
                self.sensor_combined["accelerometer_m_s2[0]"][index] > self.ulog_config.get_threshold("accel_noise_fastforward")[1]: 
                tmp_dict={}
                tmp_dict[self.sensor_combined["timestamp"][index]] = self.sensor_combined["accelerometer_m_s2[0]"][index]
                accel_fault_x_ff_listdict.append(tmp_dict)
            if self.sensor_combined["accelerometer_m_s2[1]"][index] < self.ulog_config.get_threshold("accel_noise_fastforward")[0] or \
                self.sensor_combined["accelerometer_m_s2[1]"][index] > self.ulog_config.get_threshold("accel_noise_fastforward")[1]:
                    tmp_dict={}
                    tmp_dict[self.sensor_combined["timestamp"][index]] = self.sensor_combined["accelerometer_m_s2[1]"][index]
                    accel_fault_y_ff_listdict.append(tmp_dict)

            if self.sensor_combined["accelerometer_m_s2[2]"][index] < self.ulog_config.get_threshold("accel_noise_fastforward")[0] or \
                self.sensor_combined["accelerometer_m_s2[2]"][index] > self.ulog_config.get_threshold("accel_noise_fastforward")[1]:
                    tmp_dict={}
                    tmp_dict[self.sensor_combined["timestamp"][index]] = self.sensor_combined["accelerometer_m_s2[2]"][index]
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
            if self.sensor_combined["accelerometer_m_s2[0]"][index] < self.ulog_config.get_threshold("accel_noise_hover")[0] or \
                self.sensor_combined["accelerometer_m_s2[0]"][index] > self.ulog_config.get_threshold("accel_noise_hover")[1]: 
                        tmp_dict={}
                        tmp_dict[self.sensor_combined["timestamp"][index]] = self.sensor_combined["accelerometer_m_s2[0]"][index]
                        accel_fault_x_hover_listdict.append(tmp_dict)
            
            if self.sensor_combined["accelerometer_m_s2[1]"][index] < self.ulog_config.get_threshold("accel_noise_hover")[0] or \
                self.sensor_combined["accelerometer_m_s2[1]"][index] > self.ulog_config.get_threshold("accel_noise_hover")[1]: 
                        tmp_dict={}
                        tmp_dict[self.sensor_combined["timestamp"][index]] = self.sensor_combined["accelerometer_m_s2[1]"][index]
                        accel_fault_y_hover_listdict.append(tmp_dict)

            if self.sensor_combined["accelerometer_m_s2[2]"][index] < self.ulog_config.get_threshold("accel_noise_hover")[0] or \
                self.sensor_combined["accelerometer_m_s2[2]"][index] > self.ulog_config.get_threshold("accel_noise_hover")[1]: 
                        tmp_dict={}
                        tmp_dict[self.sensor_combined["timestamp"][index]] = self.sensor_combined["accelerometer_m_s2[2]"][index]
                        accel_fault_z_hover_listdict.append(tmp_dict)

            if self.sensor_combined["gyro_rad[0]"][index] < self.ulog_config.get_threshold("gyro_noise_hover")[0] or \
                self.sensor_combined["gyro_rad[0]"][index] > self.ulog_config.get_threshold("gyro_noise_hover")[1]: 
                        tmp_dict={}
                        tmp_dict[self.sensor_combined["timestamp"][index]] = self.sensor_combined["gyro_rad[0]"][index]
                        gyro_fault_x_hover_listdict.append(tmp_dict)
            
            if self.sensor_combined["gyro_rad[1]"][index] < self.ulog_config.get_threshold("gyro_noise_hover")[0] or \
                self.sensor_combined["gyro_rad[1]"][index] > self.ulog_config.get_threshold("gyro_noise_hover")[1]: 
                        tmp_dict={}
                        tmp_dict[self.sensor_combined["timestamp"][index]] = self.sensor_combined["gyro_rad[1]"][index]
                        gyro_fault_y_hover_listdict.append(tmp_dict)
            
            if self.sensor_combined["gyro_rad[2]"][index] < self.ulog_config.get_threshold("gyro_noise_hover")[0] or \
                self.sensor_combined["gyro_rad[2]"][index] > self.ulog_config.get_threshold("gyro_noise_hover")[1]: 
                        tmp_dict={}
                        tmp_dict[self.sensor_combined["timestamp"][index]] = self.sensor_combined["gyro_rad[2]"][index]
                        gyro_fault_z_hover_listdict.append(tmp_dict)

        return accel_fault_x_hover_listdict, accel_fault_y_hover_listdict, accel_fault_z_hover_listdict, gyro_fault_x_hover_listdict, gyro_fault_y_hover_listdict, gyro_fault_z_hover_listdict        
    
    def _get_mag_norm(self, mag_x_arr, mag_y_arr, mag_z_arr): 
        mag_norm=[]
        for idx in range(len(mag_x_arr)): 
            mag_norm.append(np.sqrt(mag_x_arr[idx]**2 + mag_y_arr[idx]**2 + mag_z_arr[idx]**2))
        return mag_norm

    def _check_mag_norm(self): 
        # checks to make sure norm is > the norm threshold, and no spikes in norm data
        # if any of those do not pass the threshold, then those values are tracked
        mag_norm_err_listdict=[]
        mag_norm_arr = self._get_mag_norm(self.vehicle_magnetometer["magnetometer_ga[0]"],
                                    self.vehicle_magnetometer["magnetometer_ga[1]"], 
                                    self.vehicle_magnetometer["magnetometer_ga[2]"])
        for idx in range(len(mag_norm_arr)): 
            tmp_dict={}
            if mag_norm_arr[idx] > self.ulog_config.get_threshold("magnetometer_norm"): 
                tmp_dict[self.vehicle_magnetometer["timestamp"][idx]]=mag_norm_arr[idx]
                mag_norm_err_listdict.append(tmp_dict)
        # check for spikes > 0.65 in mag norm  data
        for idx in range(1, len(mag_norm_arr)-1): 
            tmp_dict={}
            if mag_norm_arr[idx] > mag_norm_arr[idx-1] and mag_norm_arr[idx] > mag_norm_arr[idx+1]: 
                if   mag_norm_arr[idx] > self.ulog_config.get_threshold("magnetometer_norm_spike"): 
                    tmp_dict[self.vehicle_magnetometer["timestamp"][idx]]=mag_norm_arr[idx]
                    mag_norm_err_listdict.append(tmp_dict)

        return mag_norm_err_listdict
    

    def _process_data_with_fastforward_ts(self, sensor_status_dict, fastforward_ts_indexes): 
        # Get accelerometer fault data for each axis during fast forward
        accel_fault_x_ff_listdict, accel_fault_y_ff_listdict, accel_fault_z_ff_listdict = self._check_raw_accel_data_fastforward(fastforward_ts_indexes)

        # Combine all accelerometer faults
        combined_accel_ff = accel_fault_x_ff_listdict + accel_fault_y_ff_listdict + accel_fault_z_ff_listdict
        
        # Log the fault data
        self.log_output.append({
            "log_accel_noise_data_fastforward": combined_accel_ff
        })

        # Create and return the sensor status dictionary
        sensor_status_dict = self.process_log_review_result.display_to_ui(
            combined_accel_ff, 
            "disp_accel_noise_data_fastforward",
            sensor_status_dict
        )

        sensor_status_dict["status"] &= (sensor_status_dict["status"] and  len(combined_accel_ff) == 0)
        
        return sensor_status_dict

    def _process_mag_norm_data(self):
        sensor_status_dict={}
        log_fault_data={}

        mag_norm_err_listdict = self._check_mag_norm()
        log_fault_data["log_magnetometer_norm"] = mag_norm_err_listdict
        self.log_output.append(log_fault_data)

        sensor_status_dict = self.process_log_review_result.display_to_ui(mag_norm_err_listdict, "disp_magnetometer_norm",sensor_status_dict)
        sensor_status_dict["status"] = len(mag_norm_err_listdict)==0
        return sensor_status_dict 

    def _process_data_with_hover_ts(self, sensor_status_dict, hover_ts_indexes): 
        log_fault_data={}
        
        accel_fault_x_hover_listdict, accel_fault_y_hover_listdict, accel_fault_z_hover_listdict, gyro_fault_x_hover_listdict, gyro_fault_y_hover_listdict, gyro_fault_z_hover_listdict = self._check_accel_gyro_data_hover(hover_ts_indexes)

        combined_accel_hover = accel_fault_x_hover_listdict + accel_fault_y_hover_listdict + accel_fault_z_hover_listdict
        combined_gyro_hover = gyro_fault_x_hover_listdict + gyro_fault_y_hover_listdict + gyro_fault_z_hover_listdict

        log_fault_data["log_accel_noise_data_hover"] = combined_accel_hover
        log_fault_data["log_gyro_noise_data_hover"] = combined_gyro_hover
        
        self.log_output.append(log_fault_data)

        sensor_status_dict = self.process_log_review_result.display_to_ui(combined_accel_hover, "disp_accel_noise_data_hover", sensor_status_dict)
        sensor_status_dict = self.process_log_review_result.display_to_ui(combined_gyro_hover, "disp_gyro_noise_data_hover", sensor_status_dict)

        sensor_status_dict["status"] &= len(combined_accel_hover) == 0 and len(combined_gyro_hover) == 0
        
        return sensor_status_dict

    def process_data(self):
        sensor_status_dict={}

        sensor_status_dict = self._process_mag_norm_data()
        
        if len(self.hover_ts) != 0:
            hover_ts_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.sensor_combined["timestamp"], self.hover_ts)
            sensor_status_dict = self._process_data_with_hover_ts(sensor_status_dict, hover_ts_indexes)
        
        elif len(self.fastforward_ts) != 0: 
                fastforward_ts_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.sensor_combined["timestamp"], self.fastforward_ts)
                sensor_status_dict = self._process_data_with_fastforward_ts(sensor_status_dict, fastforward_ts_indexes)
        
        if sensor_status_dict:
            return sensor_status_dict
