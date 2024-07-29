import bisect

class GetVehicleMotionStateTS: 
    def __init__(self,*args, **kwargs):
        self.vehicle_local_position = kwargs.get('vehicle_local_position')
        self.vehicle_land_detected = kwargs.get('vehicle_land_detected')
        self.manual_control_setpoint = kwargs.get('manual_control_setpoint')
        self.ulog_config = kwargs.get('ulog_config')

    def get_hover_ts(self): 
        #TODO: see if you can come up with a better solution
        # issue i have here is, every time it is not landed, and veocity is not 0, I get a ts
        # but this needs to be a more timewindow bases approach, where I need sections of ts where  
        # it is hovering for atleast 5 sec 
        hover_ts_arr = []
        zero_vel_ts = []
        notlanded_ts = []
        
        vehicle_not_landed_ts=[]
        vehicle_not_landed_indexes=[]
        
        # get ts from vechicle_land_detected topic - where the vehicle is landed
        for index, value in enumerate(self.vehicle_land_detected['timestamp']): 
            if self.vehicle_land_detected['landed'][index] == 0: 
                vehicle_not_landed_ts.append(value/1000000)
        
        # get vehicle local position ts, closest to vehicle_land_detected = where its landed 
        tmp_vehicle_ts = []
        for i in self.vehicle_local_position['timestamp']: 
            tmp_vehicle_ts.append(i)        
        vehicle_not_landed_indexes = self.find_closest_timestamps_indexes(tmp_vehicle_ts, vehicle_not_landed_ts, "vehicle motion ts")
        
        # filtering the sections with 0 velocities 
        for index in vehicle_not_landed_indexes:
            if ((self.ulog_config.get_threshold("hover_flight_vel")[0] < self.vehicle_local_position['vx'][index] < self.ulog_config.get_threshold("hover_flight_vel")[1] and 
                self.ulog_config.get_threshold("hover_flight_vel")[0] < self.vehicle_local_position['vy'][index] < self.ulog_config.get_threshold("hover_flight_vel")[1] and 
                self.ulog_config.get_threshold("hover_flight_vel")[0] < self.vehicle_local_position['vz'][index] < self.ulog_config.get_threshold("hover_flight_vel")[1]) and 
                self.vehicle_local_position['z'][index] < self.ulog_config.get_threshold("hover_flight_min_alt")):
                ts_in_sec = self.vehicle_local_position['timestamp'][index]/1_000_000.0
                rounded_ts =  round(ts_in_sec, 1)
                zero_vel_ts.append(ts_in_sec)   
        return zero_vel_ts
    
    def get_fast_forward_flight_ts(self):
        fastforward_ts_arr = []
        vehicle_not_landed_ts=[]

        # get ts from vechicle_land_detected topic - where the vehicle is landed
        for index, value in enumerate(self.vehicle_land_detected['timestamp']): 
            if self.vehicle_land_detected['landed'][index] == 0: 
                vehicle_not_landed_ts.append(value/1000000)
        
        # get vehicle local position ts, closest to vehicle_land_detected = where its landed 
        tmp_vehicle_ts = []
        for i in self.vehicle_local_position['timestamp']: 
            tmp_vehicle_ts.append(i)
                    
        vehicle_not_landed_indexes = self.find_closest_timestamps_indexes(tmp_vehicle_ts, vehicle_not_landed_ts, "vehicle motion ts")

        # filtering the sections with 0 velocities 
        for index in vehicle_not_landed_indexes:
            if ((self.vehicle_local_position['vx'][index] < self.ulog_config.get_threshold("fastfwd_flight_vel")[0] or self.vehicle_local_position['vx'][index] > self.ulog_config.get_threshold("fastfwd_flight_vel")[1]) or
                (self.vehicle_local_position['vy'][index] < self.ulog_config.get_threshold("fastfwd_flight_vel")[0] or self.vehicle_local_position['vy'][index] > self.ulog_config.get_threshold("fastfwd_flight_vel")[1]) or 
                (self.vehicle_local_position['vz'][index] < self.ulog_config.get_threshold("fastfwd_flight_vel")[0] or self.vehicle_local_position['vz'][index] > self.ulog_config.get_threshold("fastfwd_flight_vel")[1]) and
                self.vehicle_local_position['z'][index] < self.ulog_config.get_threshold("hover_flight_min_alt")):
            
                ts_in_sec = self.vehicle_local_position['timestamp'][index]/1_000_000.0
                rounded_ts =  round(ts_in_sec, 1)
                fastforward_ts_arr.append(rounded_ts)
        return fastforward_ts_arr

    def find_closest_timestamps_indexes(self, target_timestamps, reference_timestamps_in_sec, component):
        """
        Finds the indexes of the closest timestamps in 'reference_timestamps' for each timestamp in 'target_timestamps'.

        Args:
            reference_timestamps (list): List of timestamps to search within (in microseconds).
            target_timestamps_in_sec (list): List of target timestamps to find the closest matches for (in seconds).

        Returns:
            list: List of indexes of the closest timestamps in 'reference_timestamps' for each timestamp in 'target_timestamps'.
        """
        target_timestamps_in_sec=[]
        
        # Convert reference timestamps to seconds
        target_timestamps_in_sec = [ts / 1000000 for ts in target_timestamps]

        closest_timestamps_index = []
        for target in reference_timestamps_in_sec:
            min_diff = float('inf')
            min_index = -1
            for i, ref in enumerate(target_timestamps_in_sec):
                diff = abs(ref - target)
                if diff < min_diff:
                    min_diff = diff
                    min_index = i
            closest_timestamps_index.append(min_index)

        # Remove duplicates while preserving order
        seen = set()
        unique_closest_timestamps_index = []
        for index in closest_timestamps_index:
            if index not in seen:
                unique_closest_timestamps_index.append(index)
                seen.add(index)
        return unique_closest_timestamps_index