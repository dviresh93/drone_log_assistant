class ManualControlSetpoint: 
    def __init__(self, base_module_class):
        self.hover_ts = base_module_class.hover_ts
        self.in_motion_ts = base_module_class.vehicle_motion_ts
        self.ulog_config = base_module_class.ulog_config
        self.manual_control_setpoint_dict = base_module_class.ulog_dict["manual_control_setpoint"]
        self.vehicle_status = base_module_class.ulog_dict["vehicle_status"]
        self.vehicle_motion_state_ts = base_module_class.vehicle_motion_state_ts  
        self.process_log_review_result = base_module_class.process_log_review_result
        self.log_output=base_module_class.log_output
        
    def manual_control_present(self):
        # get indexs for manual_control_setpoint topic, when the vehicle is hovering  
        mc_hover_idx = self.vehicle_motion_state_ts.find_closest_timestamps_indexes(self.manual_control_setpoint_dict["timestamp"], self.hover_ts,"mc ip")
        mc_motion_idx = self.vehicle_motion_state_ts.find_closest_timestamps_indexes(self.manual_control_setpoint_dict["timestamp"], self.in_motion_ts,"mc ip")
        
        # get timestamps for the corresponding indexes
        hov_ts=[]
        for idx in mc_hover_idx: 
            hov_ts.append(self.manual_control_setpoint_dict["timestamp"][idx]/1000000)
        
        # get indexes for vehicle status -  corresponding to manual control setpoints, when the vehicle is hovering 
        vs_mc_lp_hover_idx = self.vehicle_motion_state_ts.find_closest_timestamps_indexes(self.vehicle_status["timestamp"], hov_ts,"mc ip")
        
        # check if the sticks are centered or not when the drone is hovering in position mode 
        # assumption is that - flights logs input to this tool will always contain sections of hover flight 
        manual_control_setpoint_hover_listdict = self.check_manual_control_input(vs_mc_lp_hover_idx,"hover")

        # check interval between the consecutive timestamps of manual control setpoint, making sure there are no packet losses 
        manual_control_interval_check_listdict = self.check_interval_between_ts()

        #TODO: need to improve logic on this: say drone is in mission mode, moving on x axis at 10 m/sec, pilot switches out to position mode -  with 
        # motion_ts=[]
        # for idx in mc_motion_idx: 
        #     motion_ts.append(self.manual_control_setpoint_dict["timestamp"][idx]/1000000)

        # vs_mc_lp_motion_idx = vehicle_motion_state_ts.find_closest_timestamps_indexes(self.vehicle_status["timestamp"], motion_ts,"mc ip")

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

        for index in index_arr: 
            if motion_type=="hover": 
                if self.vehicle_status["nav_state"][index] == 2:
                    # check if sticks are centered when hovering in position mode 
                    if ((self.manual_control_setpoint_dict["x"][index] > self.ulog_config.get_threshold("manual_control_stick_center_x")[0] and self.manual_control_setpoint_dict["x"][index] < self.ulog_config.get_threshold("manual_control_stick_center_x")[1]) and 
                        (self.manual_control_setpoint_dict["y"][index] > self.ulog_config.get_threshold("manual_control_stick_center_y")[0] and self.manual_control_setpoint_dict["y"][index] < self.ulog_config.get_threshold("manual_control_stick_center_y")[1]) and
                        (self.manual_control_setpoint_dict["z"][index] > self.ulog_config.get_threshold("manual_control_stick_center_z")[0] and self.manual_control_setpoint_dict["z"][index] < self.ulog_config.get_threshold("manual_control_stick_center_z")[1])): 
                        pass # sticks are centered, which is expected
                    else:
                        manual_control_stick_fault_dict={}
                        manual_control_stick_fault_dict[self.manual_control_setpoint_dict["timestamp"][index]] = [self.manual_control_setpoint_dict["x"][index], self.manual_control_setpoint_dict["y"][index], self.manual_control_setpoint_dict["z"][index], self.manual_control_setpoint_dict["r"][index]]
                        manual_control_stick_fault_listdict.append(manual_control_stick_fault_dict)
                
                # elif motion_type=="motion": 
                # TODO refine logic: 
                # sticks centered - in this case astro will take time to stop (deaccelerate). Because of this the current logic stays - because in the window of 
                # deacceleration - velocities remain non-zero and the sticks are centered 
                #     if  ((self.manual_control_setpoint_dict["x"][index] > self.ulog_config.get_threshold("manual_control_stick_center_x")[0] and self.manual_control_setpoint_dict["x"][index] < self.ulog_config.get_threshold("manual_control_stick_center_x")[1]) and 
                #         (self.manual_control_setpoint_dict["y"][index] > self.ulog_config.get_threshold("manual_control_stick_center_y")[0] and self.manual_control_setpoint_dict["y"][index] < self.ulog_config.get_threshold("manual_control_stick_center_y")[1]) and
                #         (self.manual_control_setpoint_dict["z"][index] > self.ulog_config.get_threshold("manual_control_stick_center_z")[0] and self.manual_control_setpoint_dict["z"][index] < self.ulog_config.get_threshold("manual_control_stick_center_z")[1]) and 
                #         self.vehicle_status["nav_state"][index] == 2): 
                #             manual_control_stick_fault_dict={}
                #             manual_control_stick_fault_dict[self.manual_control_setpoint_dict["timestamp"][index]] = [self.manual_control_setpoint_dict["x"][index], self.manual_control_setpoint_dict["y"][index], self.manual_control_setpoint_dict["z"][index], self.manual_control_setpoint_dict["r"][index]]
                #             manual_control_stick_fault_listdict.append(manual_control_stick_fault_dict)
        return manual_control_stick_fault_listdict
    
    def process_data(self):
        manual_control_status_dict={}
        
        # manual_control_setpoint_hover_listdict, manual_control_setpoint_motion_listdict, manual_control_interval_check_listdict = self.manual_control_present()
        manual_control_setpoint_hover_listdict, manual_control_interval_check_listdict = self.manual_control_present()

        manual_control_status_dict = self.process_log_review_result.display_to_ui(manual_control_setpoint_hover_listdict, "disp_manual_control_at_hover", manual_control_status_dict)
        manual_control_status_dict = self.process_log_review_result.display_to_ui(manual_control_interval_check_listdict, "disp_manual_control_setpoint_interval", manual_control_status_dict)
        
        log_fault_data={}
        log_fault_data["manual_control_setpoint_hover"]=manual_control_setpoint_hover_listdict
        log_fault_data["manual_control_interval"]=manual_control_interval_check_listdict
        self.log_output.append(log_fault_data)
        
        # -- yet to implement
        # manual_control_status_dict.update(process_log_review_result.display_to_ui(manual_control_setpoint_motion_listdict, ""))
        # manual_control_status_dict["status"] = len(manual_control_setpoint_hover_listdict)==0 and len(manual_control_setpoint_motion_listdict)==0 and len(manual_control_interval_check_listdict)==0 
        manual_control_status_dict["status"] = len(manual_control_setpoint_hover_listdict)==0 and len(manual_control_interval_check_listdict)==0 

        return manual_control_status_dict