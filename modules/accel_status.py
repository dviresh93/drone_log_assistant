import numpy as np 
class AccelStatus: 
    def __init__(self, *args, **kwargs):
        self.ards = args
        self.sensors_combined_dict = kwargs.get('sensor_data')
        self.hover_ts_arr = kwargs.get('hover_ts')
        self.accgyro_status_dict = {}
    
    def get_fast_forward_flight(self): 
        return fast_forward_flight_ts_arr

    def check_raw_accel_data(self):
        accel_noisedata_count = [0,0,0]


        # accel noise should be less than 20 m/sec^2 in hover
        acc_x_arr = self.sensors_combined_dict["accelerometer_m_s2[0]"]
        acc_y_arr = self.sensors_combined_dict["accelerometer_m_s2[1]"]
        acc_z_arr = self.sensors_combined_dict["accelerometer_m_s2[2]"]

        accel_x_hover = [self.sensors_combined_dict["accelerometer_m_s2[0]"][i] for i, ts in enumerate(self.hover_ts_arr) if ts in self.hover_ts_arr]
        accel_y_hover = [self.sensors_combined_dict["accelerometer_m_s2[1]"][i] for i, ts in enumerate(self.hover_ts_arr) if ts in self.hover_ts_arr]
        accel_z_hover = [self.sensors_combined_dict["accelerometer_m_s2[2]"][i] for i, ts in enumerate(self.hover_ts_arr) if ts in self.hover_ts_arr]
                
        for data in accel_x_hover: 
            if data > 20: 
                accel_noisedata_count[0] +=1 

        for data in accel_y_hover:
            if data > 20:
                accel_noisedata_count[1] += 1
        
        for data in accel_z_hover: 
            if data > 20:
                accel_noisedata_count[2] += 1

        return accel_noisedata_count

    def check_raw_gyro_data(self): 
        gyro_x_arr = self.sensor_combined_dict["gyro_rad[0]"]
        gyro_y_arr = self.sensor_combined_dict["gyro_rad[1]"]
        gyro_z_arr = self.sensor_combined_dict["gyro_rad[2]"]

    def accel_ok(self): 
        accel_noisedata_count = self.check_raw_accel_data()
        
        if accel_noisedata_count[0] > 0:
            self.accgyro_status_dict["accel_x_raw_data"] = "BAD"
        else:
            self.accgyro_status_dict["accel_x_raw_data"] = "good" 
        
        if accel_noisedata_count[1] > 0:
            self.accgyro_status_dict["accel_y_raw_data"] = "BAD"
        else:
            self.accgyro_status_dict["accel_y_raw_data"] = "good"

        if accel_noisedata_count[2] > 0:
            self.accgyro_status_dict["accel_z_raw_data"] = "BAD"
        else:
            self.accgyro_status_dict["accel_z_raw_data"] = "good"

        return self.accgyro_status_dict

    def get_crash_timestamp(self): 
        pass