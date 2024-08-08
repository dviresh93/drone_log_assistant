import numpy as np

class GetVehicleMotionStateTS: 
    def __init__(self,*args, **kwargs):
        self.vehicle_local_position = kwargs.get('vehicle_local_position')
        self.vehicle_land_detected = kwargs.get('vehicle_land_detected')
        self.manual_control_setpoint = kwargs.get('manual_control_setpoint')
        self.ulog_config = kwargs.get('ulog_config')

    def get_motion_ts(self): 
        #TODO: see if you can come up with a better solution
        # issue i have here is, every time it is not landed, and veocity is not 0, I get a ts
        # but this needs to be a more timewindow bases approach, where I need sections of ts where  
        # it is hovering for atleast 5 sec 
        # Get timestamps where the vehicle is not landed
        vehicle_not_landed_ts = self.vehicle_land_detected['timestamp'][self.vehicle_land_detected['landed'] == 0] / 1_000_000

        # Get vehicle local position timestamps
        tmp_vehicle_ts = np.array(self.vehicle_local_position['timestamp'])
        
        # Find closest timestamps
        vehicle_not_landed_indexes = self.find_closest_timestamps_indexes(tmp_vehicle_ts, vehicle_not_landed_ts, "vehicle motion ts")

        # Get thresholds
        hover_vel_min, hover_vel_max = self.ulog_config.get_threshold("hover_flight_vel")
        hover_alt_max = self.ulog_config.get_threshold("hover_flight_min_alt")

        # Create boolean masks for velocity and altitude conditions
        hover_vx_mask = (hover_vel_min < self.vehicle_local_position['vx']) & (self.vehicle_local_position['vx'] < hover_vel_max)
        hover_vy_mask = (hover_vel_min < self.vehicle_local_position['vy']) & (self.vehicle_local_position['vy'] < hover_vel_max)
        hover_vz_mask = (hover_vel_min < self.vehicle_local_position['vz']) & (self.vehicle_local_position['vz'] < hover_vel_max)
        hover_z_mask = self.vehicle_local_position['z'] < hover_alt_max
        # Combine all conditions
        hover_mask = hover_vx_mask & hover_vy_mask & hover_vz_mask & hover_z_mask
        # Apply mask to get hover timestamps
        hover_indexes = np.array(vehicle_not_landed_indexes)[hover_mask[vehicle_not_landed_indexes]]
        zero_vel_ts = self.vehicle_local_position['timestamp'][hover_indexes] / 1_000_000.0
            

        motion_vx_mask = (hover_vel_min > self.vehicle_local_position['vx'].any()) or (self.vehicle_local_position['vx'].any() > hover_vel_max)
        motion_vy_mask = (hover_vel_min > self.vehicle_local_position['vy'].any()) or (self.vehicle_local_position['vy'].any() > hover_vel_max)
        motion_vz_mask = (hover_vel_min > self.vehicle_local_position['vz'].any()) or (self.vehicle_local_position['vz'].any() > hover_vel_max)
        motion_z_mask = self.vehicle_local_position['z'] < hover_alt_max

        motion_mask = motion_vx_mask & motion_vy_mask & motion_vz_mask & motion_z_mask

        # Apply mask to get hover timestamps
        motion_indexes = np.array(vehicle_not_landed_indexes)[motion_mask[vehicle_not_landed_indexes]]
        non_zero_vel_ts = self.vehicle_local_position['timestamp'][motion_indexes] / 1_000_000.0 
            
        return zero_vel_ts.tolist(), non_zero_vel_ts.tolist()

    def get_fast_forward_flight_ts(self):
        # Get timestamps where the vehicle is not landed
        vehicle_not_landed_ts = self.vehicle_land_detected['timestamp'][self.vehicle_land_detected['landed'] == 0] / 1_000_000

        # Get vehicle local position timestamps
        tmp_vehicle_ts = np.array(self.vehicle_local_position['timestamp'])
        
        # Find closest timestamps
        vehicle_not_landed_indexes = self.find_closest_timestamps_indexes(tmp_vehicle_ts, vehicle_not_landed_ts, "vehicle motion ts")

        # Get thresholds
        fastfwd_vel_min, fastfwd_vel_max = self.ulog_config.get_threshold("fastfwd_flight_vel")
        hover_alt_max = self.ulog_config.get_threshold("hover_flight_min_alt")

        # Create boolean masks for velocity and altitude conditions
        vx_mask = (self.vehicle_local_position['vx'] < fastfwd_vel_min) | (self.vehicle_local_position['vx'] > fastfwd_vel_max)
        vy_mask = (self.vehicle_local_position['vy'] < fastfwd_vel_min) | (self.vehicle_local_position['vy'] > fastfwd_vel_max)
        vz_mask = (self.vehicle_local_position['vz'] < fastfwd_vel_min) | (self.vehicle_local_position['vz'] > fastfwd_vel_max)
        z_mask = self.vehicle_local_position['z'] < hover_alt_max

        # Combine all conditions
        fastforward_mask = (vx_mask | vy_mask | vz_mask) & z_mask

        # Apply mask to get fast forward timestamps
        fastforward_indexes = np.array(vehicle_not_landed_indexes)[fastforward_mask[vehicle_not_landed_indexes]]
        fastforward_ts = self.vehicle_local_position['timestamp'][fastforward_indexes] / 1_000_000.0

        return np.round(fastforward_ts, 1).tolist()

    def find_closest_timestamps_indexes(self, target_timestamps, reference_timestamps_in_sec, component):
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