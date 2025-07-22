from pyulog import ULog
import os 
import yaml
import datetime
from modules.health_check.base_health_check import BaseHealthCheck

class ParamDiff(BaseHealthCheck):
    def get_required_topics(self):
        return []  # No topics required as we use params_from_ulog directly

    def __init__(self, base_module_class):
        super().__init__(base_module_class)
        self.ulog_config = base_module_class.ulog_config
        self.process_log_review_result = base_module_class.process_log_review_result
        self.log_output = base_module_class.log_output
        self.param_diff_config_dict={}
        self.last_generated_file = None
        self.app_config = self._load_app_config()

    def _load_app_config(self):
        """Load application configuration"""
        try:
            app_config_path = "config/ulg_app_thr/app_config.yaml"
            with open(app_config_path, 'r') as stream:
                return yaml.safe_load(stream)
        except Exception as e:
            print(f"Warning: Could not load app config, using defaults: {str(e)}")
            return {"param_diff_level": "processed"}  # Default to processed mode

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
        
        try:
            prod_ulog_file_object=None
            with open(prod_log_file_name, 'rb') as prod_log_file:
                prod_ulog_file_object = ULog(prod_log_file)
            return prod_ulog_file_object.initial_parameters
        except FileNotFoundError:
            print(f"Warning: Production log not found: {prod_log_file_name}")
            return {}  # Return empty dict if production log not found
        except Exception as e:
            print(f"Warning: Error loading production log {prod_log_file_name}: {str(e)}")
            return {}  # Return empty dict if production log can't be loaded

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
                    elif self.ulog_config.drone_type == "altax" and key=="MAV_1_CONFIG" and current_params[key] in (0, 102): # SB006 is for this prasm 
                        param_diff_dict["changed"]["critical"][key] = param_diff_dict["changed"][category].pop(key)
                    elif self.ulog_config.drone_type == "astro" and key=="MAV_1_CONFIG" and current_params[key] in (0, 102): # SB006 is for this prasm 
                        param_diff_dict["changed"]["noncritical"][key] = param_diff_dict["changed"][category].pop(key)
                else:
                    param_diff_dict["unchanged"][category][key] = [current_params[key]]

        return param_diff_dict

    def _get_raw_param_diff(self):
        """Generate raw parameter diff for line-by-line comparison"""
        current_params = self.ulog_config.params_from_ulog
        ff_prod_params = self._get_ffprod_params()
        
        # If no production params available, compare against empty set
        if not ff_prod_params:
            print("Warning: No production parameters available for comparison")
        
        # Get all parameter names and sort them
        all_param_names = set(current_params.keys()) | set(ff_prod_params.keys())
        sorted_params = sorted(all_param_names)
        
        raw_diff_list = []
        
        for param_name in sorted_params:
            current_value = current_params.get(param_name)
            production_value = ff_prod_params.get(param_name)
            
            if current_value is not None and production_value is not None:
                # Parameter exists in both
                if current_value == production_value:
                    status = "same"
                else:
                    # Check if values are numerically similar
                    try:
                        curr_num = float(current_value)
                        prod_num = float(production_value)
                        diff = abs(curr_num - prod_num)
                        avg_magnitude = (abs(curr_num) + abs(prod_num)) / 2
                        relative_diff = diff / avg_magnitude if avg_magnitude > 0 else diff
                        
                        status = "modified" if relative_diff < 0.1 else "different"
                    except (ValueError, TypeError):
                        status = "different"
            elif current_value is not None:
                # Only in current log
                status = "left-only"
                production_value = None
            else:
                # Only in production log
                status = "right-only"
                current_value = None
            
            raw_diff_list.append({
                "name": param_name,
                "current_value": current_value,
                "production_value": production_value,
                "status": status
            })
        
        return raw_diff_list

    def _log_param_diff(self, param_diff_dict):
        try:
            output_dir = "logs/param_diff_log"
            datetime_now = datetime.datetime.now().strftime("%y-%m-%d-%H-%M")

            file_name = "paramdiff_" + self.ulog_config.ulog_file_name + "_" + self.ulog_config.drone_type + "_" + self.ulog_config.fw_version + "_" + datetime_now + ".txt"
            
            os.makedirs(output_dir, exist_ok=True)
            file_path = os.path.join(output_dir, file_name)
            print(f"Attempting to write to file: {file_path}")
            
            def create_header(title, char='='):
                return f"\n{title}\n{char * len(title)}\n"
                
            def create_changed_table_header():
                return (f"{'Parameter':<30} | {'Current Value':<20} | {'Default Value':<20}\n"
                    f"{'-' * 30} | {'-' * 20} | {'-' * 20}\n")
                    
            def create_unchanged_table_header():
                return (f"{'Parameter':<30} | {'Value':<20}\n"
                    f"{'-' * 30} | {'-' * 20}\n")
            
            with open(file_path, "w") as f:
                # Write Changed Parameters
                f.write(create_header("CHANGED PARAMETERS"))
                
                for category in ["critical", "noncritical", "userconfig"]:
                    if param_diff_dict["changed"][category]:
                        f.write(create_header(f"Changed {category} parameters", '-'))
                        f.write(create_changed_table_header())
                        
                        for param, values in sorted(param_diff_dict["changed"][category].items()):
                            current_val, default_val = values
                            f.write(f"{param:<30} | {str(current_val):<20} | {str(default_val):<20}\n")
                        f.write("\n")
                
                # Write Unchanged Parameters
                f.write(create_header("UNCHANGED PARAMETERS"))
                
                for category in ["critical", "noncritical", "userconfig"]:
                    if param_diff_dict["unchanged"][category]:
                        f.write(create_header(f"Unchanged {category} parameters", '-'))
                        f.write(create_unchanged_table_header())
                        
                        for param, values in sorted(param_diff_dict["unchanged"][category].items()):
                            f.write(f"{param:<30} | {str(values[0]):<20}\n")
                        f.write("\n")
                
                # Write Unknown Parameters
                if param_diff_dict["unknown"]:
                    f.write(create_header("UNKNOWN PARAMETERS"))
                    f.write(create_unchanged_table_header())
                    
                    for param, values in sorted(param_diff_dict["unknown"].items()):
                        f.write(f"{param:<30} | {str(values[0]):<20}\n")
                    f.write("\n")

            print(f"Successfully wrote parameter differences to {file_path}")
            self.last_generated_file = file_path
            return file_path
            
        except Exception as e:
            print(f"Error in _log_param_diff: {str(e)}")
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
        
        # Check app config for display mode
        param_diff_level = self.app_config.get("param_diff_level", "processed")
        
        if param_diff_level == "raw":
            # Raw mode - return line-by-line diff data
            raw_diff_list = self._get_raw_param_diff()
            
            # Count different types for status
            different_count = len([p for p in raw_diff_list if p["status"] in ["different", "modified"]])
            unknown_count = len([p for p in raw_diff_list if p["status"] in ["left-only", "right-only"]])
            
            param_diff_ui_dict = {
                "status": different_count == 0,  # Pass if no differences
                "value-status": different_count == 0,
                "value": {
                    "param_diff_mode": "raw",
                    "raw_diff_data": raw_diff_list,
                    "summary": {
                        "total_params": len(raw_diff_list),
                        "same": len([p for p in raw_diff_list if p["status"] == "same"]),
                        "modified": len([p for p in raw_diff_list if p["status"] == "modified"]),
                        "different": len([p for p in raw_diff_list if p["status"] == "different"]),
                        "unknown": unknown_count
                    }
                }
            }
            
            return param_diff_ui_dict
        
        else:
            # Processed mode - use existing logic
            param_diff_computed_dict = self._get_param_diff()
            self._log_param_diff(param_diff_computed_dict)

            param_diff_status = self._process_computed_param_diff(param_diff_computed_dict)

            param_diff_ui_dict={}
            param_diff_ui_dict["status"] = len(param_diff_computed_dict["changed"]["critical"]) == 0
            param_diff_ui_dict["value-status"] = len(param_diff_computed_dict["changed"]["critical"]) == 0
            
            changed_params=[]
            for key in param_diff_computed_dict["changed"]["critical"].keys(): 
                tmp_dict={}
                tmp_dict[key] = param_diff_computed_dict["changed"]["critical"][key]
                changed_params.append(tmp_dict) 

            
            param_diff_ui_dict["value"] = {
                "param_diff_mode": "processed",
                "Param diff (current vs ff-production)" : self.process_log_review_result.param_diff_map[param_diff_status]+" "+str(changed_params)
            }

            if self.last_generated_file:
                param_diff_ui_dict["value"]["Download Report"] = self.last_generated_file

            return param_diff_ui_dict
