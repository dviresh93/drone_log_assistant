import yaml

class ProcessLogReviewResult: 
    def __init__(self, *args, **kwargs):
        self.ulog_config = kwargs.get("ulog_config")
        self.param_diff_map = self._get_param_diff_map()

    def _load_firmware_db(self):
        file_location = f"config/ulg_app_thr/display_key_map.yaml"
        with open(file_location, 'r') as file:
            return yaml.safe_load(file)
        
    def display_to_ui(self, listdict, key, dict_to_display):
        display_key_map = self._load_firmware_db()
        threshold = self.ulog_config.get_threshold(key)
        
        # Format the threshold to remove brackets and quotes
        if isinstance(threshold, list):
            if len(threshold) > 1:
                # Check if the second element is also a list/tuple
                if isinstance(threshold[1], (list, tuple)):
                    threshold_str = f"{threshold[0]} {', '.join(str(x) for x in threshold[1])}"
                else:
                    # Handle case where second element is a single value
                    threshold_str = f"{threshold[0]} {threshold[1]}"
            else:
                # Handle single value in list
                threshold_str = str(threshold[0]).strip("[]'")
        else:
            # Handle case where threshold is a single value (int, float, etc)
            threshold_str = str(threshold).strip("[]'")
        
        display_key = f"{display_key_map.get(key)} | {threshold_str}"
        
        # Rest of the function remains the same
        if "value_status" not in dict_to_display:
            dict_to_display["value_status"] = {}
        if "value" not in dict_to_display:
            dict_to_display["value"] = {}
        
        dict_to_display["value_status"].update({display_key: len(listdict) == 0})
        
        aggregated_values = []
        for d in listdict:
            for ts, value in d.items():
                aggregated_values.append(f"  ts: {round(ts/1000000,2)}, value: {value}")
        
        if aggregated_values:
            formatted_values = "\n".join(aggregated_values)
            dict_to_display["value"].update({display_key: formatted_values})
        else:
            dict_to_display["value"].update({display_key: "Values Within Thresholds"})
        
        return dict_to_display
    
    def _get_param_diff_map(self):
        param_diff_status_dict={
            "critical": "Flight critical params changed! Please review params in detail", 
            "warning-underconfig-mods": "Flight critical params good. Only expected flight-params, userconfig-params changed", 
            "warning": "Flight critical params good. Only expected flight-params changed",
            "underconfig-mods": "Flight critical params good. Only userconfig-params changed",
            "unknown-params-changed": "Not critical, but some params in current flight are not present in ff-prod params",
            "identical": "Params in current log, are completely identical to production log"
        }

        return param_diff_status_dict
