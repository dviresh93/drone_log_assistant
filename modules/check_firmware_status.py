from utils.process_log_review_results import ProcessLogReviewResult

class FirmwareInfo: 
    def __init__(self, *args, **kwargs):
        self.ulog_config = kwargs.get("ulog_config")
    
    def _check_fw(self):  
        fw_info_listdict = []  
        if self.ulog_config.fw_version not in self.ulog_config.get_threshold("fw_version"): 
            fw_info_dict = {}
            fw_info_dict[99999999]=self.ulog_config.fw_version
            fw_info_listdict.append(fw_info_dict)
            return False, fw_info_listdict
        else: 
            return True, self.ulog_config.fw_version

    def fw_ok(self):
        #@TODO: this is hacked for now, need to think of a better way to handle this   
        process_log_review_result = ProcessLogReviewResult(ulog_config=self.ulog_config)
        fw_dict={}
        status, fw_info_listdict = self._check_fw()
        
        if not status: 
            fw_dict.update(process_log_review_result.display_to_ui(fw_info_listdict, "fw_version"))
        else: 
            fw_dict["value_status"] =  status
            fw_dict["value"] =  {fw_info_listdict:"No action Needed"}
        fw_dict["status"] = status 
        return fw_dict