from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, wait
from flask import Flask, request, jsonify, Response, send_file

import threading  
import time
import yaml
import logging

from pyulog import ULog

from utils.loadConfig import LoadConfig
from utils.get_vehicle_motion_state_ts import GetVehicleMotionStateTS
from utils.process_log_review_results import ProcessLogReviewResult

from modules.health_check.sensor_status import SensorStatus
from modules.health_check.battery_status import BatteryStatus
from modules.health_check.manual_control_setpoints import ManualControlSetpoint
from modules.health_check.check_firmware_status import FirmwareInfo
from modules.health_check.actuator_status import ActuatorStatus
from modules.health_check.parse_logged_messages import LoggedMessages
from modules.health_check.gps_status import GpsStatus
from modules.health_check.cpuload_status import cpuLoadStatus
from modules.health_check.log_ulg_results import LogUlgParsingResults
from modules.health_check.param_diff import ParamDiff
from modules.health_check.pos_vel_alt_estimate_status import PosVelAltEstimateStatus
from modules.health_check.ekf_innovations_status import EKFInnovationsStatus
from modules.flight_analysis.vehicle_motion_analysis import VehicleMotionAnalysis
from modules.flight_analysis.vehicle_mag_analysis import VehicleMagAnalysis

from .base_module_class import BaseLogParserModule

logger = logging.getLogger(__name__)

