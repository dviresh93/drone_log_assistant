import sys
import os
import datetime
import numpy as np
import yaml
class LogUlgParsingResults: 
    def __init__(self, base_module_class):
        self.log_output = base_module_class.log_output
        self.drone_type = base_module_class.ulog_config.drone_type
        self.ui_display_keys = self._get_ui_display_keys()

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

    def _format_output(self, data):
        """Format the data structure for output"""
        output = ""
        
        for key, value in data.items():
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

    def log_data_to_txt(self):
        directory = "logs/ulog_parser_app_report/"
        if not os.path.exists(directory):
            os.makedirs(directory)
        
        current_datetime = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        file_name = directory + self.drone_type + "_" + current_datetime + ".txt"

        with open(file_name, 'a') as file:
            file.write("="*50 + "\n\n")
            for data in self.log_output:
                if isinstance(data, dict):
                    formatted_output = self._format_output(data)
                    file.write(formatted_output)
            file.write("="*50 + "\n")