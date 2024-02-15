class AccelStatus: 
    def __init__(self, *args, **kwargs):
        self.ards = args
        self.sensors_combined_dict = kwargs.get('data')
        self.accgyro_status_dict = {}
    def check_raw_accel_data(self):
        # accel noise should be less than 20 m/sec^2 in hover
        acc_x_arr = self.sensors_combined_dict["accelerometer_m_s2[0]"]
        acc_y_arr = self.sensors_combined_dict["accelerometer_m_s2[1]"]
        acc_z_arr = self.sensors_combined_dict["accelerometer_m_s2[2]"]

        for data in acc_x_arr: 
            if data < 20:
                #TODO: compare in the sections where it is hovering  
                return True
            else:
                return False  

    def check_raw_gyro_data(self): 
        gyro_x_arr = self.sensor_combined_dict["gyro_rad[0]"]
        gyro_y_arr = self.sensor_combined_dict["gyro_rad[1]"]
        gyro_z_arr = self.sensor_combined_dict["gyro_rad[2]"]

    def accel_ok(self): 
        self.accgyro_status_dict["accel within threshold"] = self.check_raw_accel_data()
        # self.accgyro_status_dict["gyro within threshold"] = self.check_raw_gyro_data()   
        
        # check accel clipping 
        # check accels fast forward flight, its should be < 150m/sec^2

        return self.accgyro_status_dict

    def get_crash_timestamp(self): 
        pass