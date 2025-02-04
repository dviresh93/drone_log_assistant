from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, wait
from flask import Flask, request, jsonify, Response, send_file

import threading  
import time
import yaml

from pyulog import ULog

from utils.loadConfig import LoadConfig
from utils.get_vehicle_motion_state_ts import GetVehicleMotionStateTS
from utils.process_log_review_results import ProcessLogReviewResult

from modules.sensor_status import SensorStatus
from modules.battery_status import BatteryStatus
from modules.manual_control_setpoints import ManualControlSetpoint
from modules.check_firmware_status import FirmwareInfo
from modules.actuator_status import ActuatorStatus
from modules.parse_logged_messages import LoggedMessages
from modules.gps_status import GpsStatus
from modules.cpuload_status import cpuLoadStatus
from modules.log_ulg_results import LogUlgParsingResults
from modules.param_diff import ParamDiff
from modules.pos_vel_alt_estimate_status import PosVelAltEstimateStatus
from modules.ekf_innovations_status import EKFInnovationsStatus

from .base_module import BaseLogParserModule

class ProcessUlogData(threading.Thread):
    def __init__(self, *args, **kwargs):
        self.ulog_file_object = None # kwargs.get("ulog_file_object") 
        self.ulog_filename = None # kwargs.get("ulog_file_name")
        self.ulog_config = None
        self.ulg_err = [] 
        self.processed_results_list = []
        self.display_key_map = None
        self.mutex_lock = threading.Lock()
        self.processing_mode = kwargs.get("processing_mode")
        self.ulog_files= kwargs.get("ulog_files")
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

    def _get_sort_index(self, key):
        # Get the display key from the map if it exists
        display_key = next(
            (dk for dk, v in self.display_key_map.items() if v == key), 
            key
        )
        # print(display_key, self.display_order.index(display_key))
        # Return the index from display_order, or a large number if not found
        try:
            return self.display_order.index(display_key)
        except ValueError:
            return len(self.display_order)

    def _ulog_to_dict(self, ulog_file_object, drone_type): 
        data_dict = {}
        bat_count = 0
        noutputs = 0 # for actuator outputs
        
        for data in ulog_file_object.data_list:
            if "battery_status" in data.name: 
                if bat_count == 0: 
                    data_dict["battery_status_0"] = data.data
                    bat_count += 1
                elif bat_count == 1: 
                    data_dict["battery_status_1"] = data.data
                    bat_count += 1
            if "actuator_outputs" in data.name: 
                noutputs = data.data['noutputs']    
                if drone_type == "altax":
                    if len(noutputs) > 0 and noutputs[0] == 8:
                        data_dict['actuator_outputs_0'] = data.data
                    if len(noutputs) > 1 and noutputs[1] == 4:
                        data_dict['actuator_outputs_1'] = data.data
                elif drone_type == "astro":
                    if len(noutputs) > 0 and noutputs[0] == 4:
                        data_dict['actuator_outputs_0'] = data.data
                    if len(noutputs) > 1 and noutputs[1] == 4:
                        data_dict['actuator_outputs_1'] = data.data
            else: 
                data_dict[data.name] = data.data

        return data_dict
    
    def _load_firmware_db(self):
        file_location = f"config/ulg_app_thr/display_key_map.yaml"
        with open(file_location, 'r') as file:
            return yaml.safe_load(file)

    def _update_results(self, instance_name, instance_result): 
        display_key = "disp_" + str(instance_name)
        result = {
            "key": self.display_key_map.get(display_key),
            "value": instance_result.process_data()
        }
        
        with self.mutex_lock:
            self.processed_results_list.append(result)

    def _process_ulog_and_get_results(self, base_log_parser_module):
        with ThreadPoolExecutor() as executor:
            if self.processing_mode == "single": 
                futures = [
                    executor.submit(self._check_fw_status, base_log_parser_module),
                    executor.submit(self._check_battery_status, base_log_parser_module),
                    executor.submit(self._check_manual_control_setpoint_status, base_log_parser_module),
                    executor.submit(self._check_gps_status, base_log_parser_module),
                    executor.submit(self._check_actuator_status, base_log_parser_module),
                    executor.submit(self._check_sensor_status, base_log_parser_module),
                    executor.submit(self._check_cpu_load_status, base_log_parser_module),
                    executor.submit(self._check_logged_messages_status, base_log_parser_module),
                    executor.submit(self._check_param_diff_status, base_log_parser_module),
                    executor.submit(self._check_posvelalt_estimate_status, base_log_parser_module),
                    executor.submit(self._check_ekf_innovations_status, base_log_parser_module)
                ]
                wait(futures)

                for future in futures:
                    future.result()
            elif self.processing_mode == "batch": # dont compute param diff in batch mode
                futures = [
                    executor.submit(self._check_fw_status, base_log_parser_module),
                    executor.submit(self._check_battery_status, base_log_parser_module),
                    executor.submit(self._check_manual_control_setpoint_status, base_log_parser_module),
                    executor.submit(self._check_gps_status, base_log_parser_module),
                    executor.submit(self._check_actuator_status, base_log_parser_module),
                    executor.submit(self._check_sensor_status, base_log_parser_module),
                    executor.submit(self._check_cpu_load_status, base_log_parser_module),
                    executor.submit(self._check_logged_messages_status, base_log_parser_module),
                    executor.submit(self._check_posvelalt_estimate_status, base_log_parser_module),
                    executor.submit(self._check_ekf_innovations_status, base_log_parser_module)
                ]
                wait(futures) 
        return 

    def _check_fw_status(self, base_log_parser_module): 
        check_firmware_status_instance = FirmwareInfo(base_log_parser_module)
        self._update_results("check_firmware_status_instance", check_firmware_status_instance)

    def _check_battery_status(self, base_log_parser_module): 
        battery_status_instance = BatteryStatus(base_log_parser_module)
        self._update_results("battery_status_instance", battery_status_instance)
        
    def _check_manual_control_setpoint_status(self, base_log_parser_module):
        manual_control_setpoints_instance = ManualControlSetpoint(base_log_parser_module)
        self._update_results("manual_control_setpoints_instance", manual_control_setpoints_instance)

    def _check_gps_status(self, base_log_parser_module):
        gps_status_instance = GpsStatus(base_log_parser_module)
        self._update_results("gps_status_instance", gps_status_instance)

    def _check_actuator_status(self, base_log_parser_module):
        actuator_status_instance = ActuatorStatus(base_log_parser_module)
        self._update_results("actuator_status_instance", actuator_status_instance)

    def _check_sensor_status(self, base_log_parser_module):
        sensor_status_instance = SensorStatus(base_log_parser_module)
        self._update_results("sensor_status_instance", sensor_status_instance)

    def _check_cpu_load_status(self, base_log_parser_module):
        cpu_load_instance = cpuLoadStatus(base_log_parser_module)
        self._update_results("cpu_load_instance", cpu_load_instance)

    def _check_logged_messages_status(self, base_log_parser_module):
        logged_messages_instance = LoggedMessages(base_log_parser_module)
        self._update_results("logged_messages_instance", logged_messages_instance)

    def _check_param_diff_status(self, base_log_parser_module):
        param_diff_instance = ParamDiff(base_log_parser_module)
        self._update_results("param_diff_instance", param_diff_instance)

    def _check_posvelalt_estimate_status(self, base_log_parser_module):
        posvelalt_estimate_instance = PosVelAltEstimateStatus(base_log_parser_module)
        self._update_results("posvelalt_estimate_instance", posvelalt_estimate_instance)

    def _check_ekf_innovations_status(self, base_log_parser_module):
        ekf_innovations_instance = EKFInnovationsStatus(base_log_parser_module)
        self._update_results("ekf_innovations_instance", ekf_innovations_instance)

    def _log_ulg_parsing_results(self, base_log_parser_module, ulg_err_dict=None, batch_ulg_results=None):
        if self.processing_mode == 'single': 
            log_ulg_parsing_results = LogUlgParsingResults(base_log_parser_module)
            log_ulg_parsing_results.log_data_to_txt(ulg_err_dict = ulg_err_dict)
        elif self.processing_mode == "batch":
            log_ulg_parsing_results = LogUlgParsingResults(base_log_parser_module)
            log_ulg_parsing_results.log_data_to_txt(batch_ulg_results=batch_ulg_results)

    def _validate_ulg(self, ulog_config):
        err_details = {}
        if ulog_config.drone_type is None:
            error_details={}
            error_details["Invalid FW"] = f"Git sha# {ulog_config.ulog_file_object.msg_info_dict['ver_sw'][:6]}"
            err_details = {
                "status": False,
                "value_status": False,
                "value": error_details
            }
        
        topic_found = False 
        for topic in ulog_config.ulog_file_object.data_list:
            if topic.name == "vehicle_local_position": 
                topic_found = True 
        
        if not topic_found:
            error_details={}
            error_details["No vehicle pos data"] = "vehicle_local_position topic not present"
            err_details = {
                "status": False,
                "value_status": False,
                "value": error_details
            }
    
        return err_details 

    def _validate_vehicle_motion_state(self, base_log_parser_module):
        error_details = {}
        err_dict={}
        if (base_log_parser_module.ulog_config.drone_type == "astro" and base_log_parser_module.is_blue):
            error_details["No vehicle pos data"] = "vehicle_local_position topic not present"
            err_dict = {
                "status": False,
            "value_status": False,
                "value": error_details
            }
            return err_dict
        if len(base_log_parser_module.hover_ts) == 0:
            error_details["Hover Status"] = "No hover sections present in the log"

        if len(base_log_parser_module.fastforward_ts) == 0:
            error_details["Fast Forward Status"] = "No velocities > 10 m/sec present in log"

        if base_log_parser_module.vehicle_motion_ts is None:
            if len(base_log_parser_module.vehicle_not_landed_indexes) < \
                base_log_parser_module.ulog_config.get_threshold("vehicle_not_landed_count_min"):
                
                error_details["Drone never tookoff"] = "Please re-upload an actual flight log"
            else: 
                error_details["No motion ts"] = "No motion timestamps detected"
                
        if error_details:
            err_dict = {
                "status": False,
                "value_status": False,
                "value": error_details
            }
        
        return err_dict

    def _update_base_class_with_vehicle_motion_ts(self, base_log_parser_module):
        if (base_log_parser_module.ulog_config.drone_type == "astro" and base_log_parser_module.is_blue):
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
    
    def _is_blue_variant(self, ulog_config): 
        blue_autostart_values = [4512, 1002014]
        if ulog_config.params_from_ulog["SYS_AUTOSTART"] in blue_autostart_values: 
            return True
        else:
            return False
    
    def _get_ts_windows(self, base_log_parser_module, motion_type):
        timestamps = []
        diff_thr = 3

        start_idx = 0
        end_idx = 0
        interval = []
        timestamps=[]

        if motion_type == "hover": 
            timestamps = base_log_parser_module.hover_ts
        elif motion_type == "movement":
            timestamps = base_log_parser_module.vehicle_motion_ts
        elif motion_type == "fastforward":
            timestamps = base_log_parser_module.fastforward_ts

        # using sliding window approach to get all the timestamps
        while(end_idx < len(timestamps)-1):
            ts_interval = []
            ts_interval.append(round(timestamps[start_idx], 2))

            diff = 0
            while diff < diff_thr and end_idx < len(timestamps)-1: 
                end_idx += 1
                diff = timestamps[end_idx] - timestamps[end_idx-1]
                
            ts_interval.append(round(timestamps[end_idx-1], 2))
            start_idx = end_idx
            interval.append(ts_interval)
            
        return interval

    def _process_single_ulog_file(self):
        base_log_parser_module = BaseLogParserModule()
        customer_log_file = self.ulog_files[0]
        
        self.ulog_file_object = ULog(customer_log_file.stream)
        self.ulog_filename = customer_log_file.filename[:-4]
        self.display_key_map = self._load_firmware_db()
        
        print("customer_log_file", self.ulog_filename)

        # Set base class properties
        base_log_parser_module.ulog_object = self.ulog_file_object
        base_log_parser_module.ulog_config = LoadConfig(
            ulog_file_object=self.ulog_file_object, 
            ulog_file_name=self.ulog_filename
        )
        base_log_parser_module.ulog_filename = self.ulog_filename
        base_log_parser_module.processing_mode = self.processing_mode

        # Initial validation
        err_details = self._validate_ulg(base_log_parser_module.ulog_config)
        bad_ulg = False

        if err_details:
            if "Invalid FW" in err_details["value"].keys():
                return [{"key": "ULOG ERR: Invalid log", "value": err_details}]
            if "No vehicle pos data" in err_details["value"].keys():
                return [{"key": "ULOG ERR: No pos data", "value": err_details}]

        # Process ULog data if validation passed
        base_log_parser_module.ulog_dict = self._ulog_to_dict(
            base_log_parser_module.ulog_object, 
            base_log_parser_module.ulog_config.drone_type
        )
        base_log_parser_module.is_blue = self._is_blue_variant(base_log_parser_module.ulog_config)

        # Update vehicle motion timestamps
        base_log_parser_module = self._update_base_class_with_vehicle_motion_ts(base_log_parser_module) 
        err_details = self._validate_vehicle_motion_state(base_log_parser_module)
        
        # Check for critical motion errors
        if err_details and "No motion ts" in err_details["value"].keys():  
            return [{"key": "BAD ULOG",
                    "value": {
                        "status": False,
                        "value_status": False,
                        "value": {"Error": "No vehicle motion detected"}
                    }}]

        # Process results
        base_log_parser_module.process_log_review_result = ProcessLogReviewResult(ulog_config=base_log_parser_module.ulog_config)
        self._process_ulog_and_get_results(base_log_parser_module)

        # Prepare error dictionary
        ulg_err_dict = {
            "filename": self.ulog_filename,
            "result": base_log_parser_module.log_output
        }
        if err_details: 
            ulg_err_dict["error"] = [err_details]

        # Get timestamp windows
        hover_ts_window = self._get_ts_windows(base_log_parser_module, "hover")
        movement_ts_window = self._get_ts_windows(base_log_parser_module, "movement")
        fastforward_ts_window = self._get_ts_windows(base_log_parser_module, "fastforward")

        # Update base module with windows
        base_log_parser_module.hover_ts_window = hover_ts_window
        base_log_parser_module.movement_ts_window = movement_ts_window
        base_log_parser_module.fastforward_ts_window = fastforward_ts_window

        # Add timestamps to results
        self.processed_results_list.append({
            "key": "Timestamps",
            "value": {
                "hover": hover_ts_window,
                "movement": movement_ts_window,
                "fastforward": fastforward_ts_window
            }
        })
        
        # Log results
        self._log_ulg_parsing_results(base_log_parser_module, ulg_err_dict=ulg_err_dict)
        
        # Add any errors to results
        if 'error' in ulg_err_dict:
            self.processed_results_list.append({
                "key": "ULOG WARN: Vehicle motion state", 
                "value": ulg_err_dict["error"][0]
            })

        # Sort and return results
        return sorted(
            self.processed_results_list,
            key=lambda x: self._get_sort_index(x['key'])
        )
    
    def _process_batch_ulog_file(self):
        self.display_key_map = self._load_firmware_db()
        batch_log_file_results = []
        bad_ulg = False
        base_log_parser_module = BaseLogParserModule()

        for file in self.ulog_files:
            try:
                self.ulog_filename = file.filename.split('/')[-1].split('.')[0]
                print("processing file:", self.ulog_filename)
                
                # Try to create ULog object
                try:
                    self.ulog_file_object = ULog(file.stream)
                except (TypeError, UnicodeDecodeError) as e:
                    error_details = {"Invalid File Type": f"Upload a valid ulg file {self.ulog_filename}"}
                    batch_log_file_results.append({
                        "filename": self.ulog_filename,
                        "result": [],
                        "error": {
                            "status": False,
                            "value_status": False,
                            "value": error_details
                        }
                    })
                    continue  # Skip to next file

                # Continue with rest of processing...
                base_log_parser_module.ulog_object = self.ulog_file_object
                base_log_parser_module.ulog_config = LoadConfig(ulog_file_object=self.ulog_file_object, ulog_file_name=self.ulog_filename)        
                base_log_parser_module.ulog_filename = self.ulog_filename
                base_log_parser_module.processing_mode = self.processing_mode

                # validate ulg file 
                err_details = self._validate_ulg(base_log_parser_module.ulog_config)
        
                if err_details and "Invalid FW" in err_details["value"].keys():
                    bad_ulg = True
                    # return [{"key": "ULOG ERR: Invalid log", "value": err_details}]
                
                if err_details and "No vehicle pos data" in err_details["value"].keys():
                    bad_ulg = True
                    # return [{"key": "ULOG ERR: No pos data", "value": err_details}]

                if not bad_ulg: 
                    
                    base_log_parser_module.ulog_dict = self._ulog_to_dict(base_log_parser_module.ulog_object, base_log_parser_module.ulog_config.drone_type)
                    base_log_parser_module.is_blue = self._is_blue_variant(base_log_parser_module.ulog_config)
                        
                    hover_ts_window = self._get_ts_windows(base_log_parser_module, "hover")
                    movement_ts_window = self._get_ts_windows(base_log_parser_module, "movement")
                    fastforward_ts_window = self._get_ts_windows(base_log_parser_module, "fastforward")

                    base_log_parser_module.hover_ts_window = hover_ts_window
                    base_log_parser_module.movement_ts_window = movement_ts_window
                    base_log_parser_module.fastforward_ts_window = fastforward_ts_window

                    base_log_parser_module = self._update_base_class_with_vehicle_motion_ts(base_log_parser_module) 

                    err_details = self._validate_vehicle_motion_state(base_log_parser_module)
            
                    # checking to see if there are any critical messages
                    if err_details and "No motion ts" in err_details["value"].keys():  
                        return [{"key": "BAD ULOG",
                                "value": {
                                    "status": False,
                                    "value_status": False,
                                    "value": {"Error": "No vehicle motion detected"}
                                }}]
                    self._process_ulog_and_get_results(base_log_parser_module)
                    
                ulg_dict = {
                    "filename": base_log_parser_module.ulog_filename,
                    "result": base_log_parser_module.log_output,
                    "error": err_details
                }
                batch_log_file_results.append(ulg_dict)

            except Exception as e:
                # Catch any other unexpected errors for this file
                error_details = {"Processing Error": f"Error processing {self.ulog_filename}: {str(e)}"}
                batch_log_file_results.append({
                    "filename": self.ulog_filename,
                    "result": [],
                    "error": {
                        "status": False,
                        "value_status": False,
                        "value": error_details
                    }
                })
                continue  # Move to next file

        self._log_ulg_parsing_results(base_log_parser_module, batch_ulg_results=batch_log_file_results)

    def get_results(self):
        
        if self.processing_mode == "single":
            return self._process_single_ulog_file()

        elif self.processing_mode == "batch":
            self._process_batch_ulog_file()
            msg_dict={}
            msg_dict["status"] = True
            msg_dict["value_status"] = True
            msg_dict["value"] = {"Batch processing complete":"Please download the results"}
            return [{"key": "Batch processing Complete!", "value": msg_dict}]