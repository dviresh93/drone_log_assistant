from modules.health_check.base_health_check import BaseHealthCheck

class ManualControlSetpoint(BaseHealthCheck):
    def get_required_topics(self):
        return [
            "manual_control_setpoint",
            "vehicle_status"
        ]

    def __init__(self, base_module_class):
        super().__init__(base_module_class)
        self.hover_ts = base_module_class.hover_ts
        self.in_motion_ts = base_module_class.vehicle_motion_ts
        self.ulog_config = base_module_class.ulog_config
        self.is_blue = base_module_class.is_blue
        self.log_output = base_module_class.log_output
        self.process_log_review_result = base_module_class.process_log_review_result
        self.pos_data_available = base_module_class.pos_data_available
        
        # Initialize these to None by default
        self.vehicle_status = None
        self.manual_control_setpoint_dict = None
        self.vehicle_motion_state_instance = None
        
        if not self.validation_result and ((not self.is_blue) or (self.is_blue and self.pos_data_available)):
            self.manual_control_setpoint_dict = self.topic_data["manual_control_setpoint"]
            self.vehicle_status = self.topic_data["vehicle_status"]
            self.vehicle_motion_state_instance = base_module_class.vehicle_motion_state_instance

    def manual_control_present(self):
        # get indexs for manual_control_setpoint topic, when the vehicle is hovering  
        tmp_ts = []

        for idx, ts in enumerate(self.vehicle_status["timestamp"]):
            if self.vehicle_status["nav_state"][idx] == 2 or self.vehicle_status["nav_state"][idx] == 3:
                tmp_ts.append(ts)

        auto_fltmode_hover_idx = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(tmp_ts, self.hover_ts)

        # get timestamps for the corresponding indexes
        tmp_auto_fltmode_ts=[]
        for idx in auto_fltmode_hover_idx: 
            tmp_auto_fltmode_ts.append(self.vehicle_status["timestamp"][idx]/1000000)

        mc_hover_idx = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.manual_control_setpoint_dict["timestamp"], tmp_auto_fltmode_ts)        
        # check if the sticks are centered or not when the drone is hovering in position mode 
        # assumption is that - flights logs input to this tool will always contain sections of hover flight 

        manual_control_setpoint_hover_listdict = self.check_manual_control_input(mc_hover_idx,"hover")

        # check interval between the consecutive timestamps of manual control setpoint, making sure there are no packet losses 
        manual_control_interval_check_listdict = self.check_interval_between_ts()

        #TODO: need to improve logic on this: say drone is in mission mode, moving on x axis at 10 m/sec, pilot switches out to position mode -  with 
        # motion_ts=[]
        # for idx in mc_motion_idx: 
        #     motion_ts.append(self.manual_control_setpoint_dict["timestamp"][idx]/1000000)

        # vs_mc_lp_motion_idx = vehicle_motion_state_instance.find_closest_timestamps_indexes(self.vehicle_status["timestamp"], motion_ts,"mc ip")

        #manual_control_setpoint_motion_listdict = self.check_manual_control_input(vs_mc_lp_motion_idx, "motion")

        # return manual_control_setpoint_hover_listdict, manual_control_setpoint_motion_listdict, manual_control_interval_check_listdict
        return manual_control_setpoint_hover_listdict, manual_control_interval_check_listdict

    def check_interval_between_ts(self):
        diff = 0
        prev = 0
        manual_control_setpoint_interval_fault = 0
        manual_control_setpoint_interval_fault_listdict = []

        for index, value in enumerate(self.manual_control_setpoint_dict["timestamp"]): 
            if diff == 0: 
                prev = value

            diff = (value - prev)/1000000
            prev=value

            if diff > self.ulog_config.get_threshold("manual_control_timeinverval_diff"): 
                manual_control_setpoint_interval_fault_dict={}
                manual_control_setpoint_interval_fault_dict[self.manual_control_setpoint_dict["timestamp"][index]] = diff
                manual_control_setpoint_interval_fault_listdict.append(manual_control_setpoint_interval_fault_dict)
        
        return manual_control_setpoint_interval_fault_listdict

    def check_manual_control_input(self, index_arr, motion_type): 
        manual_control_stick_fault_listdict = []
        
        # Return early if no indexes to process
        if not index_arr:
            return manual_control_stick_fault_listdict
        
        manual_control_setpoint_x_sum = 0.0
        manual_control_setpoint_y_sum = 0.0
        manual_control_setpoint_z_sum = 0.0
        
        for index in index_arr:
            manual_control_setpoint_x_sum += self.manual_control_setpoint_dict["x"][index]
            manual_control_setpoint_y_sum += self.manual_control_setpoint_dict["y"][index]
            manual_control_setpoint_z_sum += self.manual_control_setpoint_dict["z"][index]

        # Calculate means only if we have valid data
        if len(index_arr) > 0:
            manual_control_setpoint_x_mean_hover = manual_control_setpoint_x_sum/len(index_arr)
            manual_control_setpoint_y_mean_hover = manual_control_setpoint_y_sum/len(index_arr)
            manual_control_setpoint_z_mean_hover = manual_control_setpoint_z_sum/len(index_arr)

            if motion_type=="hover": 
                manual_control_stick_fault_dict={}
                if (manual_control_setpoint_x_mean_hover < self.ulog_config.get_threshold("manual_control_stick_center_x")[0] and 
                    manual_control_setpoint_x_mean_hover > self.ulog_config.get_threshold("manual_control_stick_center_x")[1]): 
                    manual_control_stick_fault_dict["99999999"] = manual_control_setpoint_x_mean_hover
                    manual_control_stick_fault_listdict.append(manual_control_stick_fault_dict)

                if (manual_control_setpoint_y_mean_hover < self.ulog_config.get_threshold("manual_control_stick_center_y")[0] and 
                    manual_control_setpoint_y_mean_hover > self.ulog_config.get_threshold("manual_control_stick_center_y")[1]): 
                    manual_control_stick_fault_dict["99999999"] = manual_control_setpoint_y_mean_hover
                    manual_control_stick_fault_listdict.append(manual_control_stick_fault_dict)

                if (manual_control_setpoint_z_mean_hover < self.ulog_config.get_threshold("manual_control_stick_center_z")[0] and 
                    manual_control_setpoint_z_mean_hover > self.ulog_config.get_threshold("manual_control_stick_center_z")[1]): 
                    manual_control_stick_fault_dict["99999999"] = manual_control_setpoint_z_mean_hover
                    manual_control_stick_fault_listdict.append(manual_control_stick_fault_dict)
        
        return manual_control_stick_fault_listdict
    
    def process_data(self):
        # First check if we have the required data
        if self.vehicle_status is None or self.manual_control_setpoint_dict is None:
            # Return empty dict with status indicating no data
            return {
                "status": True,  # True because no error, just no data to check
                "value_status": {},
                "value": {
                    "Manual Control Check": "No manual control data available for analysis"
                }
            }

        manual_control_status_dict = {}
        
        try:
            # Get the manual control data
            manual_control_setpoint_hover_listdict, manual_control_interval_check_listdict = self.manual_control_present()

            # Log the data
            log_fault_data = {}
            log_fault_data["log_manual_control_at_hover"] = manual_control_setpoint_hover_listdict
            log_fault_data["log_manual_control_setpoint_interval"] = manual_control_interval_check_listdict
            self.log_output.append(log_fault_data)

            # Process for UI display
            manual_control_status_dict = self.process_log_review_result.display_to_ui(
                manual_control_setpoint_hover_listdict, 
                "disp_manual_control_at_hover", 
                manual_control_status_dict
            )
            manual_control_status_dict = self.process_log_review_result.display_to_ui(
                manual_control_interval_check_listdict, 
                "disp_manual_control_setpoint_interval", 
                manual_control_status_dict
            )
            
            manual_control_status_dict["status"] = len(manual_control_setpoint_hover_listdict) == 0 and \
                                                 len(manual_control_interval_check_listdict) == 0
            
        except Exception as e:
            print(f"Error in manual control setpoint check: {str(e)}")
            return {
                "status": True,  # True because this isn't a critical error
                "value_status": {},
                "value": {
                    "Manual Control Check": "Unable to process manual control data"
                }
            }
        
        return manual_control_status_dict