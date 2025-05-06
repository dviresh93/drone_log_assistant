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
from utils.log_validator import LogValidator
from utils.result_formatter import ResultFormatter
from utils.module_processor import ModuleProcessor

from modules.health_check.sensor_status import SensorStatus
from modules.health_check.battery_status import BatteryStatus
from modules.health_check.manual_control_setpoints import ManualControlSetpoint
from modules.health_check.check_firmware_status import FirmwareInfo
from modules.health_check.actuator_status import ActuatorStatus
from modules.health_check.parse_logged_messages import LoggedMessages
from modules.health_check.gps_status import GpsStatus
from modules.health_check.cpuload_status import CpuLoadStatus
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
        
        # Initialize helper classes
        self.display_key_map = self._load_firmware_db()
        self.log_validator = LogValidator(LoadConfig)
        self.result_formatter = ResultFormatter(self.display_key_map, self.display_order)
        self.module_processor = ModuleProcessor(self._update_results)

    # Initialization and Setup Methods
    def _load_firmware_db(self):
        file_location = f"config/ulg_app_thr/display_key_map.yaml"
        with open(file_location, 'r') as file:
            return yaml.safe_load(file)

    def _initialize_baseclass_module(self, customer_log_file):
        """Initialize and validate a log parser module"""
        base_log_parser_module = BaseLogParserModule()
        base_log_parser_module.ulog_filename = customer_log_file.filename[:-4]
        base_log_parser_module.processing_mode = self.processing_mode
        base_log_parser_module.customer_log_file = customer_log_file

        # Validate the ULog file
        base_log_parser_module = self.log_validator.validate_ulog(base_log_parser_module)
        
        # If valid, continue with additional checks
        if not base_log_parser_module.ulg_err["Invalid FW"]: 
            base_log_parser_module = self._check_is_blue_variant(base_log_parser_module)
            base_log_parser_module = self._check_is_pos_data_available(base_log_parser_module)
            base_log_parser_module = self._validate_required_topics(base_log_parser_module)
            base_log_parser_module = self.log_validator.validate_ulg_topics(base_log_parser_module)
            base_log_parser_module.ulog_dict = self._ulog_to_dict(base_log_parser_module)
        
        # Process vehicle motion state if applicable
        if not base_log_parser_module.ulg_err.get("Req ulg topics not present") and base_log_parser_module.pos_data_available: 
            base_log_parser_module = self._update_and_validate_vehicle_motion_state(base_log_parser_module)

        return base_log_parser_module

    def _process_ulg_and_get_result(self):
        """Main processing workflow for ULog files"""
        try:
            print(f"\n=== Number of logs to process # {len(self.ulog_files)} files ===\n")
            is_single_file = len(self.ulog_files) == 1
            batch_ulg_err_dict_list = []

            # Process each file
            for customer_log_file in self.ulog_files:
                try:
                    print(f"\n>>> Processing file: {customer_log_file.filename} <<<\n")
                    
                    # Initialize and validate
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

                except Exception as file_error:
                    # Log the error for this specific file
                    error_msg = f"Error processing file {customer_log_file.filename}: {str(file_error)}"
                    logger.error(error_msg, exc_info=True)
                    
                    # Create error info for this file
                    error_info = {
                        "filename": customer_log_file.filename,
                        "errors": {"Processing Error": error_msg}
                    }
                    batch_ulg_err_dict_list.append(error_info)
                    
                    # For single file mode, return the error immediately
                    if is_single_file:
                        self._log_ulg_parsing_results()
                        formatted_error = self.result_formatter.format_error_for_display(error_info)
                        return [formatted_error]
                    
                    # For batch mode, continue with next file
                    continue

            # After processing all files
            self._log_ulg_parsing_results()
            
            # Format and return results
            return self.result_formatter.format_and_return_results(
                is_single_file, 
                batch_ulg_err_dict_list, 
                self.processed_results_list,
                base_log_parser_module
            )

        except Exception as e:
            # Catch any unexpected errors in the overall process
            error_msg = f"Critical error in log processing: {str(e)}"
            logger.error(error_msg, exc_info=True)
            raise

    def _check_and_handle_validation_errors(self, base_log_parser_module, customer_log_file, is_single_file, batch_ulg_err_dict_list):
        """Handle validation errors from the log validation process"""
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
                formatted_error = self.result_formatter.format_error_for_display(error_info)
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
                formatted_error = self.result_formatter.format_error_for_display(error_info)
                return [formatted_error]
            return True  # Signal to continue for batch mode

    def _update_results(self, instance_name, instance_result): 
        """Update the results list with processed data from a module"""
        display_key = "disp_" + str(instance_name)
        result = {
            "key": self.display_key_map.get(display_key),
            "value": instance_result.process_data()
        }
        
        with self.mutex_lock:
            self.processed_results_list.append(result)

    def _process_ulog_and_get_results(self, base_log_parser_module):
        """Process a ULog file through all the health check modules"""
        try:
            logger.debug("Starting module processing...")
            
            # Initialize process_log_review_result first
            base_log_parser_module.process_log_review_result = ProcessLogReviewResult(
                ulog_config=base_log_parser_module.ulog_config
            )
            
            # Process health check modules
            self.module_processor.process_health_check_modules(
                base_log_parser_module, 
                self.processing_mode
            )
            
            # Process analysis modules
            self.module_processor.process_analysis_modules(base_log_parser_module)
            
            logger.debug("Log processing complete!")
            return base_log_parser_module
            
        except Exception as e:
            logger.error(f"Critical error during processing: {str(e)}", exc_info=True)
            raise

    # Utility methods
    def _log_ulg_parsing_results(self):
        """Log parsing results to file"""
        log_ulg_parsing_results = LogUlgParsingResults()
        log_ulg_parsing_results.log_data_to_txt(self.batch_processing_objects_list)

    def _check_is_pos_data_available(self, base_log_parser_module): 
        """Check if position data is available in the log"""
        base_log_parser_module.pos_data_available = not (
            base_log_parser_module.ulog_config.drone_type == "astro" and \
                base_log_parser_module.ulog_config.params_from_ulog["SDLOG_NO_POS_DAT"] == 1
        )
        return base_log_parser_module
    
    def _check_is_blue_variant(self, base_log_parser_module): 
        """Check if this is a blue variant drone"""
        req_blue_autostart_values = base_log_parser_module.ulog_config.get_threshold("blue_autostart_values")
        drone_autostart_value = base_log_parser_module.ulog_config.params_from_ulog["SYS_AUTOSTART"]
        base_log_parser_module.is_blue = (drone_autostart_value in req_blue_autostart_values) 
        return base_log_parser_module

    def _update_base_class_with_vehicle_motion_ts(self, base_log_parser_module):
        """Update the base class with vehicle motion timestamps"""
        try:
            if (base_log_parser_module.ulog_config.drone_type == "astro" and not base_log_parser_module.pos_data_available):
                return base_log_parser_module
            
            # Check if required topics exist
            required_topics = ['vehicle_local_position', 'vehicle_land_detected', 'manual_control_setpoint']
            missing_topics = []
            
            for topic in required_topics:
                if topic not in base_log_parser_module.ulog_dict:
                    missing_topics.append(topic)
            
            if missing_topics:
                error_msg = f"Required position topics missing: {', '.join(missing_topics)}"
                logger.error(error_msg)
                
                # Add error to base_log_parser_module
                error_details = {
                    "status": False,
                    "value_status": False,
                    "value": {"Missing Position Topics": error_msg}
                }
                base_log_parser_module.ulg_err["Position Data Error"] = [error_details]
                return base_log_parser_module
                
            # If all topics present, proceed with processing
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
            
        except Exception as e:
            error_msg = f"Error processing vehicle motion data: {str(e)}"
            logger.error(error_msg, exc_info=True)
            
            # Add error to base_log_parser_module
            error_details = {
                "status": False,
                "value_status": False,
                "value": {"Vehicle Motion Processing Error": error_msg}
            }
            base_log_parser_module.ulg_err["Position Data Error"] = [error_details]
            return base_log_parser_module

    def _update_and_validate_vehicle_motion_state(self, base_log_parser_module): 
        """Update and validate vehicle motion state"""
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

    def _ulog_to_dict(self, base_log_parser_module): 
        """Convert ULog data structure to a dictionary for easier access"""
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

    def _validate_required_topics(self, base_log_parser_module):
        """Validate required topics against production log"""
        try:
            # Get current and production topics
            current_topics = {d.name for d in base_log_parser_module.ulog_object.data_list}
            prod_topics = self._get_production_topics(base_log_parser_module)
            
            # Compare topics (excluding gimbal)
            missing_topics = {topic for topic in prod_topics - current_topics if "gimbal" not in topic}
            
            if missing_topics:
                error_msg = f"Required topics missing: {', '.join(missing_topics)}"
                logger.error(error_msg)
                
                validation_result = {
                    "status": True,  # True because no error, just missing data
                    "value_status": False,
                    "value": {"Missing Required Topics": error_msg}
                }
                base_log_parser_module.validation_results["required_topics"] = validation_result
                base_log_parser_module.ulg_err["Required Topics Error"] = [validation_result]
                
                # Log detailed error
                self._log_validation_error(base_log_parser_module, prod_topics, current_topics, missing_topics)
            
            return base_log_parser_module
            
        except Exception as e:
            return self._handle_validation_error(base_log_parser_module, e)

    def _get_production_topics(self, base_log_parser_module):
        """Get topics from production log"""
        prod_log_path = f"config/prod_logs/{base_log_parser_module.ulog_config.drone_type}-{base_log_parser_module.ulog_config.fw_version}-ffprod.ulg"
        with open(prod_log_path, 'rb') as prod_log:
            prod_ulog = ULog(prod_log)
            return {d.name for d in prod_ulog.data_list}

    def _log_validation_error(self, base_module, prod_topics, current_topics, missing_topics):
        """Log detailed validation error information"""
        logger.error(f"Missing topics: {missing_topics}")

    def _handle_validation_error(self, base_module, error):
        """Handle validation exceptions"""
        error_msg = f"Error during topic validation: {str(error)}"
        logger.error(error_msg, exc_info=True)
        
        validation_result = {
            "status": False,
            "value_status": False,
            "value": {"Topic Validation Error": error_msg}
        }
        base_module.validation_results["validation_error"] = validation_result
        base_module.ulg_err["Required Topics Error"] = [validation_result]
        return base_module

    def _validate_missing_topics(self,missing_topics): 
        logger.info(f'validating missing ulog topics...')
        print(missing_topics)

    def get_results(self):
        """Public method to get processing results"""
        return self._process_ulg_and_get_result()