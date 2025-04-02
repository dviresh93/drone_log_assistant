import numpy as np

class AccelAnalysis:
    def __init__(self, base_module_class):
        self.ulog_config = base_module_class.ulog_config
        self.vehicle_motion_state_instance = base_module_class.vehicle_motion_state_instance
        self.process_log_review_result = base_module_class.process_log_review_result
        
        self.sensors_combined_dict = base_module_class.ulog_dict["sensor_combined"]
        self.log_output = base_module_class.log_output
        
        # Threshold for acceleration spikes (in g, where 1g = 9.81 m/s²)
        self.accel_spike_threshold = 2.5 * 9.81  # 2.5g in m/s²
    
    def _detect_accel_spikes(self):
        """Detect acceleration spikes above the threshold"""
        accel_spike_x_listdict = []
        accel_spike_y_listdict = []
        accel_spike_z_listdict = []
        
        # Check each axis for spikes
        for i in range(len(self.sensors_combined_dict["timestamp"])):
            # Check X-axis
            if abs(self.sensors_combined_dict["accelerometer_m_s2[0]"][i]) > self.accel_spike_threshold:
                tmp_dict = {}
                tmp_dict[self.sensors_combined_dict["timestamp"][i]] = self.sensors_combined_dict["accelerometer_m_s2[0]"][i]
                accel_spike_x_listdict.append(tmp_dict)
            
            # Check Y-axis
            if abs(self.sensors_combined_dict["accelerometer_m_s2[1]"][i]) > self.accel_spike_threshold:
                tmp_dict = {}
                tmp_dict[self.sensors_combined_dict["timestamp"][i]] = self.sensors_combined_dict["accelerometer_m_s2[1]"][i]
                accel_spike_y_listdict.append(tmp_dict)
            
            # Check Z-axis
            if abs(self.sensors_combined_dict["accelerometer_m_s2[2]"][i]) > self.accel_spike_threshold:
                tmp_dict = {}
                tmp_dict[self.sensors_combined_dict["timestamp"][i]] = self.sensors_combined_dict["accelerometer_m_s2[2]"][i]
                accel_spike_z_listdict.append(tmp_dict)
        
        return accel_spike_x_listdict, accel_spike_y_listdict, accel_spike_z_listdict
    
    def _calculate_vibration_metrics(self):
        """Calculate vibration metrics from accelerometer data"""
        # Get accelerometer data
        accel_x = self.sensors_combined_dict["accelerometer_m_s2[0]"]
        accel_y = self.sensors_combined_dict["accelerometer_m_s2[1]"]
        accel_z = self.sensors_combined_dict["accelerometer_m_s2[2]"]
        
        # Calculate RMS values for each axis
        rms_x = np.sqrt(np.mean(np.square(accel_x)))
        rms_y = np.sqrt(np.mean(np.square(accel_y)))
        rms_z = np.sqrt(np.mean(np.square(accel_z)))
        
        # Calculate overall vibration level
        overall_vibration = np.sqrt(rms_x**2 + rms_y**2 + rms_z**2)
        
        return {
            "rms_x": rms_x,
            "rms_y": rms_y,
            "rms_z": rms_z,
            "overall_vibration": overall_vibration
        }
    
    def process_data(self):
        """Process accelerometer data for analysis"""
        accel_analysis_dict = {}
        
        try:
            # Detect acceleration spikes
            accel_spike_x_listdict, accel_spike_y_listdict, accel_spike_z_listdict = self._detect_accel_spikes()
            
            # Calculate vibration metrics
            vibration_metrics = self._calculate_vibration_metrics()
            
            # Log the results
            log_fault_data = {
                "log_accel_spike_x": accel_spike_x_listdict,
                "log_accel_spike_y": accel_spike_y_listdict,
                "log_accel_spike_z": accel_spike_z_listdict,
                "log_vibration_metrics": [{0: vibration_metrics["overall_vibration"]}]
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
            
            # Add vibration metrics to the results
            if "value" not in accel_analysis_dict:
                accel_analysis_dict["value"] = {}
            
            accel_analysis_dict["value"]["Vibration X-axis (RMS)"] = f"{vibration_metrics['rms_x']:.2f} m/s²"
            accel_analysis_dict["value"]["Vibration Y-axis (RMS)"] = f"{vibration_metrics['rms_y']:.2f} m/s²"
            accel_analysis_dict["value"]["Vibration Z-axis (RMS)"] = f"{vibration_metrics['rms_z']:.2f} m/s²"
            accel_analysis_dict["value"]["Overall Vibration Level"] = f"{vibration_metrics['overall_vibration']:.2f} m/s²"
            
            # Set status based on whether there are any spikes
            accel_analysis_dict["status"] = (
                len(accel_spike_x_listdict) == 0 and 
                len(accel_spike_y_listdict) == 0 and 
                len(accel_spike_z_listdict) == 0
            )
            
            return accel_analysis_dict
            
        except Exception as e:
            return {
                "status": False,
                "value": {
                    "Error": f"Failed to analyze acceleration data: {str(e)}"
                }
            } 