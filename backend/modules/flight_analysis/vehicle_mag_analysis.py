import numpy as np

class VehicleMagAnalysis:
    def __init__(self, base_module_class):
        self.base_module_class = base_module_class
        self.ulog_config = None 
        self.vehicle_motion_state_instance = None 
        self.process_log_review_result = None 
        
        self.sensors_combined_dict = None 
        self.senors_mag = None 
        self.actuator_controls = None  
        self.log_output = None 

        self.sensors_combined_dict = None 
        self.senors_mag = None 
        self.actuator_controls = None  
        
        # Define threshold for acceleration spikes (2.5g = 24.525 m/s²)
        self.accel_threshold = 24.525
    
    def _load_req_data(self): 
        self.ulog_config = self.base_module_class.ulog_config
        self.vehicle_motion_state_instance = self.base_module_class.vehicle_motion_state_instance
        self.process_log_review_result = self.base_module_class.process_log_review_result
        
        
        self.log_output = self.base_module_class.log_output
        
        self.sensor_combined = self.base_module_class.ulog_dict["sensor_combined"]
        self.vehicle_magnetometer = self.base_module_class.ulog_dict["vehicle_magnetometer"]
        self.actuator_controls = self.base_module_class.ulog_dict["actuator_controls_0"]
        
    
    def _analyze_mag_thrust_corr(self): 
        """ This will analyze the correlation between magnetic norm & thrust: any correlation, indicates mag issues """
        
        # Initialize outputs and working arrays
        mag_thrust_corr_listdict = []
        tmp_ts_arr = []
        for ts in self.actuator_controls["timestamp"]:
            tmp_ts_arr.append(round(ts/1000000,2))

        # Find closest magnetometer readings to our thrust timestamps
        closest_vehicle_mag_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(
            self.vehicle_magnetometer["timestamp"], 
            tmp_ts_arr
        )
        
        print("******************************************")
        print(len(closest_vehicle_mag_indexes))
        print(len(tmp_ts_arr))
        print("******************************************")
        # Extract thrust values for each index
        thrust_values = []
        for idx in range(len(closest_vehicle_mag_indexes)):
            # Get thrust value, normalize and add to array
            thrust = self.actuator_controls["control[3]"][idx]
            thrust_values.append(thrust)
        # Calculate magnetometer norm values
        mag_norm_values = []
        for idx in closest_vehicle_mag_indexes:
            # Calculate the magnitude (norm) of the magnetic field vector
            mag_x = self.vehicle_magnetometer["magnetometer_ga[0]"][idx]
            mag_y = self.vehicle_magnetometer["magnetometer_ga[1]"][idx]
            mag_z = self.vehicle_magnetometer["magnetometer_ga[2]"][idx]
            mag_norm = np.sqrt(mag_x**2 + mag_y**2 + mag_z**2)
            mag_norm_values.append(mag_norm)
        
        # Define window size for correlation analysis
        window_size = min(30, len(thrust_values) // 3)  # Use reasonable window or 1/3 of data
        
        # Correlation threshold - adjust based on testing
        correlation_threshold = 0.7
        
        # Analyze correlation in sliding windows
        if len(thrust_values) >= window_size:
            for i in range(len(thrust_values) - window_size + 1):
                # Get data for current window
                thrust_window = thrust_values[i:i+window_size]
                mag_window = mag_norm_values[i:i+window_size]
                
                # Calculate correlation coefficient
                correlation = np.corrcoef(thrust_window, mag_window)[0, 1]
                
                # If correlation is high enough, record this window
                if abs(correlation) > correlation_threshold:
                    # Record all timestamps in this highly correlated window
                    for j in range(i, i+window_size):
                        timestamp = self.actuator_controls["timestamp"][j]
                        tmp_dict = {timestamp: correlation}
                        mag_thrust_corr_listdict.append(tmp_dict)
        
        # Remove duplicate timestamps while preserving order
        seen_timestamps = set()
        unique_mag_thrust_corr_listdict = []
        
        for item in mag_thrust_corr_listdict:
            timestamp = list(item.keys())[0]
            if timestamp not in seen_timestamps:
                seen_timestamps.add(timestamp)
                unique_mag_thrust_corr_listdict.append(item)
        
        return unique_mag_thrust_corr_listdict

    def process_data(self):
        """Process accelerometer data to identify spikes"""
        mag_analysis_dict = {}
        
        
        self._load_req_data()

        mag_thrust_corr_listdict = self._analyze_mag_thrust_corr()
        # Log the results
        log_fault_data = {
            "log_mag_thrust_corr": mag_thrust_corr_listdict
        }
        self.log_output.append(log_fault_data)
        
        # Process for UI display
        mag_analysis_dict = self.process_log_review_result.display_to_ui(
            mag_thrust_corr_listdict, 
            "disp_mag_norm_corr", 
            mag_analysis_dict
        )
        
        mag_analysis_dict["status"] = len(mag_thrust_corr_listdict) == 0
        
        return mag_analysis_dict
            
        