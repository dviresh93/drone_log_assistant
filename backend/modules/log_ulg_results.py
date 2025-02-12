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
        # Initialize empty windows instead of taking from base_module_class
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
                processed_list.append(self._format_value(item))
        return processed_list

    def create_table_header(self, width1=12, width2=10):
        """Create a table header with given column widths"""
        header = f"{'Time(s)'.ljust(width1)} | {'Value'.ljust(width2)}\n"
        separator = f"{'-' * width1} | {'-' * width2}\n"
        return header + separator

    def _update_log_motion_ts_window(self, output): 
        # Format hover timestamps only if they exist
        if self.hover_ts_window:
            output += "Hover timestamps:\n"
            for start, end in self.hover_ts_window:
                output += f"{start:.2f}\t{end:.2f}\n"
            output += "\n"

        # Format motion timestamps only if they exist
        if self.movement_ts_window:
            output += "Motion timestamps:\n"
            for start, end in self.movement_ts_window:
                output += f"{start:.2f}\t{end:.2f}\n"
            output += "\n"

        # Format fastforward timestamps only if they exist
        if self.fastforward_ts_window:
            output += "Fastforward timestamps:\n"
            for start, end in self.fastforward_ts_window:
                output += f"{start:.2f}\t{end:.2f}\n"
            output += "\n"

        return output

    def _extract_timestamps_from_result(self, result_data):
        """Extract timestamps from the result data"""
        def process_timestamps(data_list):
            timestamps = []
            for item in data_list:
                if isinstance(item, dict):
                    for ts, val in item.items():
                        try:
                            ts = float(str(ts).split('(')[1].split(')')[0]) / 1000000
                            val = float(str(val).split('(')[1].split(')')[0]) / 1000000
                            timestamps.append((ts, val))
                        except (IndexError, ValueError):
                            continue
            return sorted(timestamps)

        self.hover_ts_window = []
        self.movement_ts_window = []
        self.fastforward_ts_window = []

        for data in result_data:
            if isinstance(data, dict):
                for key, values in data.items():
                    if 'hover_timestamps' in key:
                        self.hover_ts_window.extend(process_timestamps(values))
                    elif 'motion_timestamps' in key:
                        self.movement_ts_window.extend(process_timestamps(values))
                    elif 'fastforward_timestamps' in key:
                        self.fastforward_ts_window.extend(process_timestamps(values))

    def _format_output_batchdata(self, ulg_result_dict):
        """Format a single ULG result dictionary with statistics for each key"""
        self.reset_log_data()  # Reset data structures for each log
        output = ""
        invalid_data_in_ulg = False

        # if "error" in ulg_result_dict.keys() and ulg_result_dict["error"]["value"]:            for key, value in ulg_result_dict["error"]["value"].items():
        #     if key == "Invalid FW" or key == "No vehicle pos data":
        #         output += f"-> {value}\n"
        #         output += "\n"
        #         invalid_data_in_ulg = True
        #         break 
        
        if not invalid_data_in_ulg: 
            # Add log file name
            if self.is_blue: 
                output += f"Log: {ulg_result_dict['filename']} | Drone Type: {self.drone_type} Blue | FW: {self.fw_version}\n\n"
            else:
                output += f"Log: {ulg_result_dict['filename']} | Drone Type: {self.drone_type} Black | FW: {self.fw_version}\n\n"        
            
            # Process results
            ulg_result = ulg_result_dict['result']
            
            # Extract timestamps from this specific log file
            output = self._update_log_motion_ts_window(output)
            
            if "error" in ulg_result_dict.keys() and ulg_result_dict["error"]["value"]:
                output = self._update_log_error_messages(output, ulg_result_dict['error'])

            for data in ulg_result:
                if isinstance(data, dict):
                    for key, values in data.items():
                        if len(values) > 0:  # Only process non-empty lists
                            output += f"{str(self.ui_display_keys.get(key, key))}:\n"
                            
                            # Special handling for ESC failures
                            if key.startswith('log_esc') and key.endswith('_failure'):
                                unique_failures = set()
                                for item in values:
                                    if isinstance(item, dict):
                                        for _, value in item.items():
                                            unique_failures.add(value)
                                if unique_failures:
                                    output += f"  Unique failure codes: {', '.join(map(str, sorted(unique_failures)))}\n\n"
                                else:
                                    output += "  No failures detected\n\n"
                                continue

                            # Process each value independently for this log file
                            timestamp_value_pairs = []
                            for item in values:
                                if isinstance(item, dict):
                                    for timestamp, value in item.items():
                                        try:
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
                                # Calculate statistics for this specific log file's data
                                max_val = max(timestamp_value_pairs, key=lambda x: x[1])
                                max_count = sum(1 for x in timestamp_value_pairs if x[1] == max_val[1])
                                min_val = min(timestamp_value_pairs, key=lambda x: x[1])
                                min_count = sum(1 for x in timestamp_value_pairs if x[1] == min_val[1])
                                mean_val = sum(v for _, v in timestamp_value_pairs) / len(timestamp_value_pairs)
                                
                                output += f"  Max: {max_val[1]:.2f} at {max_val[0]:.2f}s (count: {max_count})\n"
                                output += f"  Min: {min_val[1]:.2f} at {min_val[0]:.2f}s (count: {min_count})\n"
                                output += f"  Mean: {mean_val:.2f}\n"
                                output += "\n"
        return output

    def _update_log_error_messages(self, output, err_dict): 
        # Remove debug print statements
        for key, error in err_dict['value'].items():
            # Handle both dictionary and string error messages
            output += f"{key}: {error}\n"
            output += "\n"
        return output 
        
    def _format_output_single(self, ulg_result_dict):
        """Format the data structure for output with summary statistics"""
        output = ""
        invalid_data_in_ulg = False

        # if "error" in ulg_result_dict.keys() and ulg_result_dict["error"]["value"]:   
        #     print("error key present")
        #     print(ulg_result_dict["error"])
        #     for key, value in ulg_result_dict["error"]["value"].items():
        #         if key == "Invalid FW" or key == "No vehicle pos data":
        #             output += f"-> {value}\n"
        #             output += "\n"
        #             invalid_data_in_ulg = True
        #             break 

        if not invalid_data_in_ulg:
            # Add log file name and metadata
            if self.is_blue: 
                output += f"Log: {ulg_result_dict['filename']} | Drone Type: {self.drone_type} Blue | FW: {self.fw_version}\n\n"
            else:
                output += f"Log: {ulg_result_dict['filename']} | Drone Type: {self.drone_type} Black | FW: {self.fw_version}\n\n"
            
            output = self._update_log_motion_ts_window(output)
            
            if "error" in ulg_result_dict.keys() and ulg_result_dict["error"]["value"]:
                output = self._update_log_error_messages(output, ulg_result_dict['error'])

            for ulg_result in ulg_result_dict['result']: 
                for key, values in ulg_result.items():
                    if isinstance(values, list) and values:
                        output += f"{str(self.ui_display_keys.get(key, key))}:\n"
                        
                        # Special handling for ESC failures
                        if key.startswith('log_esc') and key.endswith('_failure'):
                            unique_failures = set()
                            for item in values:
                                if isinstance(item, dict):
                                    for _, value in item.items():
                                        unique_failures.add(value)
                            if unique_failures:
                                output += f"  Unique failure codes: {', '.join(map(str, sorted(unique_failures)))}\n\n"
                            else:
                                output += "  No failures detected\n\n"
                            continue

                        # Regular processing for other values
                        timestamp_value_pairs = []
                        for item in values:
                            if isinstance(item, dict):
                                for timestamp, value in item.items():
                                    try:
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
                            max_val = max(timestamp_value_pairs, key=lambda x: x[1])
                            max_count = sum(1 for x in timestamp_value_pairs if x[1] == max_val[1])
                            min_val = min(timestamp_value_pairs, key=lambda x: x[1])
                            min_count = sum(1 for x in timestamp_value_pairs if x[1] == min_val[1])
                            mean_val = sum(v for _, v in timestamp_value_pairs) / len(timestamp_value_pairs)
                            
                            output += f"  Max: {max_val[1]:.2f} at {max_val[0]:.2f}s (count: {max_count})\n"
                            output += f"  Min: {min_val[1]:.2f} at {min_val[0]:.2f}s (count: {min_count})\n"
                            output += f"  Mean: {mean_val:.2f}\n"
                            output += "\n"
                        else:
                            processed_data = self._process_list(values)
                            if len(processed_data) == 1:
                                if isinstance(processed_data[0], tuple):
                                    _, val = processed_data[0]
                                    output += f"  Value: {val}\n\n"
                                else:
                                    output += f"  Value: {processed_data[0]}\n\n"

        return output

    def _log_results_from_single_ulg(self, ulg_result_dict): 
        directory = "logs/ulog_parser_app_report/"
        os.makedirs(directory, exist_ok=True)
        
        current_datetime = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        file_name = directory + self.drone_type + "_" + current_datetime + ".txt"

        with open(file_name, 'w') as file:  # Changed from 'a' to 'w'
            file.write("="*50 + "\n\n")    
            formatted_output = self._format_output_single(ulg_result_dict)
            file.write(formatted_output)
            file.write("="*50 + "\n")

    def _log_results_from_batch_ulg(self, batch_ulg_err_dict):
        directory = "logs/ulog_parser_app_report/"
        os.makedirs(directory, exist_ok=True)
        
        current_datetime = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        file_name = directory + self.drone_type + "_" + self.processing_mode + "_" + current_datetime + ".txt"
        with open(file_name, 'a') as file:  # Changed from 'a' to 'w'
            for ulg_result_dict in batch_ulg_err_dict:
                file.write("="*50 + "\n\n")
                formatted_output = self._format_output_batchdata(ulg_result_dict)
                file.write(formatted_output)
            file.write("="*50 + "\n\n")

    def log_data_to_txt(self, ulg_err_dict=None, batch_ulg_err_dict=None):
        print("log_data_to_txt", self.processing_mode)
        if self.processing_mode == "single": 
            self._log_results_from_single_ulg(ulg_err_dict)
        elif self.processing_mode == "batch":
            self._log_results_from_batch_ulg(batch_ulg_err_dict)
            
    def reset_log_data(self):
        """Reset all data structures between processing different logs"""
        self.hover_ts_window = []
        self.movement_ts_window = []
        self.fastforward_ts_window = []