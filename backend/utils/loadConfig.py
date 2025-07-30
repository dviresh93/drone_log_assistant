import argparse
import yaml

class LoadConfig:
    def __init__(self, *args, **kwargs):
        self.ulog_file_object = kwargs.get("ulog_file_object")
        self.ulog_file_name = kwargs.get("ulog_file_name")
        self.params_from_ulog = self._get_params_from_ulog()
        self.drone_type, self.fw_version = self._get_info()        
        self.log_threshold_db = self._load_thresholds()
        
    
    def _load_firmware_db(self):
        file_location = f"config/ulg_app_thr/fw_db.yaml"
        with open(file_location, 'r') as file:
            return yaml.safe_load(file)

    def _load_thresholds(self):
        if self.drone_type is None: 
            return None
            
        file_location = f"config/drone_thresholds/{self.drone_type}.yaml"
        with open(file_location, 'r') as file:
            return yaml.safe_load(file)
    
    def _get_info(self):
        try:
            key = self.ulog_file_object.msg_info_dict["ver_sw"]  # gets the git sha
            fw_db = self._load_firmware_db()
            config_details=fw_db.get(key, None)
            if config_details is None: 
                return None, None
            
            return config_details[0], config_details[1]
        except Exception as e:
            return None, None
    
    def _get_params_from_ulog(self):
        # Extract parameters
        return self.ulog_file_object.initial_parameters
        

    def get_threshold(self, key):
        return self.log_threshold_db.get(key)