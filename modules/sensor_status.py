import numpy as np 
from utils.get_vehicle_motion_state_ts import GetVehicleMotionStateTS

class SensorStatus: 
    def __init__(self, *args, **kwargs):
        self.sensors_combined_dict = kwargs.get('sensor_data')
        self.hover_ts_arr = kwargs.get('hover_ts')
        self.fastforward_ts_arr = kwargs.get('fastforward_ts')
        self.log_thresholds = kwargs.get('log_thresholds')
            
    def _check_raw_accel_data_fastforward(self, fastforward_ts_indexes): 
        accel_noisedata_count = [0,0,0]
        accel_noise_data_fastforward = []
        for index in fastforward_ts_indexes: 
            if self.sensors_combined_dict["accelerometer_m_s2[0]"][index] < self.log_thresholds.get_threshold("accel_noise_fastforward")[0] or \
                self.sensors_combined_dict["accelerometer_m_s2[0]"][index] > self.log_thresholds.get_threshold("accel_noise_fastforward")[1]: 
                    accel_noise_data_fastforward.append({str(self.sensors_combined_dict["timestamp"][index]/1000000):str(self.sensors_combined_dict["accelerometer_m_s2[0]"][index])})

            if self.sensors_combined_dict["accelerometer_m_s2[1]"][index] < self.log_thresholds.get_threshold("accel_noise_fastforward")[0] or \
                self.sensors_combined_dict["accelerometer_m_s2[1]"][index] > self.log_thresholds.get_threshold("accel_noise_fastforward")[1]:
                    accel_noise_data_fastforward.append({str(self.sensors_combined_dict["timestamp"][index]/1000000):str(self.sensors_combined_dict["accelerometer_m_s2[1]"][index])})

            if self.sensors_combined_dict["accelerometer_m_s2[2]"][index] < self.log_thresholds.get_threshold("accel_noise_fastforward")[0] or \
                self.sensors_combined_dict["accelerometer_m_s2[2]"][index] > self.log_thresholds.get_threshold("accel_noise_fastforward")[1]:
                    accel_noise_data_fastforward.append({str(self.sensors_combined_dict["timestamp"][index]/1000000):str(self.sensors_combined_dict["accelerometer_m_s2[2]"][index])})

        return accel_noisedata_count, accel_noise_data_fastforward

    def _check_accel_gyro_data_hover(self, hover_ts_indexes): 
        accel_noisedata_count = [0, 0, 0]
        gyro_noisedata_count = [0, 0, 0]
        accel_noise_data = []
        gyro_noise_data = []

        for index in hover_ts_indexes: 
            if self.sensors_combined_dict["accelerometer_m_s2[0]"][index] < self.log_thresholds.get_threshold("accel_noise_hover")[0] or \
                self.sensors_combined_dict["accelerometer_m_s2[0]"][index] > self.log_thresholds.get_threshold("accel_noise_hover")[1]: 
                        accel_noisedata_count[0] +=1
                        accel_noise_data.append({str(self.sensors_combined_dict["timestamp"][index]/1000000):str(self.sensors_combined_dict["accelerometer_m_s2[0]"][index])})
            
            if self.sensors_combined_dict["accelerometer_m_s2[1]"][index] < self.log_thresholds.get_threshold("accel_noise_hover")[0] or \
                self.sensors_combined_dict["accelerometer_m_s2[1]"][index] > self.log_thresholds.get_threshold("accel_noise_hover")[1]: 
                        accel_noisedata_count[1] +=1
                        accel_noise_data.append({str(self.sensors_combined_dict["timestamp"][index]/1000000):str(self.sensors_combined_dict["accelerometer_m_s2[1]"][index])})

            if self.sensors_combined_dict["accelerometer_m_s2[2]"][index] < self.log_thresholds.get_threshold("accel_noise_hover")[0] or \
                self.sensors_combined_dict["accelerometer_m_s2[2]"][index] > self.log_thresholds.get_threshold("accel_noise_hover")[1]: 
                        accel_noisedata_count[2] +=1
                        accel_noise_data.append({str(self.sensors_combined_dict["timestamp"][index]/1000000):str(self.sensors_combined_dict["accelerometer_m_s2[2]"][index])})

            if self.sensors_combined_dict["gyro_rad[0]"][index] < self.log_thresholds.get_threshold("gyro_noise_hover")[0] or \
                self.sensors_combined_dict["gyro_rad[0]"][index] > self.log_thresholds.get_threshold("gyro_noise_hover")[1]: 
                        gyro_noisedata_count[0] +=1
                        gyro_noise_data.append({str(self.sensors_combined_dict["timestamp"][index]/1000000):str(self.sensors_combined_dict["gyro_rad[0]"][index])})
            
            if self.sensors_combined_dict["gyro_rad[1]"][index] < self.log_thresholds.get_threshold("gyro_noise_hover")[0] or \
                self.sensors_combined_dict["gyro_rad[1]"][index] > self.log_thresholds.get_threshold("gyro_noise_hover")[1]: 
                        gyro_noisedata_count[1] +=1
                        gyro_noise_data.append({str(self.sensors_combined_dict["timestamp"][index]/1000000):str(self.sensors_combined_dict["gyro_rad[1]"][index])})
            
            if self.sensors_combined_dict["gyro_rad[2]"][index] < self.log_thresholds.get_threshold("gyro_noise_hover")[0] or \
                self.sensors_combined_dict["gyro_rad[2]"][index] > self.log_thresholds.get_threshold("gyro_noise_hover")[1]: 
                        gyro_noisedata_count[2] +=1
                        gyro_noise_data.append({str(self.sensors_combined_dict["timestamp"][index]/1000000):str(self.sensors_combined_dict["gyro_rad[2]"][index])})

        return accel_noisedata_count, gyro_noisedata_count, accel_noise_data, gyro_noise_data

    def accel_gyro_check(self): 
        vehicle_motion_state_ts = GetVehicleMotionStateTS()
        hover_ts_indexes = vehicle_motion_state_ts.find_closest_timestamps_indexes(self.sensors_combined_dict["timestamp"], self.hover_ts_arr)
        fastforward_ts_indexes = vehicle_motion_state_ts.find_closest_timestamps_indexes(self.sensors_combined_dict["timestamp"], self.fastforward_ts_arr)
        
        self.accel_noisedata_hover_count, self.gyro_noisedata_hover_count, accel_noise_data_hover, gyro_noise_data_hover = self._check_accel_gyro_data_hover(hover_ts_indexes)
        self.accel_noisedata_fastforward_count, accel_noise_data_fastforward = self._check_raw_accel_data_fastforward(fastforward_ts_indexes)
        
        self.accelgyro_noise_status = {}
        if not accel_noise_data_hover and not gyro_noise_data_hover and not accel_noise_data_fastforward:
            self.accelgyro_noise_status["status"] = True
        else: 
            self.accelgyro_noise_status["status"] = False
        
        # self.accelgyro_noise_status["value_status"] = {
        #     "RAW Accel Data: X axis : Hover": self.accel_noisedata_hover_count[0]<1,
        #     "RAW Accel Data: Y axis : Hover": self.accel_noisedata_hover_count[1]<1,
        #     "RAW Accel Data: Z axis : Hover": self.accel_noisedata_hover_count[2]<1
        # }

        # self.accelgyro_noise_status["value"] = {
        #     "RAW Accel Data: X axis : Hover": self.accel_noisedata_hover_count[0]<1,
        #     "RAW Accel Data: Y axis : Hover": self.accel_noisedata_hover_count[1]<1,
        #     "RAW Accel Data: Z axis : Hover": self.accel_noisedata_hover_count[2]<1
        # }

        self.accelgyro_noise_status["value_status"] = {
            "RAW Accel Data - Hover": not bool(accel_noise_data_hover),
            "RAW Gyro Data - Hover": not bool(gyro_noise_data_hover),
            "RAW Accel Data - Fast Forward Flight": not bool(accel_noise_data_fastforward)
        }
        
        self.accelgyro_noise_status["value"] = {
            "RAW Accel Data - Hover": str(accel_noise_data_hover),
            "RAW Gyro Data - Hover": str(gyro_noise_data_hover),
            "RAW Accel Data - Fast Forward Flight": str(accel_noise_data_fastforward)
        }

        return self.accelgyro_noise_status
