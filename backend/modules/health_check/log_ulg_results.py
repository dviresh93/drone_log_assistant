import sys
import os
import datetime
import numpy as np
import yaml
import logging

logger = logging.getLogger(__name__)

class LogUlgParsingResults:
    def __init__(self):
        self.processed_files = set()  # Track processed files
        self.ui_display_keys = self._get_ui_display_keys()

    # Configuration and Setup Methods
    def _get_ui_display_keys(self):
        file_location = f"config/ulg_app_thr/app_log_keymap.yaml"
        with open(file_location, 'r') as file:
            return yaml.safe_load(file)

    def reset_log_data(self):
        """Reset all data structures between processing different logs"""
        self.hover_ts_window = []
        self.movement_ts_window = []
        self.fastforward_ts_window = []

    # Data Type Conversion and Formatting Methods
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

    # Output Formatting Methods
    def _update_log_motion_ts_window(self, data_object, output):
        # Format hover timestamps only if they exist
        if data_object.hover_ts_window:
            output += "Hover timestamps:\n"
            for start, end in data_object.hover_ts_window:
                output += f"{start:.2f}\t{end:.2f}\n"
            output += "\n"

        # Format motion timestamps only if they exist
        if data_object.movement_ts_window:
            output += "Motion timestamps:\n"
            for start, end in data_object.movement_ts_window:
                output += f"{start:.2f}\t{end:.2f}\n"
            output += "\n"

        # Format fastforward timestamps only if they exist
        if data_object.fastforward_ts_window:
            output += "Fastforward timestamps:\n"
            for start, end in data_object.fastforward_ts_window:
                output += f"{start:.2f}\t{end:.2f}\n"
            output += "\n"

        return output

    def _update_log_error_messages(self, data_object, output):
        """Format error messages for log output"""
        try:
            err_dict = data_object.ulg_err
            
            for error_type, errors in err_dict.items():
                if errors:  # Only process non-empty error lists
                    output += f"\n=== {error_type} ===\n"
                    for error in errors:
                        if isinstance(error, dict):
                            if 'value' in error:
                                for key, msg in error['value'].items():
                                    output += f"- {key}: {msg}\n"
                            else:
                                for key, value in error.items():
                                    if isinstance(value, dict):
                                        for k, v in value.items():
                                            output += f"- {k}: {v}\n"
                                    else:
                                        output += f"- {key}: {value}\n"
                    output += "\n"
            
            return output
            
        except Exception as e:
            logger.error(f"Error in _update_log_error_messages: {str(e)}", exc_info=True)
            raise

    def _format_results_from_modules(self, data_object, output):
        for result in data_object.log_output:
            for key, values in result.items():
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

    def _format_output(self, data_object):
        # Skip if we've already processed this file
        if data_object.ulog_filename in self.processed_files:
            return ""
            
        self.processed_files.add(data_object.ulog_filename)
        output = f"Log: {data_object.ulog_filename}\n\n"
        
        # Check for corrupted files first
        if data_object.ulg_err.get("Invalid FW"):
            for error in data_object.ulg_err["Invalid FW"]:
                if isinstance(error, dict) and 'value' in error:
                    if 'Corrupted File' in error['value']:
                        output += f"=== Invalid FW ===\n"
                        output += f"- {error['value']['Corrupted File']}\n\n"
                        return output  # Return immediately for corrupted files
        
        # Process other errors
        output = self._update_log_error_messages(data_object, output)
        
        # Only continue with rest of formatting if file is valid
        if not data_object.ulg_err.get("Invalid FW"):
            if hasattr(data_object, 'ulog_config') and data_object.ulog_config:
                if data_object.is_blue:
                    output += f"Drone Type: {data_object.ulog_config.drone_type} Blue | FW: {data_object.ulog_config.fw_version}\n\n"
                else:
                    output += f"Drone Type: {data_object.ulog_config.drone_type} Black | FW: {data_object.ulog_config.fw_version}\n\n"
            
            # Add rest of the data only for valid files
            output = self._update_log_motion_ts_window(data_object, output)
            output = self._format_results_from_modules(data_object, output)
        
        return output

    # File Operations
    def log_data_to_txt(self, batch_processing_objects_list):
        self.processed_files.clear()  # Clear processed files at start of new batch
        try:
            directory = "logs/ulog_parser_app_report/"
            os.makedirs(directory, exist_ok=True)
            
            current_datetime = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
            file_name = directory + current_datetime + ".txt"
            
            with open(file_name, 'w') as file:
                for data in batch_processing_objects_list:
                    file.write("="*50 + "\n\n")
                    formatted_output = self._format_output(data)
                    file.write(formatted_output)
                    file.write("="*50 + "\n\n")
                    
            return file_name
            
        except Exception as e:
            logger.error(f"Error writing to log file: {str(e)}", exc_info=True)
            raise