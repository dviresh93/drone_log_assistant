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
from modules.pos_vel_estimate_status import PosVelEstimateStatus

from .base_module import BaseLogParserModule

class ProcessUlogData:
    def __init__(self,*args, **kwargs):
        self.ulog_file_object=kwargs.get("ulog_file_object") 
        self.ulog_config = LoadConfig(ulog_file_object=self.ulog_file_object, ulog_file_name=kwargs.get("ulog_file_name"))
        self.hover_ts = None
        self.vehicle_motion_ts = None
        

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

    def _process_ulog(self, ulog_data_dict): 
        base_log_parser_module = BaseLogParserModule(
            ulog_config=self.ulog_config, 
            ulog_object = self.ulog_file_object, 
            hover_ts = self.hover_ts,
            vehicle_motion_ts = self.vehicle_motion_ts, 
            ulog_dict = ulog_data_dict
        )

        check_firmware_status_instance = FirmwareInfo(base_log_parser_module)
        battery_status_instance = BatteryStatus(base_log_parser_module)        
        manual_control_setpoints_instance = ManualControlSetpoint(base_log_parser_module)
        gps_status_instance = GpsStatus(base_log_parser_module)
        actuator_status_instance = ActuatorStatus(base_log_parser_module)
        sensor_status_instance = SensorStatus(base_log_parser_module)
        cpu_load_instance = cpuLoadStatus(base_log_parser_module)
        logged_messages_instance = LoggedMessages(base_log_parser_module)
        param_diff_instance = ParamDiff(base_log_parser_module)
        posvel_estimate_status_instance = PosVelEstimateStatus(base_log_parser_module)

        log_ulg_parsing_results = LogUlgParsingResults(base_log_parser_module)

        # print(check_firmware_status_instance.process_data())
        results = [
            {"key": "Validate FW version", "value": check_firmware_status_instance.process_data()},
            {"key": "Validate logged messages", "value": logged_messages_instance.process_data()},
            {"key": "RAW sensor values (Accel and Gyro)", "value": sensor_status_instance.process_data()},
            {"key": "GPS status", "value": gps_status_instance.process_data()},
            {"key": "Actuator readings", "value": actuator_status_instance.process_data()},
            {"key": "Cpu and RAM Status", "value": cpu_load_instance.process_data()},
            {"key": "Manual control setpoint status", "value": manual_control_setpoints_instance.process_data()},
            {"key": "Battery status", "value": battery_status_instance.process_data()},
            {"key": "Param Diff", "value": param_diff_instance.process_data()}, 
            {"key": "Check Position & Velocity Tracking", "value": posvel_estimate_status_instance.process_data()}
        ]
        
        log_ulg_parsing_results.log_data_to_txt()

        return results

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
        
        self.hover_ts, self.vehicle_motion_ts = vehicle_motion_state_ts.get_motion_ts()
            
        ulog_err = self._log_ok("hover_ts_present") # check if hover ts present 
        if ulog_err: 
            return ulog_err
        
        results = self._process_ulog(ulog_data_dict)

        return results

    def get_results(self): 
            return self._process_ulog_data()