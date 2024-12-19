class FirmwareInfo: 
    def __init__(self, base_module_class):
        self.ulog_config = base_module_class.ulog_config
        self.process_log_review_result = base_module_class.process_log_review_result
    
    def _check_fw(self):  
        fw_info_listdict = []  
        display_dronetype_fw_versio = str(self.ulog_config.fw_version)+" , "+str(self.ulog_config.drone_type)
        if self.ulog_config.fw_version not in self.ulog_config.get_threshold("fw_version"): 
            fw_info_dict = {}
            fw_info_dict[99999999]= display_dronetype_fw_versio
            fw_info_listdict.append(fw_info_dict)
            return False, fw_info_listdict
        else: 
            return True, display_dronetype_fw_versio
    
    def process_data(self):
        fw_dict = {}
        status, fw_info_listdict = self._check_fw()
        print(fw_info_listdict)
        if not status: 
            fw_dict.update(self.process_log_review_result.display_to_ui(fw_info_listdict, "fw_version"))
        else: 
            fw_dict["value_status"] =  status
            fw_dict["value"] =  {fw_info_listdict:"No action Needed"}
        fw_dict["status"] = status 
        return fw_dict