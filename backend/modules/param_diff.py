from pyulog import ULog
import os 
import yaml
import datetime

class ParamDiff(): 
    def __init__(self,base_module_class):
        self.ulog_config = base_module_class.ulog_config
        self.process_log_review_result = base_module_class.process_log_review_result
        self.param_diff_config_dict={}
        self.last_generated_file = None
    
    def _load_param_config(self):
        # Read YAML file
        data_loaded = None
        directory = "config/ulg_app_thr/"
        filename = self.ulog_config.drone_type+"_"+"param_diff_config.yaml"
        
        with open(directory+filename, 'r') as stream:
            data_loaded = yaml.safe_load(stream)
        self.param_diff_config_dict["ignore_params"] = data_loaded["ignore_params"]
        self.param_diff_config_dict["important_params"] = data_loaded["important_params"]
        self.param_diff_config_dict["important_params_userconfig"] = data_loaded["important_params_userconfig"]

    def _get_ffprod_params(self):
        directory="config/prod_logs/"
        # log file name
        prod_log_file_name="config/prod_logs/"+self.ulog_config.drone_type+"-"+self.ulog_config.fw_version+"-ffprod.ulg"
        prod_ulog_file_object=None
        with open(prod_log_file_name, 'rb') as prod_log_file:
            prod_ulog_file_object = ULog(prod_log_file)
        return prod_ulog_file_object.initial_parameters

    def _get_param_diff(self):
        current_params = self.ulog_config.params_from_ulog
        ff_prod_params = self._get_ffprod_params()

        param_diff_dict = {
            "changed": {"critical": {}, "noncritical": {}, "userconfig": {}},
            "unchanged": {"critical": {}, "noncritical": {}, "userconfig": {}},
            "unknown": {}
        }

        for key, value in current_params.items():
            if key not in ff_prod_params:
                param_diff_dict["unknown"][key] = [value]
            elif key not in self.param_diff_config_dict["ignore_params"]:
                
                if key in self.param_diff_config_dict["important_params_userconfig"]:
                    category = "userconfig"
                elif key in self.param_diff_config_dict["important_params"]:
                    category = "noncritical"
                else:
                    category = "critical"


                if current_params[key] != ff_prod_params[key]:
                    param_diff_dict["changed"][category][key] = [current_params[key], ff_prod_params[key]]
                    if category == "noncritical" and current_params[key] == 0.0:
                        param_diff_dict["changed"]["critical"][key] = param_diff_dict["changed"][category].pop(key)
                else:
                    param_diff_dict["unchanged"][category][key] = [current_params[key]]

        return param_diff_dict

    import os

    # def _log_param_diff(self, param_diff_dict):
    #     # Write the changed and unchanged params to a text file
    #     output_dir = "logs/param_diff_log"
    #     # Get the current datetime - this is using time from the server - so time is in GMT ( last part in file name)
    #     datetime_now = self.ulog_config.drone_type+"_"+datetime.datetime.now().strftime("%y-%m-%d-%H-%M")
    #     file_name = "paramdiff_"+self.ulog_config.ulog_file_name+"_"+self.ulog_config.drone_type+"_"+self.ulog_config.fw_version+"_"+datetime_now+".txt"
        
    #     os.makedirs(output_dir, exist_ok=True)
        
    #     with open(f"{output_dir}/{file_name}", "w") as f:
    #         for param_state in ["changed", "unchanged", "unknown"]:
    #             f.write(f"{param_state.upper()} PARAMETERS:\n\n")
                
    #             if param_state in ["changed", "unchanged"]:
    #                 for category in ["critical", "noncritical", "userconfig"]:
    #                     f.write(f"{param_state.capitalize()} {category} parameters:\n")
    #                     for param, values in param_diff_dict[param_state][category].items():
    #                         if param_state == "changed":
    #                             f.write(f"- {param}: {values[0]} -> {values[1]}\n")
    #                         else:  # unchanged
    #                             f.write(f"- {param}: {values[0]}\n")
    #                     f.write("\n")
    #             else:  # unknown
    #                 for param, values in param_diff_dict[param_state].items():
    #                     f.write(f"- {param}: {values[0]}\n")
    #             f.write("\n")

    #     print(f"Parameter differences logged to {output_dir}/param_diff.txt")

    def _log_param_diff(self, param_diff_dict):
        try:
            output_dir = "logs/param_diff_log"
            datetime_now = self.ulog_config.drone_type+"_"+datetime.datetime.now().strftime("%y-%m-%d-%H-%M")
            file_name = "paramdiff_"+self.ulog_config.ulog_file_name+"_"+self.ulog_config.drone_type+"_"+self.ulog_config.fw_version+"_"+datetime_now+".txt"
            
            os.makedirs(output_dir, exist_ok=True)
            
            file_path = os.path.join(output_dir, file_name)
            print(f"Attempting to write to file: {file_path}")  # Debug log
            
            with open(file_path, "w") as f:
                for param_state in ["changed", "unchanged", "unknown"]:
                    f.write(f"{param_state.upper()} PARAMETERS:\n\n")
                    if param_state in ["changed", "unchanged"]:
                        for category in ["critical", "noncritical", "userconfig"]:
                            f.write(f"{param_state.capitalize()} {category} parameters:\n")
                            for param, values in param_diff_dict[param_state][category].items():
                                if param_state == "changed":
                                    f.write(f"- {param}: {values[0]} -> {values[1]}\n")
                                else:  # unchanged
                                    f.write(f"- {param}: {values[0]}\n")
                            f.write("\n")
                    else:  # unknown
                        for param, values in param_diff_dict[param_state].items():
                            f.write(f"- {param}: {values[0]}\n")
                    f.write("\n")

            print(f"Successfully wrote parameter differences to {file_path}")  # Debug log
            self.last_generated_file = file_path
            return file_path
            
        except Exception as e:
            print(f"Error in _log_param_diff: {str(e)}")  # Debug log
            return None


    def _process_computed_param_diff(self, param_diff_computed_dict): 
        status=None
        if len(param_diff_computed_dict["changed"]["critical"]) > 0:
            status="critical"
        elif len(param_diff_computed_dict["changed"]["noncritical"])>0 and\
            len(param_diff_computed_dict["changed"]["userconfig"])>0:
            status="warning-underconfig-mods"
        elif len(param_diff_computed_dict["changed"]["noncritical"])>0:
            status="warning"
        elif len(param_diff_computed_dict["changed"]["userconfig"])>0: 
            status="userconfig-mods"
        elif len(param_diff_computed_dict["unknown"])>0: 
            status="unknown-params-changed"
        else: 
            status="identical"
        
        return status

    def process_data(self):
        actuator_status_dict={} 
        self._load_param_config()
        param_diff_computed_dict = self._get_param_diff()
        self._log_param_diff(param_diff_computed_dict)

        param_diff_status = self._process_computed_param_diff(param_diff_computed_dict)

        param_diff_ui_dict={}
        param_diff_ui_dict["status"] = len(param_diff_computed_dict["changed"]["critical"]) == 0
        param_diff_ui_dict["value-status"] = len(param_diff_computed_dict["changed"]["critical"]) == 0
        
        changed_params=[]
        for key in param_diff_computed_dict["changed"]["critical"].keys(): 
            changed_params.append(key) 

        
        param_diff_ui_dict["value"] = {
            "Param diff (current vs ff-production)" : self.process_log_review_result.param_diff_map[param_diff_status]+" "+str(changed_params)
        }

        # Only add the download option if we have a file
        if self.last_generated_file:
            param_diff_ui_dict["value"]["Download Report"] = self.last_generated_file

        return param_diff_ui_dict
