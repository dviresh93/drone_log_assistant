import numpy as np 
class SensorStatus: 
    def __init__(self, *args, **kwargs):
        self.ards = args
        self.sensors_combined_dict = kwargs.get('sensor_data')
        self.hover_ts_arr = kwargs.get('hover_ts')
        self.fastforward_ts_arr = kwargs.get('fastforward_ts')
        
        # TODO: get these thresholds from a json or some other txt file 
        self.accel_noise_hover_threshold = kwargs.get("accel_noise_hover_threshold")
        self.gyro_noise_hover_threshold = kwargs.get("gyro_noise_hover_threshold")
        self.accel_noise_fastforward_threshold = kwargs.get("accel_noise_fastforward_threshold")
        self.gyro_noise_fastforward_threshold = kwargs.get("gyro_noise_fastforward_threshold")
        
        self.accelgyro_noise_status = {}
    
    def check_raw_accel_data_fastforward(self): 
        accel_noisedata_count = [0,0,0]
        gyro_noisedata_count = [0,0,0]
        
        accel_x_noise_fastforward = [self.sensors_combined_dict["accelerometer_m_s2[0]"][i] for i, ts in enumerate(self.fastforward_ts_arr) if ts in self.fastforward_ts_arr]
        accel_y_noise_fastforward = [self.sensors_combined_dict["accelerometer_m_s2[1]"][i] for i, ts in enumerate(self.fastforward_ts_arr) if ts in self.fastforward_ts_arr]
        accel_z_noise_fastforward = [self.sensors_combined_dict["accelerometer_m_s2[2]"][i] for i, ts in enumerate(self.fastforward_ts_arr) if ts in self.fastforward_ts_arr]
                
        for data in accel_x_noise_fastforward: 
            if data > self.accel_noise_fastforward_threshold: 
                accel_noisedata_count[0] +=1 
        for data in accel_y_noise_fastforward:
            if data > self.accel_noise_fastforward_threshold:
                accel_noisedata_count[1] += 1
        for data in accel_z_noise_fastforward: 
            if data > self.accel_noise_fastforward_threshold:
                accel_noisedata_count[2] += 1

        return accel_noisedata_count, gyro_noisedata_count

    def check_raw_accel_gyro_data_hover(self):
        accel_noisedata_count = [0,0,0]
        gyro_noisedata_count = [0,0,0]
        
        accel_x_hover = [self.sensors_combined_dict["accelerometer_m_s2[0]"][i] for i, ts in enumerate(self.hover_ts_arr) if ts in self.hover_ts_arr]
        accel_y_hover = [self.sensors_combined_dict["accelerometer_m_s2[1]"][i] for i, ts in enumerate(self.hover_ts_arr) if ts in self.hover_ts_arr]
        accel_z_hover = [self.sensors_combined_dict["accelerometer_m_s2[2]"][i] for i, ts in enumerate(self.hover_ts_arr) if ts in self.hover_ts_arr]

        gyro_x_hover = [self.sensors_combined_dict["gyro_rad[0]"][i] for i, ts in enumerate(self.hover_ts_arr) if ts in self.hover_ts_arr]
        gyro_y_hover = [self.sensors_combined_dict["gyro_rad[1]"][i] for i, ts in enumerate(self.hover_ts_arr) if ts in self.hover_ts_arr]
        gyro_z_hover = [self.sensors_combined_dict["gyro_rad[2]"][i] for i, ts in enumerate(self.hover_ts_arr) if ts in self.hover_ts_arr]
                
        for data in accel_x_hover: 
            if data > self.accel_noise_hover_threshold: 
                accel_noisedata_count[0] +=1 
        for data in accel_y_hover:
            if data > self.accel_noise_hover_threshold:
                accel_noisedata_count[1] += 1
        for data in accel_z_hover: 
            if data > self.accel_noise_hover_threshold:
                accel_noisedata_count[2] += 1

        for data in gyro_x_hover: 
            if data > self.gyro_noise_hover_threshold: 
                gyro_noisedata_count[0] +=1 
        for data in gyro_y_hover:
            if data > self.gyro_noise_hover_threshold:
                gyro_noisedata_count[1] += 1
        for data in gyro_z_hover: 
            if data > self.gyro_noise_hover_threshold:
                gyro_noisedata_count[2] += 1

        return accel_noisedata_count, gyro_noisedata_count


    def check_accel_noisedata(self, accel_noisedata_count, motion_state):
        if motion_state == "hover": 
            if accel_noisedata_count[0] > 0:
                self.accelgyro_noise_status["accel_x_noise_hover_OK"] = False
            else:
                self.accelgyro_noise_status["accel_x_noise_hover_OK"] = True 
            
            if accel_noisedata_count[1] > 0:
                self.accelgyro_noise_status["accel_y_noise_hover_OK"] = False
            else:
                self.accelgyro_noise_status["accel_y_noise_hover_OK"] = True

            if accel_noisedata_count[2] > 0:
                self.accelgyro_noise_status["accel_z_noise_hover_OK"] = False
            else:
                self.accelgyro_noise_status["accel_z_noise_hover_OK"] = True

        elif motion_state == "FastForward":
            if accel_noisedata_count[0] > 0:
                self.accelgyro_noise_status["accel_x_noise_fastforward_OK"] = False
            else:
                self.accelgyro_noise_status["accel_x_noise_fastforward_OK"] = True 
            
            if accel_noisedata_count[1] > 0:
                self.accelgyro_noise_status["accel_y_noise_fastforward_OK"] = False
            else:
                self.accelgyro_noise_status["accel_y_noise_fastforward_OK"] = True

            if accel_noisedata_count[2] > 0:
                self.accelgyro_noise_status["accel_z_noise_fastforward_OK"] = False
            else:
                self.accelgyro_noise_status["accel_z_noise_fastforward_OK"] = True


    def check_gyro_noisedata(self, gyro_noisedata_count, motion_state): 
        if motion_state == "hover": 
            if gyro_noisedata_count[0] > 0:
                self.accelgyro_noise_status["gyro_x_noise_hover_OK"] = False
            else:
                self.accelgyro_noise_status["gyro_x_noise_hover_OK"] = True 
            
            if gyro_noisedata_count[1] > 0:
                self.accelgyro_noise_status["gyro_y_noise_hover_OK"] = False
            else:
                self.accelgyro_noise_status["gyro_y_noise_hover_OK"] = True

            if gyro_noisedata_count[2] > 0:
                self.accelgyro_noise_status["gyro_z_noise_hover_OK"] = False
            else:
                self.accelgyro_noise_status["gyro_z_noise_hover_OK"] = True

    def check_accel_gyro_noise_hover(self):          
        accel_noisedata_hover_count, gyro_noisedata_hover_count = self.check_raw_accel_gyro_data_hover()
        
        
        self.check_accel_noisedata(accel_noisedata_hover_count, "hover")
        self.check_gyro_noisedata(gyro_noisedata_hover_count, "hover")

        return self.accelgyro_noise_status
    
    def check_accel_noise_fastforward(self):
        accel_noisedata_fastforward_count= self.check_raw_accel_data_fastforward()

        self.check_accel_noisedata(accel_noisedata_fastforward_count, "fastforward")

        return self.accelgyro_noise_status