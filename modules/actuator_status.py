class ActuatorStatus: 
    def __init__(self, *args, **kwargs):
        # TODO: also need params values to check what kind of motors are running 
        # TODO:monitor flight modes 
        self.actuator_output_main_dict = kwargs.get('actuator0_output_dict')
        self.actuator_output_aux_dict = kwargs.get('actuator1_output_dict')
        self.hover_ts = kwargs.get("hover_ts")
        self.log_thresholds = kwargs.get("log_thresholds")
    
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
        pass

    def check_actuator_outputs(self):
        actuator_outputs_status = {}

        actuator_outputs_status["status"] = self.actuator_thrust_hover_check()
        actuator_outputs_status["value"] = {
            "actuator_thrust_0.5_at_hover" : self.actuator_thrust_hover_check()
        }
        # actuator_outputs_status["actuator_aux_main_start_value_correct"] = self.check_aux_main_start_value()
        #TODO: Actuator outputs MAIN and AUX:no value should be greater than 1800 for X9, 1920 for DJI Alta X.
        #TODO: Motor currents: no full -30 to +60 stuttering except in the manual portion of flight where pitch/roll/yaw are being railed by pilot.
        #TODO: Actuator control thrust reached full (0.94) for at least 2 seconds during manual punchout.

        return actuator_outputs_status