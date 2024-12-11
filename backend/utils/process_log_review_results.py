import yaml

class ProcessLogReviewResult: 
    def __init__(self, *args, **kwargs):
        self.ulog_config = kwargs.get("ulog_config")
        self.param_diff_map = self._get_param_diff_map()

    def _load_firmware_db(self):
        file_location = f"config/ulg_app_thr/display_key_map.yaml"
        with open(file_location, 'r') as file:
            return yaml.safe_load(file)

    # I made this to improve the readability of timestamps in UI, but this is turning out to be more 
    # confusing, so not using this anymore 
    def _usec_to_min(self, dictarr): 
        processed_dict = {}
        for dict_val in dictarr:
            for key, value in dict_val.items():
                # Convert microseconds to total seconds
                total_seconds = int(key) / 1_000_000  # Ensure key is int
                minutes = int(total_seconds // 60)
                seconds = int(total_seconds % 60)
                milliseconds = int((total_seconds % 1) * 1000)
                
                # Format as minutes.seconds.milliseconds
                key_formatted = f"{minutes}.{seconds:02d}.{milliseconds:03d}"
                processed_dict[key_formatted] = value  # Ensure value is int
        return processed_dict 

    # not really sure how is this getting used, keeping it here for now, but can obsolete 
    # in the future i think 
    def _get_min_max(self, listdict):
        min_value = float('inf')
        max_value = float('-inf')
        min_ts = 0
        max_ts = 0
        for d in listdict:
            for ts, value in d.items():
                if value < min_value:
                    min_value = value
                    min_ts = ts
                if value > max_value:
                    max_value = value
                    max_ts = ts
        
        min_ts_formatted = self._usec_to_min([{min_ts: min_value}])
        max_ts_formatted = self._usec_to_min([{max_ts: max_value}])
        
        return {
            "min": {"value": int(min_value), "ts": min_ts_formatted},
            "max": {"value": int(max_value), "ts": max_ts_formatted}
        }
        
    def display_to_ui(self, listdict, key, dict_to_display):

        display_key_map = self._load_firmware_db()
        display_key = str(display_key_map.get(key)) +" | " + str(self.ulog_config.get_threshold(key))
        # Initialize the dictionary if it doesn't exist
        if "value_status" not in dict_to_display:
            dict_to_display["value_status"] = {}
        if "value" not in dict_to_display:
            dict_to_display["value"] = {}

        # Append or update the value_status
        dict_to_display["value_status"].update({display_key : len(listdict) == 0})
        
        # Aggregate values
        aggregated_values = []
        for d in listdict:
            for ts, value in d.items():
                aggregated_values.append(f"  ts: {round(ts/1000000,2)}, value: {value}")
        
        # Format aggregated values into a more readable format
        if aggregated_values:
            formatted_values = "\n".join(aggregated_values)
            dict_to_display["value"].update({display_key : formatted_values})
        else: 
            dict_to_display["value"].update({display_key : "values are within the thresholds"})
        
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
