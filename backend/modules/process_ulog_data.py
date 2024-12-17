from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, wait  # Add this line

import threading  
import time
import yaml

from utils.loadConfig import LoadConfig
from utils.get_vehicle_motion_state_ts import GetVehicleMotionStateTS
# from utils.log_parser_output import logParserOutput 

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
    def __init__(self,*args, **kwargs):
        self.ulog_file_object=kwargs.get("ulog_file_object") 
        self.ulog_filename=kwargs.get("ulog_file_name")
        self.ulog_config = None
        self.ulg_err = [] 
        self.processed_results_list=[]
        self.display_key_map = None
        self.mutex_lock = threading.Lock()
        

    def _ulog_to_dict(self, ulog_file_object, drone_type): 
        data_dict = {}
        bat_count=0
        noutputs = 0 # for actuator outputs
        
        for data in ulog_file_object.data_list:
            if "battery_status" in data.name: 
                # having to handle this battery by battery basis because in data.name - both the 
                # battery are tagged as 'battery_status', so i am creating a counter variable that 
                # seperates out batteries 
                if bat_count == 0: 
                    data_dict["battery_status_0"] = data.data
                    bat_count+=1
                elif bat_count == 1: 
                    data_dict["battery_status_1"] = data.data
                    bat_count+=1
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
        # Get display key mapping from config
        display_key="disp_"+str(instance_name)
        result={"key": self.display_key_map.get(display_key), "value": instance_result.process_data()}
        
        with self.mutex_lock:
            self.processed_results_list.append(result)        


    def _process_ulog_and_get_results(self, base_log_parser_module):
        # threading optimized implementation, for faster execution
        with ThreadPoolExecutor() as executor:
            # Submit all tasks except the logging task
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

            # Wait for all the above tasks to complete
            wait(futures)

            # Now submit the logging task
            executor.submit(self._log_ulg_parsing_results, base_log_parser_module)

        # Wait for all threads to complete
        for future in futures:
            future.result()  # This will also raise exceptions if any occurred
        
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

    def _log_ulg_parsing_results(self, base_log_parser_module):
        log_ulg_parsing_results = LogUlgParsingResults(base_log_parser_module)
        log_ulg_parsing_results.log_data_to_txt()

    def _validate_ulg(self, ulog_config):
        error_details = {}  # Dictionary to collect all error messages
        
        if ulog_config.drone_type is None:
            error_details["Firmware Status"] = "Please check if drone is on acceptable firmware"
            
            msg_dict = {
                "status": False,
                "value_status": False,
                "value": error_details
            }
            self.ulg_err.append(msg_dict)
            
        return self.ulg_err

    def _validate_vehicle_motion_state(self, base_log_parser_module):
        error_details = {}  # Dictionary to collect all error messages
        
        if base_log_parser_module.hover_ts is None:
            error_details["Hover Status"] = "No hover sections present in the log"

        if base_log_parser_module.fastforward_ts is None:
            error_details["Fast Forward Status"] = "No velocities > 10 m/sec present in log"

        if base_log_parser_module.vehicle_motion_ts is None:
            error_details["Vehicle Motion Status"] = "Please re-upload valid log"

        if error_details:  # If we have any errors
            msg_dict = {
                "status": False,
                "value_status": False,
                "value": error_details  # All error messages in one value object
            }
            self.ulg_err.append(msg_dict)

        return self.ulg_err
        # if base_log_parser_module.vehicle_not_landed_indexes is None: # log needs to contain both hover and fast forwards flights  
        #     msg_dict={}
        #     msg_dict["status"] = False
        #     msg_dict["value_status"] = False
        #     msg_dict["value"] = {"Drone never tookoff":"Please upload log where drone was flying"}
        #     self.ulg_err.append(msg_dict)

                # return [{"key": "Error: Invalid flight log", "value": msg_dict}]

    def _update_base_class_with_vehicle_motion_ts(self, base_log_parser_module):
        vehicle_motion_state_instance = GetVehicleMotionStateTS(
            vehicle_local_position=base_log_parser_module.ulog_dict['vehicle_local_position'],
            vehicle_land_detected=base_log_parser_module.ulog_dict["vehicle_land_detected"],
            manual_control_setpoint=base_log_parser_module.ulog_dict['manual_control_setpoint'],
            ulog_config=base_log_parser_module.ulog_config
        )
        hover_ts, vehicle_motion_ts, fastforward_ts, vehicle_not_landed_indexes = vehicle_motion_state_instance.get_motion_ts()
        if len(hover_ts) > base_log_parser_module.ulog_config.get_threshold("vehicle_motion_hover_count_min"):  
            base_log_parser_module.hover_ts = hover_ts
        if len(fastforward_ts) > base_log_parser_module.ulog_config.get_threshold("vehicle_motion_fastforward_count_min"):  
            base_log_parser_module.fastforward_ts = fastforward_ts
        if len(vehicle_motion_ts) > base_log_parser_module.ulog_config.get_threshold("vehicle_inmotion_count_min"):  
            base_log_parser_module.vehicle_motion_ts = vehicle_motion_ts
        base_log_parser_module.vehicle_not_landed_indexes = vehicle_not_landed_indexes

        return base_log_parser_module
        
    def _process_ulog_data(self):
        self.display_key_map = self._load_firmware_db()

        ulog_config = LoadConfig(ulog_file_object=self.ulog_file_object, ulog_file_name=self.ulog_filename)        
        ulg_err = self._validate_ulg(ulog_config)

        if len(self.ulg_err) > 0:
            return [{"key": "ULOG ERR: Invalid log", "value": self.ulg_err[0]}]

        base_log_parser_module = BaseLogParserModule(
            ulog_config=ulog_config, 
            ulog_object = self.ulog_file_object, 
            ulog_filename = self.ulog_filename,
            ulog_dict = self._ulog_to_dict(self.ulog_file_object, ulog_config.drone_type),
            hover_ts = None, 
            fastforward_ts = None,
            vehicle_motion_ts = None
        )

        base_log_parser_module = self._update_base_class_with_vehicle_motion_ts(base_log_parser_module)
        ulg_err = self._validate_vehicle_motion_state(base_log_parser_module)
        
        # if len(self.ulg_err) > 0:
        #     return [{"key": "ULOG ERR: Vehicle Motion State", "value": self.ulg_err[0]}]

        self._process_ulog_and_get_results(base_log_parser_module)       
        
        if len(self.ulg_err) > 0:
            self.processed_results_list.append({"key": "ULOG WARN: Vehicle Motion State", "value": self.ulg_err[0]}) 
        return self.processed_results_list


    def get_results(self):
        return self._process_ulog_data()

        