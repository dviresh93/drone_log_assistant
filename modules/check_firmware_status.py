class FirmwareInfo: 
    def __init__(self, *args, **kwargs):
        self.ards = args
        self.kwargs = kwargs 
        self.ulog_file_object = kwargs.get('ulog_file_object')
        self.fw_dict = {}
    def check_fw(self):
        version = self.ulog_file_object.get_version_info_str()
        
        if version == 'v1.4.0' or version == 'v1.3.6':
            return True, version
        else: 
            return False, version
    
    def fw_ok(self):
        # print(self.check_fw())
        status, value = self.check_fw()
        
        self.fw_dict["status"] = status
        self.fw_dict["value"] = {"fw ver":value}
        return self.fw_dict
    