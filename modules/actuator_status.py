import numpy as np
import bisect

from utils.get_vehicle_motion_state_ts import GetVehicleMotionStateTS

class ActuatorStatus: 
    def __init__(self, *args, **kwargs):
        self.actuator_output_main_dict = kwargs.get('actuator0_output_dict')
        self.actuator_controls0_dict = kwargs.get('actuator_controls0_dict')
        self.vehicle_status_dict=kwargs.get("vehicle_status")
        self.hover_ts = kwargs.get("hover_ts")
        self.ulog_config = kwargs.get("ulog_config")
        self.params_from_log=kwargs.get("params_from_log")
    
    def actuator_thrust_hover_check(self): 
    
        vehicle_motion_state_ts = GetVehicleMotionStateTS()
        closest_timestamps_to_hover_index = vehicle_motion_state_ts.find_closest_timestamps_indexes(self.actuator_controls0_dict["timestamp"], self.hover_ts, "actuator")

        fault_count = 0
        actuator_hvr_status_dict = {}
        actuator_hvr_status = None
        
        for index in closest_timestamps_to_hover_index:
            if self.actuator_controls0_dict["control[3]"][index] < self.ulog_config.get_threshold("actuator_thrust_hover")[0] or \
                self.actuator_controls0_dict["control[3]"][index] > self.ulog_config.get_threshold("actuator_thrust_hover")[1]: 
                fault_count += 1
        # print("avg actuator thrust output")
        # print((fault_count/len(closest_timestamps_to_hover_index))*100)
        # print("*******************************")
        if fault_count > 0:
            return False

        return True

    def check_aux_main_start_value(self): 
        #TODO improve the handling of this 
        vehicle_motion_state_ts = GetVehicleMotionStateTS()
        closest_timestamps_to_hover_index = vehicle_motion_state_ts.find_closest_timestamps_indexes(self.actuator_controls0_dict["timestamp"], self.hover_ts, "actuator")
        self.vehicle_status_dict["arming_state"]
        armed_ts = []
        counter = 10 # getting first 10 timestamps of drone when it was first armed
        for index, ts in  enumerate(self.vehicle_status_dict["arming_state"]): 
            if self.vehicle_status_dict["arming_state"][index] == 2 and counter > 0: 
                armed_ts.append(self.vehicle_status_dict["timestamp"][index]/1000000)
                counter-=1
        closest_timestamps_arming_indexes = vehicle_motion_state_ts.find_closest_timestamps_indexes(self.actuator_controls0_dict["timestamp"], armed_ts, "actuator")
        ts_index_first_armed = closest_timestamps_arming_indexes[0]
        
        if self.ulog_config.drone_type == "altax": 
            type_of_motor = self.ulog_config.params_from_ulog["FF_IESC_TYPE"]
        else: 
            type_of_motor = 3 # FF_IESC_TYPE 0,1,2 are taken byb alta already

        # DJI Motors with NO iESC board
        if type_of_motor == 0: 
            return False

        # DJI Motors with iESC board
        elif type_of_motor == 1:
            thresholds = self.ulog_config.get_threshold("actuator_aux_main_start_dji_iesc")
            if (self.actuator_output_main_dict["output[0]"][ts_index_first_armed] == thresholds).all() and\
                (self.actuator_output_main_dict["output[1]"][ts_index_first_armed] == thresholds).all() and\
                (self.actuator_output_main_dict["output[2]"][ts_index_first_armed] == thresholds).all() and\
                (self.actuator_output_main_dict["output[3]"][ts_index_first_armed] == thresholds).all(): 
                return True

        # Hobbywing Motors with iESC board
        elif type_of_motor == 2: 
            thresholds = self.ulog_config.get_threshold("actuator_aux_main_start_hw_iesc")
            if (self.actuator_output_main_dict["output[0]"][ts_index_first_armed] in thresholds) and\
                (self.actuator_output_main_dict["output[1]"][ts_index_first_armed] in thresholds) and\
                (self.actuator_output_main_dict["output[2]"][ts_index_first_armed] in thresholds) and\
                (self.actuator_output_main_dict["output[3]"][ts_index_first_armed] in thresholds): 
                return True
            else: 
                print("actuator output starting value = 2")
                print(self.actuator_output_main_dict["output[0]"][ts_index_first_armed])
                print(self.actuator_output_main_dict["output[1]"][ts_index_first_armed])
                print(self.actuator_output_main_dict["output[2]"][ts_index_first_armed])
                print(self.actuator_output_main_dict["output[3]"][ts_index_first_armed])
        
        elif type_of_motor == 3: 
            thresholds = self.ulog_config.get_threshold("actuator_aux_main_start_astro")
            if (self.actuator_output_main_dict["output[0]"][ts_index_first_armed] in thresholds) and\
                (self.actuator_output_main_dict["output[1]"][ts_index_first_armed] in thresholds) and\
                (self.actuator_output_main_dict["output[2]"][ts_index_first_armed] in thresholds) and\
                (self.actuator_output_main_dict["output[3]"][ts_index_first_armed] in thresholds): 
                return True
            else: 
                print("actuator outputs 1 starting value", self.actuator_output_main_dict["output[0]"][0], self.actuator_output_main_dict["timestamp"][closest_index])
                print("actuator outputs 2 starting value", self.actuator_output_main_dict["output[1]"][0], self.actuator_output_main_dict["timestamp"][closest_index])
                print("actuator outputs 3 starting value", self.actuator_output_main_dict["output[2]"][0], self.actuator_output_main_dict["timestamp"][closest_index])
                print("actuator outputs 4 starting value", self.actuator_output_main_dict["output[3]"][0], self.actuator_output_main_dict["timestamp"][closest_index])
        return False

    def actuator_yaw_outputs_mean_at_hover(self):
        vehicle_motion_state_ts = GetVehicleMotionStateTS()
        closest_timestamps_to_hover_index = vehicle_motion_state_ts.find_closest_timestamps_indexes(self.actuator_controls0_dict["timestamp"], self.hover_ts, "actuator")
        
        actuator_controls_yaw_sum=0
        actuator_controls_yaw_sum = sum(self.actuator_controls0_dict["control[2]"][i] for i in closest_timestamps_to_hover_index)
        actuator_controls_yaw_mean = actuator_controls_yaw_sum/len(closest_timestamps_to_hover_index)
        
        if actuator_controls_yaw_mean < 0.5: 
            return True
        else:
            return False

    def check_actuator_outputs(self):
        actuator_outputs_status = {}
        
        actuator_thrust_hover_check = self.actuator_thrust_hover_check()
        actuator_yaw_outputs_mean_at_hover = self.actuator_yaw_outputs_mean_at_hover() 
        check_aux_main_start_value = self.check_aux_main_start_value()

        actuator_outputs_status["status"] = actuator_thrust_hover_check and actuator_yaw_outputs_mean_at_hover and check_aux_main_start_value

        actuator_outputs_status["value_status"] = {
            "Actuator Thrust: 0.5 at hover" : actuator_thrust_hover_check,
            "Actuator controls: mean of yaw at hover": actuator_yaw_outputs_mean_at_hover,
            "Aux main : Starting value": check_aux_main_start_value
        }

        actuator_outputs_status["value"] = {
            "Actuator Thrust: 0.5 at hover" : actuator_thrust_hover_check,
            "Actuator controls: mean of yaw at hover": actuator_yaw_outputs_mean_at_hover,
            "Aux main : Starting value": check_aux_main_start_value,
        }
        # actuator_outputs_status["actuator_aux_main_start_value_correct"] = self.check_aux_main_start_value()
        #TODO: Motor currents: no full -30 to +60 stuttering except in the manual portion of flight where pitch/roll/yaw are being railed by pilot.
        #TODO: Actuator control thrust reached full (0.94) for at least 2 seconds during manual punchout.

        return actuator_outputs_status