class ProcessUlogCallback(threading.Thread):
    def __init__(self, ulog_file_path=None, ulog_file_object=None, ulog_filename=None, processing_mode=None, ulog_files=None):
        threading.Thread.__init__(self)
        self.ulog_file_path = ulog_file_path
        self.ulog_file_object = ulog_file_object
        self.ulog_filename = ulog_filename
        self.processing_mode = processing_mode
        self.ulog_files = ulog_files
        self.ulog_config = None
        self.ulg_err = [] 
        self.processed_results_list = []
        self.display_key_map = self._load_firmware_db()
        self.mutex_lock = threading.Lock()
        self.batch_processing_objects_list = []
        # Define the desired display order
        self.display_order = [
            "disp_check_firmware_status_instance",
            "disp_logged_messages_instance",
            "disp_param_diff_instance",
            "disp_posvelalt_estimate_instance",
            "disp_ekf_innovations_instance",
            "disp_sensor_status_instance",
            "disp_gps_status_instance",
            "disp_battery_status_instance",
            "disp_actuator_status_instance",
            "disp_manual_control_setpoints_instance",
            "disp_cpu_load_instance",
        ]

    # Initialization and Setup Methods
    def _load_firmware_db(self):
        file_location = f"config/ulg_app_thr/display_key_map.yaml"
        with open(file_location, 'r') as file:
            return yaml.safe_load(file)

    def _initialize_baseclass_module(self, customer_log_file):
        base_log_parser_module = BaseLogParserModule()
        base_log_parser_module.ulog_filename = customer_log_file.filename[:-4]
        base_log_parser_module.processing_mode = self.processing_mode
        base_log_parser_module.customer_log_file = customer_log_file

        base_log_parser_module = self._validate_ulg(base_log_parser_module)
        if not base_log_parser_module.ulg_err["Invalid FW"]: 
            base_log_parser_module = self._check_is_blue_variant(base_log_parser_module)
            base_log_parser_module = self._check_is_pos_data_available(base_log_parser_module)
            base_log_parser_module = self._validate_ulg_topics(base_log_parser_module) 
            base_log_parser_module.ulog_dict = self._ulog_to_dict(base_log_parser_module)
        
        if not base_log_parser_module.ulg_err.get("Req ulg topics not present") and base_log_parser_module.pos_data_available: 
            base_log_parser_module = self._update_and_validate_vehicle_motion_state(base_log_parser_module)

        return base_log_parser_module

    # Validation Methods
    def _validate_ulg(self, base_log_parser_module):
        logger.debug(f"\n=== Starting ULog validation for file: {base_log_parser_module.customer_log_file.filename} ===")
        
        base_log_parser_module.ulg_err["Invalid FW"] = []
        base_log_parser_module.ulg_err["Req ulg topics not present"] = []
        
        # Validate file format and check for corruption
        try:
            logger.debug("Attempting to read ULog file...")
            base_log_parser_module.ulog_object = ULog(base_log_parser_module.customer_log_file.stream)
            logger.debug("Successfully created ULog object")
        except Exception as e:
            error_msg = f"Corrupted File: The file {base_log_parser_module.customer_log_file.filename} corrupted. Unable to intialize Ulog Object"
            base_log_parser_module.ulg_err["Invalid FW"].append({
                "value": {
                    "Corrupted File": error_msg
                }
            })
            return base_log_parser_module

        # Continue with rest of validation if file is not corrupted
        # Check if basic ULog attributes are present and valid
        logger.debug("Checking ULog attributes...")
        if not hasattr(base_log_parser_module.ulog_object, 'data_list'):
            logger.debug("ERROR: No data_list attribute found")
            error_obj = {
                "status": False,
                "value_status": False,
                "value": {
                    "Corrupted File": f"The file {base_log_parser_module.customer_log_file.filename} appears to be corrupted (no data_list found)"
                }
            }
            logger.debug(f"Returning error object: {error_obj}")
            base_log_parser_module.ulg_err["Invalid FW"].append(error_obj)
            return base_log_parser_module

        if not base_log_parser_module.ulog_object.data_list:
            logger.debug("ERROR: data_list is empty")
            error_obj = {
                "status": False,
                "value_status": False,
                "value": {
                    "Corrupted File": f"The file {base_log_parser_module.customer_log_file.filename} appears to be corrupted (empty data_list)"
                }
            }
            logger.debug(f"Returning error object: {error_obj}")
            base_log_parser_module.ulg_err["Invalid FW"].append(error_obj)
            return base_log_parser_module

        logger.debug(f"Data list length: {len(base_log_parser_module.ulog_object.data_list)}")
        if len(base_log_parser_module.ulog_object.data_list) < 1:
            logger.debug("ERROR: No valid data sections")
            error_obj = {
                "status": False,
                "value_status": False,
                "value": {
                    "Corrupted File": f"The file {base_log_parser_module.customer_log_file.filename} contains no valid data sections"
                }
            }
            logger.debug(f"Returning error object: {error_obj}")
            base_log_parser_module.ulg_err["Invalid FW"].append(error_obj)
            return base_log_parser_module

        # Try to load config
        logger.debug("Attempting to load config...")
        try:
            base_log_parser_module.ulog_config = LoadConfig(
                ulog_file_object = base_log_parser_module.ulog_object,
                ulog_file_name = base_log_parser_module.ulog_filename
            )
            logger.debug("Successfully loaded config")
        except Exception as config_error:
            logger.debug(f"ERROR loading config: {str(config_error)}")
            error_obj = {
                "status": False,
                "value_status": False,
                "value": {
                    "Corrupted File": f"The file {base_log_parser_module.customer_log_file.filename} has invalid configuration data: {str(config_error)}"
                }
            }
            logger.debug(f"Returning error object: {error_obj}")
            base_log_parser_module.ulg_err["Invalid FW"].append(error_obj)
            return base_log_parser_module

        logger.debug("File passed initial validation, continuing with other checks...")
        
        # Continue with other validations if file format is valid
        base_log_parser_module = self._validate_fw(base_log_parser_module)
        logger.debug(f"FW validation errors: {base_log_parser_module.ulg_err['Invalid FW']}")
        
        logger.debug(f"=== Validation complete. Final error state: {base_log_parser_module.ulg_err} ===\n")
        return base_log_parser_module

    def _validate_fw(self, base_log_parser_module): 
        err_details = {}
        if not hasattr(base_log_parser_module.ulog_config, 'drone_type') or \
            base_log_parser_module.ulog_config.drone_type is None:
            err_details["status"] = False
            err_details["value_status"] = False
            err_details["value"] = {"Invalid FW": "No valid firmware version found"}
            base_log_parser_module.ulg_err["Invalid FW"].append(err_details)
        return base_log_parser_module

    def _validate_ulg_topics(self, base_log_parser_module):
        required_topics = ["vehicle_local_position", "vehicle_gps_position", "vehicle_global_position", "vehicle_local_position_setpoint"]
        missing_topics = []
        err_details = {}
        
        if not base_log_parser_module.is_blue: 
            for topic in required_topics:
                topic_found = False
                for data_topic in base_log_parser_module.ulog_config.ulog_file_object.data_list:
                    if data_topic.name == topic:
                        topic_found = True
                        break
                if not topic_found:
                    missing_topics.append(topic)
            
            if missing_topics:
                logger.info("missing topics present....") 
                err_details["status"] = False
                err_details["value_status"] = False
                err_details["value"] = {"Missing Topics": f"Required topics not found: {', '.join(missing_topics)}"}
                base_log_parser_module.ulg_err["Req ulg topics not present"].append(err_details)
        
        return base_log_parser_module

    def _validate_vehicle_motion_state(self, base_log_parser_module):
        error_details = {}
        base_log_parser_module.ulg_err["No Hover Flight"] = []
        base_log_parser_module.ulg_err["No Fast Forward Flight"] = []
        base_log_parser_module.ulg_err["No Drone Takeoff"] = []

        if len(base_log_parser_module.hover_ts) == 0:
            error_details["Hover Status"] = "No hover sections present in the log"
            base_log_parser_module.ulg_err["No Hover Flight"].append(error_details)

        if len(base_log_parser_module.fastforward_ts) == 0:
            error_details["Fast Forward Status"] = "No velocities > 10 m/sec present in log"
            base_log_parser_module.ulg_err["No Fast Forward Flight"].append(error_details)

        if base_log_parser_module.vehicle_motion_ts is None:
            if len(base_log_parser_module.vehicle_not_landed_indexes) < \
                base_log_parser_module.ulog_config.get_threshold("vehicle_not_landed_count_min"):
                error_details["Drone never tookoff"] = "Please re-upload an actual flight log"
            else: 
                error_details["No motion ts"] = "No motion timestamps detected"
            base_log_parser_module.ulg_err["No Drone Takeoff"].append(error_details)
        
        return base_log_parser_module

