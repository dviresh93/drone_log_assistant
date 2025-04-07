import numpy as np

class VehicleMotionAnalysis:
    def __init__(self, base_module_class):
        self.ulog_config = base_module_class.ulog_config
        self.vehicle_motion_state_instance = base_module_class.vehicle_motion_state_instance
        self.process_log_review_result = base_module_class.process_log_review_result
        
        self.vehicle_status_dict = base_module_class.ulog_dict["vehicle_status"]
        self.log_output = base_module_class.log_output

    def _detect_failsafe_flags(self): 
        dll_listdict, rcloss_listdict, geofence_violation_listdict, mission_fault_listdict = [], [], [], []
        self.vehicle_status_dict["data_link_lost"]
        for idx in range(len(self.vehicle_status_dict["timestamps"])): 
            if self.vehicle_status_dict["data_link_lost"][idx]: dll_listdict.append(self.vehicle_status_dict["timestamps"][idx])
            if self.vehicle_status_dict["rc_loss"][idx]: rcloss_listdict.append(self.vehicle_status_dict["timestamps"][idx])
            if self.vehicle_status_dict["geofence_violation"][idx]: geofence_violation_listdict.append(self.vehicle_status_dict["timestamps"][idx])
            if self.vehicle_status_dict["mission_fault"][idx]: mission_fault_listdict.append(self.vehicle_status_dict["timestamps"][idx])

        return dll_listdict, rcloss_listdict, geofence_violation_listdict, mission_fault_listdict 

    def _prep_data_for_ux(self, data_list, dict_to_display): 
        dict_to_display["status"] = True
        for data in data_list:
            element_name = data.__name__.split("_listdict")[0]
            dict_to_display = self.process_log_review_result.display_to_ui(
                data, 
                f"disp_{element_name}", 
                dict_to_display
            )
            dict_to_display["status"] = dict_to_display["status"] and len(data) == 0 

        return dict_to_display


    def process_data(self):
        """Process failsafe data """
        failsafe_analysis_dict = {}
        
        try:
            dll_listdict, rcloss_listdict, geofence_violation_listdict, mission_fault_listdict = self._detect_failsafe_flags()

            # Log the results
            log_fault_data = {
                "log_dll_failsafe": dll_listdict,
                "log_rcloss_failsafe": rcloss_listdict,
                "log_geofence_violation_failsafe": geofence_violation_listdict,
                "log_mission_fault_failsafe": mission_fault_listdict
            }
            self.log_output.append(log_fault_data)
            failsafe_analysis_dict = self._prep_data_for_ux([dll_listdict, rcloss_listdict, geofence_violation_listdict, mission_fault_listdict])

            return failsafe_analysis_dict
            
        except Exception as e:
            return {
                "status": False,
                "value": {
                    "Error": f"Failed to analyze failsafes : {str(e)}"
                }
            } 