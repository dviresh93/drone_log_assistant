import numpy as np 
class SensorStatus: 
    def __init__(self, *args, **kwargs):
        self.ards = args
        self.sensors_combined_dict = kwargs.get('sensor_data')
        self.hover_ts_arr = kwargs.get('hover_ts')
        self.accelgyro_noise_status = {}
    
    def get_fast_forward_flight(self): 
        return fast_forward_flight_ts_arr

    def check_raw_accel_gyro_data(self):
        accel_noisedata_count = [0,0,0]
        gyro_noisedata_count = [0,0,0]
        
        accel_x_hover = [self.sensors_combined_dict["accelerometer_m_s2[0]"][i] for i, ts in enumerate(self.hover_ts_arr) if ts in self.hover_ts_arr]
        accel_y_hover = [self.sensors_combined_dict["accelerometer_m_s2[1]"][i] for i, ts in enumerate(self.hover_ts_arr) if ts in self.hover_ts_arr]
        accel_z_hover = [self.sensors_combined_dict["accelerometer_m_s2[2]"][i] for i, ts in enumerate(self.hover_ts_arr) if ts in self.hover_ts_arr]

        gyro_x_hover = [self.sensors_combined_dict["gyro_rad[0]"][i] for i, ts in enumerate(self.hover_ts_arr) if ts in self.hover_ts_arr]
        gyro_y_hover = [self.sensors_combined_dict["gyro_rad[1]"][i] for i, ts in enumerate(self.hover_ts_arr) if ts in self.hover_ts_arr]
        gyro_z_hover = [self.sensors_combined_dict["gyro_rad[2]"][i] for i, ts in enumerate(self.hover_ts_arr) if ts in self.hover_ts_arr]
                
        for data in accel_x_hover: 
            if data > 20: 
                accel_noisedata_count[0] +=1 
        for data in accel_y_hover:
            if data > 20:
                accel_noisedata_count[1] += 1
        for data in accel_z_hover: 
            if data > 20:
                accel_noisedata_count[2] += 1

        for data in gyro_x_hover: 
            if data > 20: 
                gyro_noisedata_count[0] +=1 
        for data in gyro_y_hover:
            if data > 20:
                gyro_noisedata_count[1] += 1
        for data in gyro_z_hover: 
            if data > 20:
                gyro_noisedata_count[2] += 1

        return accel_noisedata_count, gyro_noisedata_count


    def check_accel_noisedata(self, accel_noisedata_count):

        if accel_noisedata_count[0] > 0:
            self.accelgyro_noise_status["accel_x_raw_data"] = "BAD"
        else:
            self.accelgyro_noise_status["accel_x_raw_data"] = "good" 
        
        if accel_noisedata_count[1] > 0:
            self.accelgyro_noise_status["accel_y_raw_data"] = "BAD"
        else:
            self.accelgyro_noise_status["accel_y_raw_data"] = "good"

        if accel_noisedata_count[2] > 0:
            self.accelgyro_noise_status["accel_z_raw_data"] = "BAD"
        else:
            self.accelgyro_noise_status["accel_z_raw_data"] = "good"

    def check_gyro_noisedata(self, gyro_noisedata_count): 

        if gyro_noisedata_count[0] > 0:
            self.accelgyro_noise_status["gyro_x_raw_data"] = "BAD"
        else:
            self.accelgyro_noise_status["gyro_x_raw_data"] = "good" 
        
        if gyro_noisedata_count[1] > 0:
            self.accelgyro_noise_status["gyro_y_raw_data"] = "BAD"
        else:
            self.accelgyro_noise_status["gyro_y_raw_data"] = "good"

        if gyro_noisedata_count[2] > 0:
            self.accelgyro_noise_status["gyro_z_raw_data"] = "BAD"
        else:
            self.accelgyro_noise_status["gyro_z_raw_data"] = "good"

    def check_noise_acc_gyro(self): 
        accel_noisedata_count, gyro_noisedata_count = self.check_raw_accel_gyro_data()
        
        self.check_accel_noisedata(accel_noisedata_count)
        self.check_gyro_noisedata(gyro_noisedata_count)

        return self.accelgyro_noise_status
    