import numpy as np

class ActuatorStatus: 
    def __init__(self, *args, **kwargs):
        # TODO: also need params values to check what kind of motors are running 
        # TODO:monitor flight modes 
        self.actuator_output_main_dict = kwargs.get('actuator0_output_dict')
        self.actuator_output_aux_dict = kwargs.get('actuator1_output_dict')
        self.vehicle_status_dict=kwargs.get("vehicle_status")
        self.hover_ts = kwargs.get("hover_ts")
        self.log_thresholds = kwargs.get("log_thresholds")
        self.params_from_log=kwargs.get("params_from_log")
    
    def actuator_thrust_hover_check(self): 
        actuator_thrust_hover = [self.actuator_output_main_dict["output[3]"][i] for i, ts in enumerate(self.hover_ts) if ts in self.hover_ts]    

        fault_count = 0
        for thrust in actuator_thrust_hover: 
            if thrust < self.log_thresholds.get_threshold("actuator_thrust_hover")[0] or thrust > self.log_thresholds.get_threshold("actuator_thrust_hover")[1]:
                fault_count += 1

        if fault_count > 0:
            return False
        
        return True


    def check_aux_main_start_value(self): 
        #TODO compare parameters to see what kind of motors is the drone using
        type_of_motor = self.params_from_log.get("FF_IESC_TYPE")
        actuator_output_0 = 0
        num_of_samples = 0

        # this will fliter out cases where get log from boot
        # get the first timestamp of when drone was armed
        index = 0
        for value in self.vehicle_status_dict["arming_state"]:
            if value == 2: 
                armed_ts = self.vehicle_status_dict["timestamp"][index]
                break
            index += 1

        # Initialize variables to find the closest timestamp and its index
        closest_timestamp = None
        closest_index = -1
        smallest_diff = float('inf')
        
        for i, ts in enumerate(self.actuator_output_main_dict["timestamp"]):
            diff = abs(ts - armed_ts)
            if np.isscalar(diff) and diff < smallest_diff:
                smallest_diff = diff
                closest_timestamp = ts
                closest_index = i

        # DJI Motors with NO iESC board
        if type_of_motor == 0: 
            return False

        # DJI Motors with iESC board
        elif type_of_motor == 1:
            thresholds = self.log_thresholds.get_threshold("actuator_aux_main_start_dji_iesc")
            if (self.actuator_output_main_dict["output[0]"][closest_index] == thresholds).all() and\
                (self.actuator_output_main_dict["output[1]"][closest_index] == thresholds).all() and\
                (self.actuator_output_main_dict["output[2]"][closest_index] == thresholds).all(): 
                return True

        # Hobbywing Motors with iESC board
        elif type_of_motor == 2: 
            thresholds = self.log_thresholds.get_threshold("actuator_aux_main_start_hw_iesc")
            if (self.actuator_output_main_dict["output[0]"][closest_index] in thresholds) and\
                (self.actuator_output_main_dict["output[1]"][closest_index] in thresholds) and\
                (self.actuator_output_main_dict["output[2]"][closest_index] in thresholds): 
                return True

        return False

    def check_actuator_outputs(self):
        actuator_outputs_status = {}

        actuator_outputs_status["status"] = self.actuator_thrust_hover_check()

        actuator_outputs_status["value"] = {
            "actuator_thrust_0.5_at_hover" : self.actuator_thrust_hover_check(),
            "aux_main_starting_value": self.check_aux_main_start_value(),
            "aux_main_output_values": self.check_aux_main_start_value()
        }
        # actuator_outputs_status["actuator_aux_main_start_value_correct"] = self.check_aux_main_start_value()
        #TODO: Actuator outputs MAIN and AUX:no value should be greater than 1800 for X9, 1920 for DJI Alta X.
        #TODO: Motor currents: no full -30 to +60 stuttering except in the manual portion of flight where pitch/roll/yaw are being railed by pilot.
        #TODO: Actuator control thrust reached full (0.94) for at least 2 seconds during manual punchout.

        return actuator_outputs_status