import numpy as np
from modules.health_check.base_health_check import BaseHealthCheck

class VehicleMotionAnalysis(BaseHealthCheck):
    def get_required_topics(self):
        return [
            "vehicle_local_position",
            "vehicle_attitude",
            "vehicle_angular_velocity",
            "vehicle_land_detected",
            "manual_control_setpoint"
        ]

    def __init__(self, base_module_class):
        super().__init__(base_module_class)
        self.ulog_config = base_module_class.ulog_config
        self.vehicle_motion_state_instance = base_module_class.vehicle_motion_state_instance
        self.process_log_review_result = base_module_class.process_log_review_result
        self.log_output = base_module_class.log_output
        
        self.sensors_combined_dict = base_module_class.ulog_dict["sensor_combined"]
        
        if not self.validation_result:
            self.vehicle_local_position = self.topic_data["vehicle_local_position"]
            self.vehicle_attitude = self.topic_data["vehicle_attitude"]
            self.vehicle_angular_velocity = self.topic_data["vehicle_angular_velocity"]
            self.vehicle_land_detected = self.topic_data["vehicle_land_detected"]
            self.manual_control_setpoint = self.topic_data["manual_control_setpoint"]
        
        # Define threshold for acceleration spikes (2.5g = 24.525 m/s²)
        self.accel_threshold = 35

    def _detect_accel_spikes(self):
        """Detect when accelerometer data exceeds threshold"""
        accel_spike_x_listdict = []
        accel_spike_y_listdict = []
        accel_spike_z_listdict = []
        
        # Check each axis for spikes
        for idx in range(len(self.sensors_combined_dict["timestamp"])):
            # X-axis
            if abs(self.sensors_combined_dict["accelerometer_m_s2[0]"][idx]) > self.accel_threshold:
                tmp_dict = {}
                tmp_dict[self.sensors_combined_dict["timestamp"][idx]] = self.sensors_combined_dict["accelerometer_m_s2[0]"][idx]
                accel_spike_x_listdict.append(tmp_dict)
            
            # Y-axis
            if abs(self.sensors_combined_dict["accelerometer_m_s2[1]"][idx]) > self.accel_threshold:
                tmp_dict = {}
                tmp_dict[self.sensors_combined_dict["timestamp"][idx]] = self.sensors_combined_dict["accelerometer_m_s2[1]"][idx]
                accel_spike_y_listdict.append(tmp_dict)
            
            # Z-axis
            if abs(self.sensors_combined_dict["accelerometer_m_s2[2]"][idx]) > self.accel_threshold:
                tmp_dict = {}
                tmp_dict[self.sensors_combined_dict["timestamp"][idx]] = self.sensors_combined_dict["accelerometer_m_s2[2]"][idx]
                accel_spike_z_listdict.append(tmp_dict)
                
        return accel_spike_x_listdict, accel_spike_y_listdict, accel_spike_z_listdict

    def process_data(self):
        """Process accelerometer data to identify spikes"""
        accel_analysis_dict = {}
        
        try:
            # Detect acceleration spikes
            accel_spike_x_listdict, accel_spike_y_listdict, accel_spike_z_listdict = self._detect_accel_spikes()
            
            # Log the results
            log_fault_data = {
                "log_accel_spike_x": accel_spike_x_listdict,
                "log_accel_spike_y": accel_spike_y_listdict,
                "log_accel_spike_z": accel_spike_z_listdict
            }
            self.log_output.append(log_fault_data)
            
            # Process for UI display
            accel_analysis_dict = self.process_log_review_result.display_to_ui(
                accel_spike_x_listdict, 
                "disp_accel_spike_x", 
                accel_analysis_dict
            )
            accel_analysis_dict = self.process_log_review_result.display_to_ui(
                accel_spike_y_listdict, 
                "disp_accel_spike_y", 
                accel_analysis_dict
            )
            accel_analysis_dict = self.process_log_review_result.display_to_ui(
                accel_spike_z_listdict, 
                "disp_accel_spike_z", 
                accel_analysis_dict
            )
            
            total_spikes = len(accel_spike_x_listdict) + len(accel_spike_y_listdict) + len(accel_spike_z_listdict)      
            # Set status based on whether there are any spikes
            # True = good (no spikes), False = bad (has spikes)
            accel_analysis_dict["status"] = total_spikes == 0
            
            return accel_analysis_dict
            
        except Exception as e:
            return {
                "status": False,
                "value": {
                    "Error": f"Failed to analyze acceleration spikes: {str(e)}"
                }
            } 