# Processing Methods
    def _process_ulg_and_get_result(self):
        try:
            print(f"\n=== Number of logs to process # {len(self.ulog_files)} files ===\n")
            is_single_file = len(self.ulog_files) == 1
            batch_ulg_err_dict_list = []

            for customer_log_file in self.ulog_files:
                print(f"\n>>> Processing file: {customer_log_file.filename} <<<\n")
                
                base_log_parser_module = self._initialize_baseclass_module(customer_log_file)
                
                # Check for validation errors and handle them
                error_result = self._check_and_handle_validation_errors(
                    base_log_parser_module, 
                    customer_log_file, 
                    is_single_file, 
                    batch_ulg_err_dict_list
                )
                
                if error_result:
                    if is_single_file:
                        return error_result, base_log_parser_module
                    continue  # Skip to next file in batch mode
                
                # Process valid file
                base_log_parser_module = self._process_ulog_and_get_results(base_log_parser_module)
                self.batch_processing_objects_list.append(base_log_parser_module)

            # After processing all files
            self._log_ulg_parsing_results()
            
            # Format and return results
            return self._format_and_return_results(is_single_file, batch_ulg_err_dict_list, base_log_parser_module)

        except Exception as e:
            logger.error(f"Error in _process_ulg_and_get_result: {str(e)}", exc_info=True)
            raise

    def _check_and_handle_validation_errors(self, base_log_parser_module, customer_log_file, is_single_file, batch_ulg_err_dict_list):
        """
        Checks for validation errors in the base_log_parser_module and handles them appropriately.
        
        Args:
            base_log_parser_module: The module that may contain errors
            customer_log_file: The file being processed
            is_single_file: Boolean indicating if we're processing a single file
            batch_ulg_err_dict_list: List to append batch errors to
            
        Returns:
            None if no errors or not in single_file mode
            [formatted_error] if there are errors in single_file mode
        """
        # Check for Invalid Firmware errors
        if base_log_parser_module.ulg_err["Invalid FW"]:
            print("\nDEBUG: Validation failed, logging error (Invalid FW)")
            self.batch_processing_objects_list.append(base_log_parser_module)
            error_info = {
                "filename": customer_log_file.filename,
                "errors": base_log_parser_module.ulg_err
            }
            batch_ulg_err_dict_list.append(error_info)
            
            if is_single_file:
                self._log_ulg_parsing_results()
                formatted_error = self._format_error_for_display(error_info)
                return [formatted_error]
            return True  # Signal to continue for batch mode
        
        # Check for missing required topics
        if base_log_parser_module.ulg_err.get("Req ulg topics not present"):
            print("\nDEBUG: Validation failed, logging error (Missing topics)")
            self.batch_processing_objects_list.append(base_log_parser_module)
            error_info = {
                "filename": customer_log_file.filename,
                "errors": base_log_parser_module.ulg_err
            }
            batch_ulg_err_dict_list.append(error_info)
            
            if is_single_file:
                self._log_ulg_parsing_results()
                formatted_error = self._format_error_for_display(error_info)
                return [formatted_error]
            return True  # Signal to continue for batch mode
        
        # No errors found
        return None

    # Helper Methods
    def _get_sort_index(self, key):
        display_key = next(
            (dk for dk, v in self.display_key_map.items() if v == key), 
            key
        )
        try:
            return self.display_order.index(display_key)
        except ValueError:
            return len(self.display_order)

    def _format_error_for_display(self, error_info):
        logger.debug(f"Formatting error for display: {error_info}")
        try:
            # Create a single error message that combines all errors
            error_messages = []
            
            for error_type, errors in error_info['errors'].items():
                if errors:  # Only process non-empty error lists
                    for error in errors:
                        if isinstance(error, dict):
                            if 'value' in error:
                                for key, msg in error['value'].items():
                                    error_messages.append(f"{key}: {msg}")
                            else:
                                for key, value in error.items():
                                    if isinstance(value, dict):
                                        for k, v in value.items():
                                            error_messages.append(f"{k}: {v}")
                                    else:
                                        error_messages.append(f"{key}: {value}")

            # Format the final error message
            formatted_error = {
                "key": "Error",
                "value": {
                    "File": error_info['filename'],
                    "Details": "\n".join(error_messages)
                }
            }

            logger.debug(f"Formatted error structure: {formatted_error}")
            return formatted_error

        except Exception as e:
            logger.error(f"Error in _format_error_for_display: {str(e)}", exc_info=True)
            return {
                "key": "Error",
                "value": {
                    "Error": "Error formatting error message",
                    "Details": str(e)
                }
            }

    def _format_batch_errors(self, error_list):
        logger.debug(f"\nFormatting batch errors: {error_list}")
        try:
            output = "The following files had processing errors:\n\n"
            
            for error_info in error_list:
                output += f"File: {error_info['filename']}\n"
                for error_type, errors in error_info['errors'].items():
                    if errors:
                        output += f"{error_type}:\n"
                        for error in errors:
                            if isinstance(error, dict):
                                for key, value in error.items():
                                    output += f"  - {key}: {value}\n"
            output += "\n"
            
            logger.debug(f"Formatted output: {output}")
            return output
        except Exception as e:
            logger.error(f"Error in _format_batch_errors: {str(e)}", exc_info=True)
            return "Error formatting batch error messages"

    def get_results(self):
        return self._process_ulg_and_get_result()

    def _update_results(self, instance_name, instance_result): 
        display_key = "disp_" + str(instance_name)
        result = {
            "key": self.display_key_map.get(display_key),
            "value": instance_result.process_data()
        }
        
        with self.mutex_lock:
            self.processed_results_list.append(result)

    def _process_ulog_and_get_results(self, base_log_parser_module):
        try:
            logger.debug("Starting sequential processing...")
            
            # Initialize process_log_review_result first
            base_log_parser_module.process_log_review_result = ProcessLogReviewResult(
                ulog_config=base_log_parser_module.ulog_config
            )
            
            checks = [
                ("firmware_status", self._check_fw_status),
                ("battery_status", self._check_battery_status),
                ("manual_control_setpoint", self._check_manual_control_setpoint_status),
                ("gps_status", self._check_gps_status),
                ("actuator_status", self._check_actuator_status),
                ("sensor_status", self._check_sensor_status),
                ("cpu_load", self._check_cpu_load_status),
                ("logged_messages", self._check_logged_messages_status),
                ("posvelalt_estimate", self._check_posvelalt_estimate_status),
                ("ekf_innovations", self._check_ekf_innovations_status), 
                ("param_diff", self._check_param_diff_status),
            ]
            
            
            for i, (check_name, check_func) in enumerate(checks, 1):
                logger.debug(f"{i}. {check_name} check...")
                result = check_func(base_log_parser_module)
                if result and isinstance(result, dict) and result.get("status") == "skipped":
                    logger.debug(f"Check {check_name} skipped: {result.get('reason', 'No reason provided')}")
            
            # Run analyze-only checks
            self._analyze_accel_data(base_log_parser_module)
            self._analyze_mag_data(base_log_parser_module)
            
            logger.debug("Log processing complete!")
            return base_log_parser_module
            
        except Exception as e:
            logger.error(f"Critical error during processing: {str(e)}", exc_info=True)
            raise

    def _check_fw_status(self, base_log_parser_module): 
        try:
            check_firmware_status_instance = FirmwareInfo(base_log_parser_module)
            self._update_results("check_firmware_status_instance", check_firmware_status_instance)
        except Exception as e:
            logger.error(f"Error in firmware status check: {str(e)}", exc_info=True)
            raise

    def _check_battery_status(self, base_log_parser_module): 
        try:
            battery_status_instance = BatteryStatus(base_log_parser_module)
            self._update_results("battery_status_instance", battery_status_instance)
        except Exception as e:
            logger.error(f"Error in battery status check: {str(e)}", exc_info=True)
            raise

    def _check_manual_control_setpoint_status(self, base_log_parser_module):
        try:    
            manual_control_setpoints_instance = ManualControlSetpoint(base_log_parser_module)
            self._update_results("manual_control_setpoints_instance", manual_control_setpoints_instance)
        except Exception as e:
            logger.error(f"Error in manual control setpoint check: {str(e)}", exc_info=True)
            logger.debug(f"Skipping manual control setpoint check for this file")
            # Don't raise the exception - allow processing to continue
            return

    def _check_gps_status(self, base_log_parser_module):
        try:
            gps_status_instance = GpsStatus(base_log_parser_module)
            self._update_results("gps_status_instance", gps_status_instance)
        except Exception as e:
            logger.error(f"Error in GPS status check: {str(e)}", exc_info=True)
            raise

    def _check_actuator_status(self, base_log_parser_module):
        try:
            actuator_status_instance = ActuatorStatus(base_log_parser_module)
            self._update_results("actuator_status_instance", actuator_status_instance)
        except Exception as e:
            logger.error(f"Error in actuator status check: {str(e)}", exc_info=True)
            raise

    def _check_sensor_status(self, base_log_parser_module):
        try:
            sensor_status_instance = SensorStatus(base_log_parser_module)
            self._update_results("sensor_status_instance", sensor_status_instance)
        except Exception as e:
            logger.error(f"Error in sensor status check: {str(e)}", exc_info=True)
            raise

    def _check_cpu_load_status(self, base_log_parser_module):
        try:
            cpu_load_instance = cpuLoadStatus(base_log_parser_module)
            self._update_results("cpu_load_instance", cpu_load_instance)
        except Exception as e:
            logger.error(f"Error in CPU load check: {str(e)}", exc_info=True)
            raise

    def _check_logged_messages_status(self, base_log_parser_module):
        try:
            logged_messages_instance = LoggedMessages(base_log_parser_module)
            self._update_results("logged_messages_instance", logged_messages_instance)
        except Exception as e:
            logger.error(f"Error in logged messages check: {str(e)}", exc_info=True)
            raise

    def _check_param_diff_status(self, base_log_parser_module):
        try:
            if len (self.ulog_files) == 1:
                param_diff_instance = ParamDiff(base_log_parser_module)
                self._update_results("param_diff_instance", param_diff_instance)
        except Exception as e:
            logger.error(f"Error in parameter diff check: {str(e)}", exc_info=True)
            raise

    def _check_posvelalt_estimate_status(self, base_log_parser_module):
        try:
    
            # Create and process PosVelAltEstimateStatus
            posvelalt_estimate_instance = PosVelAltEstimateStatus(base_log_parser_module)
            self._update_results("posvelalt_estimate_instance", posvelalt_estimate_instance)
        
        except Exception as e:
            logger.error(f"Error in position/velocity/altitude estimate check: {str(e)}", exc_info=True)

    def _check_ekf_innovations_status(self, base_log_parser_module):
        try:
            ekf_innovations_instance = EKFInnovationsStatus(base_log_parser_module)
            self._update_results("ekf_innovations_instance", ekf_innovations_instance)
        except Exception as e:
            logger.error(f"Error in EKF innovations check: {str(e)}", exc_info=True)
            raise

    def _analyze_accel_data(self, base_log_parser_module):
        try:
            vehicle_motion_analysis_instance = VehicleMotionAnalysis(base_log_parser_module)
            self._update_results("vehicle_motion_analysis_instance", vehicle_motion_analysis_instance)
        except Exception as e:
            logger.error(f"Error in acceleration spikes analysis: {str(e)}", exc_info=True)
    
    def _analyze_mag_data(self, base_log_parser_module):
        try:
            vehicle_mag_analysis_instance = VehicleMagAnalysis(base_log_parser_module)
            self._update_results("vehicle_mag_analysis_instance", vehicle_mag_analysis_instance)
        except Exception as e:
            logger.error(f"Error in mag analysis: {str(e)}", exc_info=True)

    def _log_ulg_parsing_results(self):
        log_ulg_parsing_results = LogUlgParsingResults()
        log_ulg_parsing_results.log_data_to_txt(self.batch_processing_objects_list)

    def _update_base_class_with_vehicle_motion_ts(self, base_log_parser_module):
        if (base_log_parser_module.ulog_config.drone_type == "astro" and not base_log_parser_module.pos_data_available):
            return base_log_parser_module
        else: 
            base_log_parser_module.vehicle_motion_state_instance = GetVehicleMotionStateTS(
                vehicle_local_position=base_log_parser_module.ulog_dict['vehicle_local_position'],
                vehicle_land_detected=base_log_parser_module.ulog_dict["vehicle_land_detected"],
                manual_control_setpoint=base_log_parser_module.ulog_dict['manual_control_setpoint'],
                ulog_config=base_log_parser_module.ulog_config
            )
            hover_ts, vehicle_motion_ts, fastforward_ts, vehicle_not_landed_indexes = base_log_parser_module.vehicle_motion_state_instance.get_motion_ts()
            
            if len(hover_ts) > base_log_parser_module.ulog_config.get_threshold("vehicle_motion_hover_count_min"):  
                base_log_parser_module.hover_ts = hover_ts
            if len(fastforward_ts) > base_log_parser_module.ulog_config.get_threshold("vehicle_motion_fastforward_count_min"):  
                base_log_parser_module.fastforward_ts = fastforward_ts
            if len(vehicle_motion_ts) > base_log_parser_module.ulog_config.get_threshold("vehicle_inmotion_count_min"):  
                base_log_parser_module.vehicle_motion_ts = vehicle_motion_ts
            base_log_parser_module.vehicle_not_landed_indexes = vehicle_not_landed_indexes

            return base_log_parser_module
    
    def _check_is_pos_data_available(self, base_log_parser_module): 
        base_log_parser_module.pos_data_available = not (
            base_log_parser_module.ulog_config.drone_type == "astro" and \
                base_log_parser_module.ulog_config.params_from_ulog["SDLOG_NO_POS_DAT"] == 1
        )
        return base_log_parser_module
    
    def _check_is_blue_variant(self, base_log_parser_module): 
        req_blue_autostart_values = base_log_parser_module.ulog_config.get_threshold("blue_autostart_values")
        drone_autostart_value = base_log_parser_module.ulog_config.params_from_ulog["SYS_AUTOSTART"]
        base_log_parser_module.is_blue = (drone_autostart_value in req_blue_autostart_values) 
        return base_log_parser_module

    def _update_and_validate_vehicle_motion_state(self, base_log_parser_module): 
        # Process ULog data if validation passed
        base_log_parser_module = self._update_base_class_with_vehicle_motion_ts(base_log_parser_module)
        
        # Get timestamp windows
        base_log_parser_module.hover_ts_window = base_log_parser_module.vehicle_motion_state_instance.get_ts_windows(base_log_parser_module, "hover")
        base_log_parser_module.movement_ts_window = base_log_parser_module.vehicle_motion_state_instance.get_ts_windows(base_log_parser_module, "movement")
        base_log_parser_module.fastforward_ts_window = base_log_parser_module.vehicle_motion_state_instance.get_ts_windows(base_log_parser_module, "fastforward")

        # Add timestamps to results
        self.processed_results_list.append({
            "key": "Timestamps",
            "value": {
                "hover": base_log_parser_module.hover_ts_window,
                "movement": base_log_parser_module.movement_ts_window,
                "fastforward": base_log_parser_module.fastforward_ts_window
            }
        })
        
        return base_log_parser_module

    def _update_ulg_batch_result(self, base_log_parser_module): 
        result_dict = {}
        result_dict["result"] = base_log_parser_module.log_output
        result_dict["error"] = base_log_parser_module.ulg_err
        base_log_parser_module.logging_data.append(result_dict)
        return base_log_parser_module

    def _ulog_to_dict(self, base_log_parser_module): 
        data_dict = {}
        bat_count = 0
        noutputs = 0 # for actuator outputs
        for data in base_log_parser_module.ulog_object.data_list:
            if "battery_status" in data.name: 
                if bat_count == 0: 
                    data_dict["battery_status_0"] = data.data
                    bat_count += 1
                elif bat_count == 1: 
                    data_dict["battery_status_1"] = data.data
                    bat_count += 1
            if "actuator_outputs" in data.name: 
                noutputs = data.data['noutputs']    
                if base_log_parser_module.ulog_config.drone_type == "altax":
                    if len(noutputs) > 0 and noutputs[0] == 8:
                        data_dict['actuator_outputs_0'] = data.data
                    if len(noutputs) > 1 and noutputs[1] == 4:
                        data_dict['actuator_outputs_1'] = data.data
                elif base_log_parser_module.ulog_config.drone_type == "astro":
                    if len(noutputs) > 0 and noutputs[0] == 4:
                        data_dict['actuator_outputs_0'] = data.data
                    if len(noutputs) > 1 and noutputs[1] == 4:
                        data_dict['actuator_outputs_1'] = data.data
            else: 
                data_dict[data.name] = data.data

        return data_dict

    def _format_and_return_results(self, is_single_file, batch_ulg_err_dict_list, base_log_parser_module):
        """
        Formats and returns the appropriate results based on processing mode.
        
        Args:
            is_single_file: Boolean indicating if we're processing a single file
            batch_ulg_err_dict_list: List of error information for batch processing
            base_log_parser_module: The module with processing results
            
        Returns:
            tuple: (results_list, base_log_parser_module)
        """
        if is_single_file:
            return self.processed_results_list, base_log_parser_module
        else:
            # Format all errors for batch mode
            formatted_results = []
            for error_info in batch_ulg_err_dict_list:
                formatted_results.append(self._format_error_for_display(error_info))
            
            # Return errors if any exist, otherwise return processed results
            batch_formatted_results = formatted_results if batch_ulg_err_dict_list else self.processed_results_list
            return batch_formatted_results, base_log_parser_module

        
        