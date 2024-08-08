from utils.loadConfig import LoadConfig
from utils.get_vehicle_motion_state_ts import GetVehicleMotionStateTS

from modules.sensor_status import SensorStatus
from modules.battery_status import BatteryStatus
from modules.manual_control_setpoints import ManualControlSetpoint
from modules.check_firmware_status import FirmwareInfo
from modules.actuator_status import ActuatorStatus
from modules.parse_logged_messages import LoggedMessages
from modules.gps_status import GpsStatus
from modules.cpuload_status import cpuLoadStatus

class ProcessUlogData:
    def __init__(self,*args, **kwargs):
        self.ulog_file_object=kwargs.get("ulog_file_object")
        self.ulog_config = LoadConfig(ulog_file_object=self.ulog_file_object)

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

    def _process_ulog_data(self):
        if self.ulog_config.drone_type is None:    
            msg_dict={}
            msg_dict["status"] = False
            msg_dict["value_status"] = False

            msg_dict["value"] = {
                "Invalid fw":"Please check if drone is on acceptable firmware"
            }
        
            return [
                {"key": "Error: Unknown Fimmware", "value": msg_dict}
            ]
        
        ulg_data_dict = self._ulog_to_dict(self.ulog_file_object, self.ulog_config.drone_type)
        vehicle_motion_state_ts = GetVehicleMotionStateTS(
            vehicle_local_position=ulg_data_dict['vehicle_local_position'],
            vehicle_land_detected=ulg_data_dict["vehicle_land_detected"],
            manual_control_setpoint=ulg_data_dict['manual_control_setpoint'],
            ulog_config=self.ulog_config
        )
        
        hover_ts, vehicle_motion_ts = vehicle_motion_state_ts.get_motion_ts()
    
        if len(hover_ts) == 0:  
            msg_dict={}
            msg_dict["status"] = False
            msg_dict["value_status"] = False

            msg_dict["value"] = {
                "No hover timestamps preset":"Please upload log that contains some sections of hover flight"
            }
        
            return [
                {"key": "Error: Invalid flight log", "value": msg_dict}
            ]
        else: 
            check_firmware_status_instance = FirmwareInfo(ulog_config=self.ulog_config)

            battery_status_instance = BatteryStatus(
                bat0_data=ulg_data_dict['battery_status_0'],
                bat1_data=ulg_data_dict['battery_status_1'],
                hover_ts=hover_ts,
                vehicle_land_detected_dict = ulg_data_dict['vehicle_land_detected'],
                ulog_config=self.ulog_config
            )

            manual_control_setpoints_instance = ManualControlSetpoint(
                manual_control_setpoint=ulg_data_dict['manual_control_setpoint'],
                vehicle_local_position=ulg_data_dict['vehicle_local_position'], 
                vehicle_status = ulg_data_dict['vehicle_status'], 
                vehicle_land_detected_dict = ulg_data_dict['vehicle_land_detected'],
                hover_ts=hover_ts,
                in_motion_ts=vehicle_motion_ts, 
                ulog_config=self.ulog_config
            )

            gps_status_instance = GpsStatus(
                data=ulg_data_dict['vehicle_gps_position'],
                vehicle_land_detected_dict = ulg_data_dict['vehicle_land_detected'],
                ulog_config=self.ulog_config
            )

            actuator_status_instance = ActuatorStatus(
                actuator0_output_dict=ulg_data_dict['actuator_outputs_0'],
                actuator1_output_dict=ulg_data_dict['actuator_outputs_1'],
                actuator_controls0_dict=ulg_data_dict['actuator_controls_0'],
                vehicle_land_detected_dict = ulg_data_dict['vehicle_land_detected'],
                vehicle_status=ulg_data_dict['vehicle_status'],
                hover_ts=hover_ts,
                ulog_config=self.ulog_config
            )
            
            sensor_status_instance = SensorStatus(
                sensor_data=ulg_data_dict['sensor_combined'],
                hover_ts=hover_ts,
                fastforward_ts=vehicle_motion_state_ts.get_fast_forward_flight_ts(),
                ulog_config=self.ulog_config
            )

            cpu_load_instance = cpuLoadStatus(
                sensor_data=ulg_data_dict['cpuload'],
                vehicle_status=ulg_data_dict['vehicle_status'],
                vehicle_land_detected_dict = ulg_data_dict['vehicle_land_detected'],
                vehicle_local_position=ulg_data_dict['vehicle_local_position'], 
                ulog_config=self.ulog_config
            )

            logged_messages = LoggedMessages(
                ulog_object = self.ulog_file_object,
                ulog_config=self.ulog_config
            )

            results = [
                {"key": "Validate FW version", "value": check_firmware_status_instance.fw_ok()},
                {"key": "Validate logged messages", "value": logged_messages.check_logged_messages()},
                {"key": "RAW sensor values (Accel and Gyro)", "value": sensor_status_instance.accel_gyro_check()},
                {"key": "GPS status", "value": gps_status_instance.gps_ok()},
                {"key": "Actuator readings", "value": actuator_status_instance.check_actuator_outputs()},
                {"key": "Cpu and RAM Status", "value": cpu_load_instance.cpuload_OK()},
                {"key": "Manual control setpoint status", "value": manual_control_setpoints_instance.check_manual_control()},
                {"key": "Battery status", "value": battery_status_instance.batteries_ok()},
            ]

            return results

    def get_results(self): 
            return self._process_ulog_data()