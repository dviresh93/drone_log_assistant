import numpy as np

class GetVehicleMotionStateTS: 
    def __init__(self,*args, **kwargs):
        self.vehicle_local_position = kwargs.get('vehicle_local_position')
        self.vehicle_land_detected = kwargs.get('vehicle_land_detected')
        self.manual_control_setpoint = kwargs.get('manual_control_setpoint')
        self.ulog_config = kwargs.get('ulog_config')

    def get_motion_ts(self): 
        """
        Retrieves timestamps of the vehicle's motion state.

        This function identifies:
        1. Zero Velocity Timestamps: When the vehicle is not landed and hovering.
        2. Non-Zero Velocity Timestamps: When the vehicle is not landed and in motion.

        Returns:
            tuple: Lists of zero velocity timestamps, non-zero velocity timestamps, 
            fastforward timestamps, and vehicle not landed indexes.
        """
        vehicle_not_landed_ts = self.vehicle_land_detected['timestamp'][self.vehicle_land_detected['landed'] == 0] / 1_000_000
        # Get vehicle local position timestamps
        tmp_vehicle_ts = np.array(self.vehicle_local_position['timestamp'])
        
        # Find closest timestamps
        vehicle_not_landed_indexes = np.array(self.find_closest_timestamps_indexes(tmp_vehicle_ts, vehicle_not_landed_ts))
        if len(vehicle_not_landed_indexes) == 0:  # if the vehicle is always landed, never took off
            return [], [], [], []

        # Get thresholds
        hover_vel_min, hover_vel_max = self.ulog_config.get_threshold("hover_flight_vel")
        hover_alt_max = self.ulog_config.get_threshold("hover_flight_min_alt")
        fastfwd_vel_min, fastfwd_vel_max = self.ulog_config.get_threshold("fastfwd_flight_vel")

        # Create boolean masks for velocity and altitude conditions
        hover_vx_mask = (self.vehicle_local_position['vx'] >= hover_vel_min) & (self.vehicle_local_position['vx'] <= hover_vel_max) 
        hover_vy_mask = (self.vehicle_local_position['vy'] >= hover_vel_min) & (self.vehicle_local_position['vy'] <= hover_vel_max)
        hover_vz_mask = (self.vehicle_local_position['vz'] >= hover_vel_min) & (self.vehicle_local_position['vz'] <= hover_vel_max)
        hover_z_mask = np.abs(self.vehicle_local_position['z']) > hover_alt_max  # because z is -ve
        # Motion mask checks if velocity is outside hover range
        motion_vx_mask = (self.vehicle_local_position['vx'] < hover_vel_min) | (self.vehicle_local_position['vx'] > hover_vel_max)
        motion_vy_mask = (self.vehicle_local_position['vy'] < hover_vel_min) | (self.vehicle_local_position['vy'] > hover_vel_max)
        motion_vz_mask = (self.vehicle_local_position['vz'] < hover_vel_min) | (self.vehicle_local_position['vz'] > hover_vel_max)
        motion_z_mask = np.abs(self.vehicle_local_position['z']) > hover_alt_max

        # Fast forward mask checks if velocity is outside fast forward range
        fastforward_motion_vx_mask = (self.vehicle_local_position['vx'] < fastfwd_vel_min) | (self.vehicle_local_position['vx'] > fastfwd_vel_max)
        fastforward_motion_vy_mask = (self.vehicle_local_position['vy'] < fastfwd_vel_min) | (self.vehicle_local_position['vy'] > fastfwd_vel_max)
        fastforward_motion_vz_mask = (self.vehicle_local_position['vz'] < fastfwd_vel_min) | (self.vehicle_local_position['vz'] > fastfwd_vel_max)
        fastforward_motion_z_mask = np.abs(self.vehicle_local_position['z']) > hover_alt_max

        # Combine all conditions
        hover_mask = hover_vx_mask & hover_vy_mask & hover_vz_mask & hover_z_mask
        motion_mask = motion_vx_mask | motion_vy_mask | motion_vz_mask  # Changed to OR operation
        fastforward_motion_mask = fastforward_motion_vx_mask | fastforward_motion_vy_mask | fastforward_motion_vz_mask  # Changed to OR operation

        # Apply masks to get timestamps
        hover_indexes = np.array(vehicle_not_landed_indexes)[hover_mask[vehicle_not_landed_indexes]]
        hover_ts = self.vehicle_local_position['timestamp'][hover_indexes] / 1_000_000.0
        motion_indexes = np.array(vehicle_not_landed_indexes)[motion_mask[vehicle_not_landed_indexes]]
        non_zero_vel_ts = self.vehicle_local_position['timestamp'][motion_indexes] / 1_000_000.0 

        fastforward_motion_indexes = np.array(vehicle_not_landed_indexes)[fastforward_motion_mask[vehicle_not_landed_indexes]]
        fastforward_non_zero_vel_ts = self.vehicle_local_position['timestamp'][fastforward_motion_indexes] / 1_000_000.0 
        
        return (hover_ts.tolist(), 
                non_zero_vel_ts.tolist(), 
                fastforward_non_zero_vel_ts.tolist(), 
                vehicle_not_landed_indexes.tolist())

    def find_closest_timestamps_indexes(self, target_timestamps, reference_timestamps_in_sec):
        """
        Finds the indexes of the closest timestamps in 'reference_timestamps' for each timestamp in 'target_timestamps'.

        Args:
            reference_timestamps (list): List of timestamps to search within (in microseconds).
            target_timestamps_in_sec (list): List of target timestamps to find the closest matches for (in seconds).

        Returns:
            list: List of indexes of the closest timestamps in 'reference_timestamps' for each timestamp in 'target_timestamps'.
        """
        target_timestamps_in_sec = [ts / 1000000 for ts in target_timestamps]
        
        sorted_target = sorted(enumerate(target_timestamps_in_sec), key=lambda x: x[1])
        closest_timestamps_index = []
        seen = set()

        for ref in reference_timestamps_in_sec:
            left = 0
            right = len(sorted_target) - 1

            while left <= right:
                mid = (left + right) // 2
                if sorted_target[mid][1] == ref:
                    closest_index = sorted_target[mid][0]
                    break
                elif sorted_target[mid][1] < ref:
                    left = mid + 1
                else:
                    right = mid - 1
            else:
                if left == 0:
                    closest_index = sorted_target[0][0]
                elif left == len(sorted_target):
                    closest_index = sorted_target[-1][0]
                else:
                    before = sorted_target[left - 1][1]
                    after = sorted_target[left][1]
                    closest_index = sorted_target[left - 1][0] if ref - before < after - ref else sorted_target[left][0]

            if closest_index not in seen:
                closest_timestamps_index.append(closest_index)
                seen.add(closest_index)

        return closest_timestamps_index
    
    def get_ts_windows(self, base_log_parser_module, motion_type):
        """
        Groups timestamps into windows/intervals based on time differences between consecutive timestamps.
        
        Args:
            base_log_parser_module: Module containing different types of motion timestamps
            motion_type: String indicating the type of motion ("hover", "movement", or "fastforward")
        
        Returns:
            list: List of timestamp intervals [start_time, end_time]
        """
        timestamps = []
        diff_thr = 3  # Threshold for time difference (in seconds) between consecutive timestamps

        start_idx = 0  # Index to track start of current window
        end_idx = 0    # Index to track end of current window
        interval = []   # List to store all time windows
        timestamps = [] # List to store relevant timestamps based on motion type

        # Select appropriate timestamps based on motion type
        if motion_type == "hover": 
            timestamps = base_log_parser_module.hover_ts
        elif motion_type == "movement":
            timestamps = base_log_parser_module.vehicle_motion_ts
        elif motion_type == "fastforward":
            timestamps = base_log_parser_module.fastforward_ts

        # Process timestamps using sliding window approach
        while(end_idx < len(timestamps)-1):
            ts_interval = []
            ts_interval.append(round(timestamps[start_idx], 2))  # Add start time of current window

            # Keep extending the window until time difference exceeds threshold
            diff = 0
            while diff < diff_thr and end_idx < len(timestamps)-1: 
                end_idx += 1
                # Calculate time difference between consecutive timestamps
                diff = timestamps[end_idx] - timestamps[end_idx-1]
                
            ts_interval.append(round(timestamps[end_idx-1], 2))  # Add end time of current window
            start_idx = end_idx  # Move start index to current end for next window
            interval.append(ts_interval)  # Add the complete interval to list
            
        return interval