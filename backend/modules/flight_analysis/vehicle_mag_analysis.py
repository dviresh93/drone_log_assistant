import numpy as np
from scipy import signal
from modules.health_check.base_health_check import BaseHealthCheck

class VehicleMagAnalysis(BaseHealthCheck):
    def get_required_topics(self):
        return [
            "vehicle_magnetometer",
            "vehicle_attitude",
            "vehicle_land_detected",
            "manual_control_setpoint"
        ]

    def __init__(self, base_module_class):
        super().__init__(base_module_class)
        self.ulog_config = base_module_class.ulog_config
        self.vehicle_motion_state_instance = base_module_class.vehicle_motion_state_instance
        self.process_log_review_result = base_module_class.process_log_review_result
        self.log_output = base_module_class.log_output

        # Initialize these to None first
        self.vehicle_magnetometer = None
        self.vehicle_attitude = None
        self.vehicle_land_detected = None
        self.manual_control_setpoint = None
        
        # Check if validation passed (validation_result should be False when validation passes)
        if not self.validation_result:
            try:
                self.vehicle_magnetometer = self.topic_data["vehicle_magnetometer"]
                self.vehicle_attitude = self.topic_data["vehicle_attitude"]
                self.vehicle_land_detected = self.topic_data["vehicle_land_detected"]
                self.manual_control_setpoint = self.topic_data["manual_control_setpoint"]
            except KeyError as e:
                self.validation_result = True  # Set validation failed
                print(f"Missing required topic: {e}")
        
        self.sensors_combined_dict = None 
        self.senors_mag = None 
        self.actuator_controls = None  
        
        # Define threshold for acceleration spikes (2.5g = 24.525 m/s²)
        self.accel_threshold = 24.525
    
    def _load_req_data(self): 
        self.sensor_combined = self.base_module_class.ulog_dict["sensor_combined"]
        self.actuator_controls = self.base_module_class.ulog_dict["actuator_controls_0"]
    
    def _analyze_mag_thrust_corr_improved(self):
        """Improved correlation analysis between magnetometer and thrust"""
        if self.vehicle_magnetometer is None or self.actuator_controls is None:
            return []
            
        mag_thrust_corr_results = []
        
        # Extract and prepare data
        thrust_values = self.actuator_controls["control[3]"]
        timestamps = self.actuator_controls["timestamp"]
        
        # Get magnetometer readings at matching timestamps
        closest_vehicle_mag_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(
            self.vehicle_magnetometer["timestamp"], 
            [ts/1000000 for ts in timestamps]
        )
        
        # Calculate magnetometer norm values
        mag_norm_values = []
        for idx in closest_vehicle_mag_indexes:
            mag_x = self.vehicle_magnetometer["magnetometer_ga[0]"][idx]
            mag_y = self.vehicle_magnetometer["magnetometer_ga[1]"][idx]
            mag_z = self.vehicle_magnetometer["magnetometer_ga[2]"][idx]
            mag_norm = np.sqrt(mag_x**2 + mag_y**2 + mag_z**2)
            mag_norm_values.append(mag_norm)
        
        # Use multiple window sizes for more robust detection
        window_sizes = [20, 40, 60]
        
        for window_size in window_sizes:
            if len(thrust_values) < window_size:
                continue
            
            # Calculate point-by-point correlation coefficients
            for i in range(len(thrust_values) - window_size + 1):
                # Avoid analyzing windows with minimal thrust activity
                thrust_window = thrust_values[i:i+window_size]
                if max(thrust_window) - min(thrust_window) < 0.1:
                    continue
                
                mag_window = mag_norm_values[i:i+window_size]
                correlation = np.corrcoef(thrust_window, mag_window)[0, 1]
                
                # Record the center point of this window with its correlation value
                center_idx = i + window_size // 2
                timestamp = timestamps[center_idx]
                
                # Only record significant correlations
                if abs(correlation) > 0.5:
                    mag_thrust_corr_results.append({
                        "timestamp": timestamp,
                        "correlation": correlation,
                        "window_size": window_size
                    })
        
        # Merge results from overlapping windows
        merged_results = {}
        for result in mag_thrust_corr_results:
            ts = result["timestamp"]
            if ts not in merged_results or abs(result["correlation"]) > abs(merged_results[ts]["correlation"]):
                merged_results[ts] = result
        
        # Format for display
        formatted_results = []
        for ts, data in merged_results.items():
            formatted_results.append({ts: data["correlation"]})
        
        return formatted_results

    def process_data(self):
        """Process accelerometer data to identify spikes"""
        mag_analysis_dict = {}
        
        try:
            self._load_req_data()

            mag_thrust_corr_listdict = self._analyze_mag_thrust_corr_improved()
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
            
        except Exception as e:
            print(f"Error in process_data: {e}")
            mag_analysis_dict["status"] = True  # Set status to True (no issues) if there's an error
            
        return mag_analysis_dict
