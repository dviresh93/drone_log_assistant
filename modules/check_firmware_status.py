class FirmwareInfo: 
    def __init__(self, *args, **kwargs):
        self.ulog_config = kwargs.get("ulog_config")
    
    def _check_fw(self):    
        if self.ulog_config.fw_version in self.ulog_config.get_threshold("fw_version"): 
            return True, self.ulog_config.fw_version
        else: 
            return False, self.ulog_config.fw_version
    
    def fw_ok(self):
        fw_dict={}
        status, value = self._check_fw()

        fw_dict["status"] = status
        fw_dict["value_status"] = {
            "Firmware version":status
        }

        fw_dict["value"] = {
            "Firmware version":value
        }
        
        return fw_dict