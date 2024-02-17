import numpy as np 
class AccelStatus: 
    def __init__(self, *args, **kwargs):
        self.ards = args
        self.sensors_combined_dict = kwargs.get('sensor_data')
        self.vehicle_local_position = kwargs.get('vehicle_local_position')
        self.vehicle_land_detected = kwargs.get('vehicle_land_detected')
        self.accgyro_status_dict = {}
    

    def get_hover_section(self): 
        #TODO: see if you can come up with a better solution
        # issue i have here is, every time it is not landed, and veocity is not 0, I get a ts
        # but this needs to be a more timewindow bases approach, where I need sections of ts where  
        # it is hovering for atleast 5 sec 
        # all of this needs to go to a utility class aswell
        hover_timestamp_arr = []
        zero_vel_ts = []
        notlanded_ts = []
        # filtering the sections with 0 velocities 
        for index in range(len(self.vehicle_local_position['vx'])):
            if (-0.2 < self.vehicle_local_position['vx'][index] < 0.2 and 
                -0.2 < self.vehicle_local_position['vy'][index] < 0.2 and 
                -0.2 < self.vehicle_local_position['vz'][index] < 0.2):
                
                ts_in_sec = self.vehicle_local_position['timestamp'][index]/1_000_000.0
                rounded_ts =  round(ts_in_sec, 1)
                zero_vel_ts.append(rounded_ts)

        for index, ts in enumerate(self.vehicle_land_detected["timestamp"]):
            if self.vehicle_land_detected["landed"][index] == 0:
                ts_in_sec = ts/1_000_000.0
                rounded_ts = round(ts_in_sec, 1)
                notlanded_ts.append(rounded_ts)

        notlanded_ts_set = set(notlanded_ts)  # Convert list to set for faster lookup
        hover_timestamp_arr = [ts for ts in zero_vel_ts if ts in notlanded_ts_set]

        return hover_timestamp_arr
    
    def get_fast_forward_flight(self): 
        return fast_forward_flight_ts_arr

    def check_raw_accel_data(self):
        accel_check = [0,0,0]

        # accel noise should be less than 20 m/sec^2 in hover
        acc_x_arr = self.sensors_combined_dict["accelerometer_m_s2[0]"]
        acc_y_arr = self.sensors_combined_dict["accelerometer_m_s2[1]"]
        acc_z_arr = self.sensors_combined_dict["accelerometer_m_s2[2]"]
        hover_timestamps = self.get_hover_section()
        
        accel_x_hover = [self.sensors_combined_dict["accelerometer_m_s2[0]"][i] for i, ts in enumerate(hover_timestamps) if ts in hover_timestamps]
        accel_y_hover = [self.sensors_combined_dict["accelerometer_m_s2[1]"][i] for i, ts in enumerate(hover_timestamps) if ts in hover_timestamps]
        accel_z_hover = [self.sensors_combined_dict["accelerometer_m_s2[2]"][i] for i, ts in enumerate(hover_timestamps) if ts in hover_timestamps]
        
        # # Open a file to write
        # with open('hover_ts.txt', 'w') as file:
        #     for ts in hover_timestamps: 
        #         ts = ts / 1_000_000.0
        #         file.write(str(ts) + "\n")
                
        for data in accel_x_hover: 
            if data > 20: 
                accel_check[0] = 1

        for data in accel_y_hover:
            if data > 20:
                accel_check[1] = 1
        
        for data in accel_z_hover: 
            if data > 20:
                accel_check[2] = 1

        return accel_check, accel_x_hover, accel_y_hover, accel_z_hover

    def check_raw_gyro_data(self): 
        gyro_x_arr = self.sensor_combined_dict["gyro_rad[0]"]
        gyro_y_arr = self.sensor_combined_dict["gyro_rad[1]"]
        gyro_z_arr = self.sensor_combined_dict["gyro_rad[2]"]

    def accel_ok(self): 
        self.get_hover_section()
        
        accel_status, accel_x_hover, accel_y_hover, accel_z_hover = self.check_raw_accel_data()
        
        if accel_status[0]  == 1:
            self.accgyro_status_dict["accel_x_raw_data"] = "BAD"
        else:
            self.accgyro_status_dict["accel_x_raw_data"] = "good"
        
        if accel_status[1]  == 1:
            self.accgyro_status_dict["accel_y_raw_data"] = "BAD"
        else:
            self.accgyro_status_dict["accel_y_raw_data"] = "good"

        if accel_status[2]  == 1:
            self.accgyro_status_dict["accel_z_raw_data"] = "BAD"
        else:
            self.accgyro_status_dict["accel_z_raw_data"] = "good"

        # self.accgyro_status_dict['accel_x_hover'] = accel_x_hover
        # self.accgyro_status_dict['accel_y_hover'] = accel_y_hover
        # self.accgyro_status_dict['accel_z_hover'] = accel_z_hover

        
        # self.accgyro_status_dict["gyro within threshold"] = self.check_raw_gyro_data()   
        
        # check accel clipping 
        # check accels fast forward flight, its should be < 150m/sec^2

        return self.accgyro_status_dict

    def get_crash_timestamp(self): 
        pass