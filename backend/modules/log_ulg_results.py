import sys
import os
import datetime
import numpy as np
import yaml
class LogUlgParsingResults: 
    def __init__(self, base_module_class):
        self.log_output = base_module_class.log_output
        self.drone_type = base_module_class.ulog_config.drone_type
        self.fw_version = base_module_class.ulog_config.fw_version
        self.is_blue = base_module_class.is_blue
        self.ui_display_keys = self._get_ui_display_keys()
        self.processing_mode = base_module_class.processing_mode
        self.hover_ts_window = base_module_class.hover_ts_window 
        self.movement_ts_window = base_module_class.movement_ts_window 
        self.fastforward_ts_window = base_module_class.fastforward_ts_window 
        
    def _docker_log(self, message, level="INFO"):
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        sys.stderr.write(f"{timestamp} {level} {message}\n")
        sys.stderr.flush()

    def _get_ui_display_keys(self):
        file_location = f"config/ulg_app_thr/app_log_keymap.yaml"
        with open(file_location, 'r') as file:
            return yaml.safe_load(file)

    def _convert_np_value(self, value):
        """Convert numpy values to native Python types"""
        if isinstance(value, (np.integer, np.floating)):
            return value.item()
        return value

    def _format_key(self, key):
        """Format keys - convert timestamps to seconds"""
        key = self._convert_np_value(key)
        if key != 99999999:
            return round(key/1000000, 2)
        return key

    def _format_value(self, value):
        """Format values to be more readable"""
        value = self._convert_np_value(value)
        if isinstance(value, float):
            return f"{value:.2f}"
        return str(value)

    def _process_list(self, data_list):
        """Process a list of dictionaries"""
        processed_list = []
        for item in data_list:
            if isinstance(item, dict):
                for k, v in item.items():
                    key = self._format_key(k)
                    value = self._format_value(v)
                    processed_list.append((key, value))
            else:
                processed_list.append(self.format_value(item))
        return processed_list

    def create_table_header(self, width1=12, width2=10):
        """Create a table header with given column widths"""
        header = f"{'Time(s)'.ljust(width1)} | {'Value'.ljust(width2)}\n"
        separator = f"{'-' * width1} | {'-' * width2}\n"
        return header + separator
    
    def _update_log_motion_ts_window(self, output): 
        # Format hover timestamps
        print("self.hover_ts_window, self.movement_ts_window, self.fastforward_ts_window")
        print(len(self.hover_ts_window), len(self.movement_ts_window), len(self.fastforward_ts_window))
        output += "Hover timestamps:\n"
        # print(self.hover_ts_window, self.movement_ts_window, self.fastforward_ts_window)
        for start, end in self.hover_ts_window:
            output += f"{start:.2f}\t{end:.2f}\n"
        output += "\n"

        # Format motion timestamps
        output += "Motion timestamps:\n"
        for start, end in self.movement_ts_window:
            output += f"{start:.2f}\t{end:.2f}\n"
        output += "\n"

        # Format fastforward timestamps
        output += "Fastforward timestamps:\n"
        for start, end in self.fastforward_ts_window:
            output += f"{start:.2f}\t{end:.2f}\n"
        output += "\n"

        return output
    
    def _format_output_single(self, ulg_result_dict):
        """Format the data structure for output"""
        output = ""
        
        if self.is_blue: 
            output += f"Log: {ulg_result_dict['filename']} | Drone Type: {self.drone_type} Blue | FW: {self.fw_version}\n\n"
        else:
            output += f"Log: {ulg_result_dict['filename']} | Drone Type: {self.drone_type} Black | FW: {self.fw_version}\n\n"
        
        ulg_result = ulg_result_dict['result'][0]
        
        if "error" in ulg_result_dict.keys():
            
            for key, value in ulg_result_dict["error"][0]["value"].items(): 
                output += f"-> {value}\n"
            output += "\n"

        output = self._update_log_motion_ts_window(output)

        for key, value in ulg_result.items():
            output += f"{str(self.ui_display_keys.get(key))}:\n"
            if isinstance(value, list):
                if not value:
                    output += "  PASS\n"  # Changed from "No faults recorded"
                else:
                    processed_data = self._process_list(value)
                    if len(processed_data) == 1 and isinstance(processed_data[0], tuple):
                        # Special case for single timestamp-value pair
                        timestamp, val = processed_data[0]
                        if timestamp == 99999999:
                            output += f"  Value: {val}\n"
                        else:
                            output += "  " + self.create_table_header()
                            output += f"  {str(timestamp).ljust(12)} | {str(val).ljust(10)}\n"
                    else:
                        # Multiple timestamp-value pairs
                        if any(isinstance(item, tuple) for item in processed_data):
                            output += "  " + self.create_table_header()
                            for item in processed_data:
                                if isinstance(item, tuple):
                                    timestamp, val = item
                                    output += f"  {str(timestamp).ljust(12)} | {str(val).ljust(10)}\n"
                                else:
                                    output += f"  {item}\n"
                output += "\n"  # Add extra line between parameters
            else:
                output += f"  {value}\n\n"
        
        return output


    def _format_output_batchdata(self, ulg_result_dict):
        """Format a single ULG result dictionary with statistics for each key"""
        output = ""
        
        # Add log file name
        if self.is_blue: 
            output += f"Log: {ulg_result_dict['filename']} | Drone Type: {self.drone_type} Blue | FW: {self.fw_version}\n\n"
        else:
            output += f"Log: {ulg_result_dict['filename']} | Drone Type: {self.drone_type} Black | FW: {self.fw_version}\n\n"        
        
        # Process results
        ulg_result = ulg_result_dict['result']
        
        if "error" in ulg_result_dict.keys() and ulg_result_dict["error"] :   
            for key, value in ulg_result_dict["error"]["value"].items(): 
                output += f"-> {value}\n"
            output += "\n"
        
        print("hover ts_window", self.hover_ts_window)
        print("motion ts_window", self.movement_ts_window)
        print("fastforward ts_window", self.fastforward_ts_window)

        output = self._update_log_motion_ts_window(output)
        for data in ulg_result:
            if isinstance(data, dict):
                for key, values in data.items():
                    if len(values) > 0:  # Only process non-empty lists
                        output += f"{str(self.ui_display_keys.get(key, key))}:\n"
                        
                        # Create a list of (timestamp, value) pairs
                        timestamp_value_pairs = []
                        for item in values:
                            if isinstance(item, dict):
                                for timestamp, value in item.items():
                                    try:
                                        # Convert timestamp to seconds
                                        ts = float(str(timestamp).split('(')[1].split(')')[0]) / 1000000
                                        val = float(str(value).split('(')[1].split(')')[0])
                                        timestamp_value_pairs.append((ts, val))
                                    except (IndexError, ValueError):
                                        try:
                                            ts = float(str(timestamp)) / 1000000
                                            val = float(value)
                                            timestamp_value_pairs.append((ts, val))
                                        except ValueError:
                                            continue
                        
                        if timestamp_value_pairs:
                            # Find max value and its timestamp
                            max_val = max(timestamp_value_pairs, key=lambda x: x[1])
                            max_count = sum(1 for x in timestamp_value_pairs if x[1] == max_val[1])
                            
                            # Find min value and its timestamp
                            min_val = min(timestamp_value_pairs, key=lambda x: x[1])
                            min_count = sum(1 for x in timestamp_value_pairs if x[1] == min_val[1])
                            
                            # Calculate mean
                            mean_val = sum(v for _, v in timestamp_value_pairs) / len(timestamp_value_pairs)
                            
                            # Format output
                            output += f"  Max: {max_val[1]:.2f} at {max_val[0]:.2f}s (count: {max_count})\n"
                            output += f"  Min: {min_val[1]:.2f} at {min_val[0]:.2f}s (count: {min_count})\n"
                            output += f"  Mean: {mean_val:.2f}\n"
                            output += "\n"
        
        return output
    
    def _log_results_from_single_ulg(self, ulg_result_dict): 
        directory = "logs/ulog_parser_app_report/"
        if not os.path.exists(directory):
            os.makedirs(directory)
        
        current_datetime = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        file_name = directory + self.drone_type + "_" + current_datetime + ".txt"

        with open(file_name, 'a') as file:
            file.write("="*50 + "\n\n")    
            formatted_output = self._format_output_single(ulg_result_dict)
            file.write(formatted_output)
            file.write("="*50 + "\n")

    def _log_results_from_batch_ulg(self, batch_ulg_results):
        directory = "logs/ulog_parser_app_report/"
        if not os.path.exists(directory):
            os.makedirs(directory)
        
        current_datetime = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        file_name = directory + self.drone_type + "_" + self.processing_mode + "_" + current_datetime + ".txt"

        with open(file_name, 'a') as file:
            file.write("="*50 + "\n\n")
            # format output to display in txt file
            for ulg_result_dict in batch_ulg_results:
                formatted_output = self._format_output_batchdata(ulg_result_dict)  # Pass individual dict
                file.write(formatted_output)
            file.write("="*50 + "\n\n")

    def log_data_to_txt(self, ulg_err_dict=None, batch_ulg_results=None):
        if self.processing_mode == "single": 
            self._log_results_from_single_ulg(ulg_err_dict)
        elif self.processing_mode == "batch":
                self._log_results_from_batch_ulg(batch_ulg_results)
            
