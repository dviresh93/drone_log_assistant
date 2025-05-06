from modules.health_check.base_health_check import BaseHealthCheck

class BatteryStatus(BaseHealthCheck):
    def get_required_topics(self):
        return [
            "battery_status_0",
            "battery_status_1",
            "system_power",
            "vehicle_land_detected"
        ]

    def __init__(self, base_module_class):
        super().__init__(base_module_class)
        self.is_blue = base_module_class.is_blue
        self.hover_ts = base_module_class.hover_ts
        self.ulog_config = base_module_class.ulog_config
        self.vehicle_motion_state_instance = base_module_class.vehicle_motion_state_instance
        self.process_log_review_result = base_module_class.process_log_review_result
        self.bat_status_dict = {}
        self.log_output = base_module_class.log_output

        if not self.validation_result:
            self.bat0_dict = self.topic_data["battery_status_0"]
            self.bat1_dict = self.topic_data["battery_status_1"]
            self.system_power = self.topic_data["system_power"]
            self.vehicle_land_detected_dict = self.topic_data["vehicle_land_detected"]
    
    def _check_voltage(self, bat0_dict, bat1_dict): 
        bat0_voltage_check_listdict = []
        bat1_voltage_check_listdict = []

        bat0_not_landed_and_hovering_ts_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.bat0_dict["timestamp"], self.hover_ts)
        bat1_not_landed_and_hovering_ts_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.bat1_dict["timestamp"], self.hover_ts)
        
        for index in bat0_not_landed_and_hovering_ts_indexes:  
            if self.bat0_dict['voltage_v'][index] == 0: 
                tmp_dict={}
                tmp_dict[self.bat0_dict['timestamp'][index]] = self.bat0_dict['voltage_v'][index]
                bat0_voltage_check_listdict.append(tmp_dict)

        for index in bat1_not_landed_and_hovering_ts_indexes: 
            if self.bat1_dict['voltage_v'][index] == 0:
                tmp_dict={}
                tmp_dict[self.bat1_dict['timestamp'][index]] = self.bat1_dict['voltage_v'][index]
                bat1_voltage_check_listdict.append(tmp_dict)

        return bat0_voltage_check_listdict, bat1_voltage_check_listdict
    
    def _check_current(self, bat0_dict, bat1_dict): 
        bat0_current_check_listdict=[]
        bat1_current_check_listdict=[]

        # vehicle_motion_state_instance = GetVehicleMotionStateTS()
        bat0_not_landed_and_hovering_ts_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.bat0_dict["timestamp"], self.hover_ts)
        bat1_not_landed_and_hovering_ts_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.bat1_dict["timestamp"], self.hover_ts)

        for index in bat0_not_landed_and_hovering_ts_indexes: 
            if self.bat0_dict['current_a'][index] == 0: 
                tmp_dict={}
                tmp_dict[self.bat0_dict['timestamp'][index]]=self.bat0_dict['current_a'][index]
                bat0_current_check_listdict.append(tmp_dict)

        for index in bat1_not_landed_and_hovering_ts_indexes:
            if self.bat1_dict['current_a'][index] == 0: 
                tmp_dict={}
                tmp_dict[self.bat1_dict['timestamp'][index]]=self.bat1_dict['current_a'][index]
                bat1_current_check_listdict.append(tmp_dict)

        return bat0_current_check_listdict, bat1_current_check_listdict
    
    def _check_soc(self, bat0_dict, bat1_dict): 
        bat0_soc_check_listdict=[]
        bat1_soc_check_listdict=[]
        
        # vehicle_motion_state_instance = GetVehicleMotionStateTS()
        bat0_not_landed_and_hovering_ts_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.bat0_dict["timestamp"], self.hover_ts)
        bat1_not_landed_and_hovering_ts_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.bat1_dict["timestamp"], self.hover_ts)

        for index in bat0_not_landed_and_hovering_ts_indexes: 
            if self.bat0_dict['remaining'][index] == 0: 
                tmp_dict={}
                tmp_dict[self.bat0_dict['timestamp'][index]]=self.bat0_dict['remaining'][index]
                bat0_soc_check_listdict.append(tmp_dict)
        for index in bat1_not_landed_and_hovering_ts_indexes: 
            if self.bat1_dict['remaining'][index] == 0:  
                tmp_dict={}
                tmp_dict[self.bat1_dict['timestamp'][index]]=self.bat1_dict['remaining'][index]
                bat1_soc_check_listdict.append(tmp_dict)

        return bat0_soc_check_listdict, bat1_soc_check_listdict

    def _check_current_at_hover(self, bat0_dict, bat1_dict): 
        bat0_current_check_hover_listdict=[]
        bat1_current_check_hover_listdict=[]
        bat0_current_sum=0
        bat1_current_sum=0

        # vehicle_motion_state_instance = GetVehicleMotionStateTS()        
        bat0_not_landed_and_hovering_ts_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.bat0_dict["timestamp"], self.hover_ts)
        bat1_not_landed_and_hovering_ts_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.bat1_dict["timestamp"], self.hover_ts)

        for index in bat0_not_landed_and_hovering_ts_indexes: 
            bat0_current_sum+=self.bat0_dict["current_a"][index]

        for index in bat1_not_landed_and_hovering_ts_indexes:
            bat1_current_sum+=self.bat1_dict["current_a"][index] 

        bat0_current_mean_hover = bat0_current_sum/len(bat0_not_landed_and_hovering_ts_indexes)
        bat1_current_mean_hover = bat1_current_sum/len(bat1_not_landed_and_hovering_ts_indexes)

        if bat0_current_mean_hover < self.ulog_config.get_threshold("battery_current_hover")[0]  or \
            bat0_current_mean_hover > self.ulog_config.get_threshold("battery_current_hover")[1]:
            tmp_dict={}
            tmp_dict[99999999]=bat0_current_mean_hover
            bat0_current_check_hover_listdict.append(tmp_dict)

        if bat1_current_mean_hover < self.ulog_config.get_threshold("battery_current_hover")[0] or \
            bat1_current_mean_hover > self.ulog_config.get_threshold("battery_current_hover")[1]:
            tmp_dict={}
            tmp_dict[99999999]=bat1_current_mean_hover
            bat1_current_check_hover_listdict.append(tmp_dict)
        
        return bat0_current_check_hover_listdict, bat1_current_check_hover_listdict

    def _check_5V(self, system_power): 
        bat_5V_err_listdict=[]

        for idx in range(len(system_power["voltage5v_v"])):  
            if system_power["voltage5v_v"][idx] < self.ulog_config.get_threshold("battery_5V"): 
                tmp_dict={}
                tmp_dict[system_power["timestamp"][idx]]=system_power["voltage5v_v"][idx]
                bat_5V_err_listdict.append(tmp_dict)
        return bat_5V_err_listdict

    def process_data(self):
        bat_status_dict={}
        if len(self.hover_ts) == 0 or \
            (self.ulog_config.drone_type == "astro" and self.is_blue):
            pass
        else: 
            bat0_voltage_check_listdict, bat1_voltage_check_listdict = self._check_voltage(self.bat0_dict,self.bat1_dict)
            bat0_current_check_listdict, bat1_current_check_listdict = self._check_current(self.bat0_dict,self.bat1_dict)
            bat0_current_at_hover_check_listdict, bat1_current_at_hover_check_listdict = self._check_current_at_hover(self.bat0_dict,self.bat1_dict)
            bat0_soc_check_listdict, bat1_soc_check_listdict, = self._check_soc(self.bat0_dict,self.bat1_dict)
            bat_5V_err_listdict = self._check_5V(self.system_power)

            if self.ulog_config.drone_type == "altax":
                log_fault_data = {}
        
                log_fault_data["log_combined_voltage"]=bat1_voltage_check_listdict    
                log_fault_data["log_combined_current"]=bat1_current_check_listdict
                log_fault_data["log_combined_current_at_hover"]=bat1_current_at_hover_check_listdict
                log_fault_data["log_combined_soc"] = bat1_soc_check_listdict
                log_fault_data["log_battery_5V"] = bat_5V_err_listdict
                if log_fault_data: 
                    self.log_output.append(log_fault_data)

                    bat_status_dict = self.process_log_review_result.display_to_ui(bat1_voltage_check_listdict, "disp_battery_voltage_v", bat_status_dict)
                    bat_status_dict = self.process_log_review_result.display_to_ui(bat1_current_check_listdict, "disp_battery_current_a", bat_status_dict)
                    bat_status_dict = self.process_log_review_result.display_to_ui(bat1_current_at_hover_check_listdict, "disp_battery_current_hover", bat_status_dict)
                    bat_status_dict = self.process_log_review_result.display_to_ui(bat1_soc_check_listdict, "disp_battery_remaining", bat_status_dict)
                    bat_status_dict = self.process_log_review_result.display_to_ui(bat_5V_err_listdict,"disp_battery_5V", bat_status_dict)
                    bat_status_dict["status"] = len(bat1_voltage_check_listdict)==0 and len(bat1_current_check_listdict)==0 and len(bat1_current_at_hover_check_listdict)==0 and len(bat1_soc_check_listdict)==0 and len(bat_5V_err_listdict)==0

                if len(bat1_current_check_listdict)>0: 
                    log_fault_data["log_combined_voltage"]=bat0_voltage_check_listdict
                    log_fault_data["log_combined_current"]=bat0_current_check_listdict
                    log_fault_data["log_combined_current_at_hover"]=bat0_current_at_hover_check_listdict
                    log_fault_data["log_combined_soc"] = bat0_soc_check_listdict
                    log_fault_data["log_battery_5V"] = bat_5V_err_listdict
                    self.log_output.append(log_fault_data)

                    bat_status_dict = self.process_log_review_result.display_to_ui(bat0_voltage_check_listdict, "disp_battery_voltage_v", bat_status_dict)
                    bat_status_dict = self.process_log_review_result.display_to_ui(bat0_current_check_listdict, "disp_battery_current_a", bat_status_dict)
                    bat_status_dict = self.process_log_review_result.display_to_ui(bat0_current_at_hover_check_listdict, "disp_battery_current_hover", bat_status_dict)
                    bat_status_dict = self.process_log_review_result.display_to_ui(bat0_soc_check_listdict, "disp_battery_remaining", bat_status_dict)
                    bat_status_dict = self.process_log_review_result.display_to_ui(bat_5V_err_listdict,"disp_battery_5V", bat_status_dict)
                    bat_status_dict["status"] = len(bat0_voltage_check_listdict)==0 and len(bat0_current_check_listdict)==0 and len(bat0_current_at_hover_check_listdict)==0 and len(bat0_soc_check_listdict)==0 and len(bat_5V_err_listdict)==0

            elif self.ulog_config.drone_type == "astro":
                combined_voltage_check_listdict = bat0_voltage_check_listdict + bat1_voltage_check_listdict 
                combined_current_check_listdict = bat0_current_check_listdict + bat1_current_check_listdict 
                combined_current_at_hover_check_listdict = bat0_current_at_hover_check_listdict + bat1_current_at_hover_check_listdict
                combined_soc_check_listdict = bat0_soc_check_listdict + bat1_soc_check_listdict

                log_fault_data = {}
                log_fault_data["log_battery_voltage_v"]=combined_voltage_check_listdict
                log_fault_data["log_battery_current_a"]=combined_current_check_listdict
                log_fault_data["log_battery_current_hover"]=combined_current_at_hover_check_listdict
                log_fault_data["log_battery_remaining"] = combined_soc_check_listdict
                log_fault_data["log_battery_5V"] = bat_5V_err_listdict
                self.log_output.append(log_fault_data)
                
                bat_status_dict = self.process_log_review_result.display_to_ui(combined_voltage_check_listdict, "disp_battery_voltage_v", bat_status_dict)
                bat_status_dict = self.process_log_review_result.display_to_ui(combined_current_check_listdict, "disp_battery_current_a", bat_status_dict)
                bat_status_dict = self.process_log_review_result.display_to_ui(combined_current_at_hover_check_listdict, "disp_battery_current_hover", bat_status_dict)
                bat_status_dict = self.process_log_review_result.display_to_ui(combined_soc_check_listdict,"disp_battery_remaining", bat_status_dict)
                bat_status_dict = self.process_log_review_result.display_to_ui(bat_5V_err_listdict,"disp_battery_5V", bat_status_dict)
                bat_status_dict["status"] = len(combined_voltage_check_listdict)==0 and len(combined_current_check_listdict)==0 and len(combined_current_at_hover_check_listdict)==0 and len(combined_soc_check_listdict)==0 and len(bat_5V_err_listdict)==0
        
        if bat_status_dict:
            return bat_status_dict
