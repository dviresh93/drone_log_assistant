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
        self.ulog_config = LoadConfig(ulog_file_object=self.ulog_file_object, ulog_file_name=kwargs.get("ulog_file_name"))
        self.hover_ts = None
        self.vehicle_motion_ts = None
        self.vehicle_not_landed_indexes = None
        self.processed_results_list=[]
        self.display_key_map = self._load_firmware_db()
        self.mutex_lock = threading.Lock()
        self.total_checks_count = 9
        self.log_processing_complete = False
        self.processing_complete=False
        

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

    def _log_ok(self, err_check): 
        if err_check=="drone_type":
            if self.ulog_config.drone_type is None: 
                msg_dict={}   
                msg_dict["status"] = False
                msg_dict["value_status"] = False
                msg_dict["value"] = {"Invalid fw":"Please check if drone is on acceptable firmware"}

                return [{"key": "Error: Unknown Firmware", "value": msg_dict}]
        
        elif err_check=="hover_ts_present":
            if len(self.hover_ts) == 0: # log needs to contain both hover and fast forwards flights  
                msg_dict={}
                msg_dict["status"] = False
                msg_dict["value_status"] = False
                msg_dict["value"] = {"No hover timestamps preset":"Please upload log that contains some sections of hover flight"}
            
                return [{"key": "Error: Invalid flight log", "value": msg_dict}]
        
        elif err_check=="vehicle_never_tookoff":
            if len(self.vehicle_not_landed_indexes) == 0: # log needs to contain both hover and fast forwards flights  
                msg_dict={}
                msg_dict["status"] = False
                msg_dict["value_status"] = False
                msg_dict["value"] = {"Drone never tookoff":"Please upload log where drone was flying"}
            
                return [{"key": "Error: Invalid flight log", "value": msg_dict}]
    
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
    
    def _process_ulog_no_hover_ts(self, ulog_data_dict):
        base_log_parser_module = BaseLogParserModule(
            ulog_config=self.ulog_config, 
            ulog_object = self.ulog_file_object, 
            hover_ts = None,
            vehicle_motion_ts = self.vehicle_motion_ts, 
            ulog_dict = ulog_data_dict
        )
        self._process_ulog_and_get_results(base_log_parser_module)

    def _process_ulog(self, ulog_data_dict): 
        base_log_parser_module = BaseLogParserModule(
            ulog_config=self.ulog_config, 
            ulog_object = self.ulog_file_object, 
            hover_ts = self.hover_ts,
            vehicle_motion_ts = self.vehicle_motion_ts, 
            ulog_dict = ulog_data_dict
        )
        self._process_ulog_and_get_results(base_log_parser_module)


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

    def _process_ulog_data(self):

        ulog_err = self._log_ok("drone_type") # check if the drone type is valid
        if ulog_err: 
            return ulog_err
        
        ulog_data_dict = self._ulog_to_dict(self.ulog_file_object, self.ulog_config.drone_type)
        vehicle_motion_state_ts = GetVehicleMotionStateTS(
            vehicle_local_position=ulog_data_dict['vehicle_local_position'],
            vehicle_land_detected=ulog_data_dict["vehicle_land_detected"],
            manual_control_setpoint=ulog_data_dict['manual_control_setpoint'],
            ulog_config=self.ulog_config
        )
        
        self.hover_ts, self.vehicle_motion_ts, self.vehicle_not_landed_indexes = vehicle_motion_state_ts.get_motion_ts()
            
        ulog_err = self._log_ok("vehicle_never_tookoff") # check if hover ts present 
        if ulog_err: 
            return ulog_err
        
        if len(self.hover_ts) == 0: 
            self._process_ulog_no_hover_ts(ulog_data_dict)
        else: 
            self._process_ulog(ulog_data_dict)       

        print("self.processed_results_list", self.processed_results_list)
        # ulog_err = self._log_ok("hover_ts_present") # check if hover ts present 
        # if ulog_err: 
        #     return ulog_err
        
        return self.processed_results_list


    def get_results(self):
        return self._process_ulog_data()

        