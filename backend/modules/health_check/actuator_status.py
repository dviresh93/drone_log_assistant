import numpy as np
import bisect
from modules.health_check.base_health_check import BaseHealthCheck

class ActuatorStatus(BaseHealthCheck):
    def get_required_topics(self):
        return [
            "actuator_outputs_0",
            "actuator_controls_0",
            "vehicle_status",
            "esc_status"
        ]

    def reset(self):
        """Reset all instance variables to ensure clean state between file processing"""
        self.ulog_config = None
        self.vehicle_motion_state_instance = None
        self.process_log_review_result = None
        
        self.hover_ts = []
        self.vehicle_motion_ts = []

        self.actuator_output_main_dict = {}
        self.actuator_controls0_dict = {}
        self.vehicle_status_dict = {}
        self.esc_status = {}
        
        self.log_output = []

    def __init__(self, base_module_class):
        super().__init__(base_module_class)
        self.reset()  # Start with clean state
        
        # Initialize from base module class
        self.ulog_config = base_module_class.ulog_config
        self.vehicle_motion_state_instance = base_module_class.vehicle_motion_state_instance
        self.process_log_review_result = base_module_class.process_log_review_result
        
        self.hover_ts = base_module_class.hover_ts
        self.vehicle_motion_ts = base_module_class.vehicle_motion_ts

        if not self.validation_result:
            self.actuator_output_main_dict = self.topic_data["actuator_outputs_0"]
            self.actuator_controls0_dict = self.topic_data["actuator_controls_0"]
            self.vehicle_status_dict = self.topic_data["vehicle_status"]
            self.esc_status = self.topic_data["esc_status"]
        
        self.log_output = base_module_class.log_output
    
    def _get_topic_data(self, base_module_class, topic_name):
        if topic_name not in  base_module_class.ulog_dict: 
            return None 
        else: return base_module_class.ulog_dict[topic_name]

    def _actuator_thrust_hover_check(self, timestamp_indexes): 
        hover_check_listdict=[]
        actuator_hvr_status_dict = {}
        actuator_hvr_status = None
        mean_sum=0
        
        if self.actuator_controls0_dict:
            for index in timestamp_indexes:
                mean_sum+=self.actuator_controls0_dict["control[3]"][index]
            
            actuator_thrust_hover_mean = mean_sum/len(timestamp_indexes)

            if actuator_thrust_hover_mean < self.ulog_config.get_threshold("actuator_thrust_hover")[0] or \
                actuator_thrust_hover_mean > self.ulog_config.get_threshold("actuator_thrust_hover")[1]: 
                hover_check_dict = {}
                hover_check_dict[99999999]=actuator_thrust_hover_mean
                hover_check_listdict.append(hover_check_dict)
        return hover_check_listdict

    def _check_aux_main_start_value(self): 
        if self.vehicle_status_dict and self.actuator_output_main_dict:
            armed_ts = []
            aux_main_start_value_listdict=[]
            counter = 10 # getting first 10 timestamps of drone when it was first armed
            for index, ts in  enumerate(self.vehicle_status_dict["arming_state"]): 
                if self.vehicle_status_dict["arming_state"][index] == 2 and counter > 0: 
                    armed_ts.append(self.vehicle_status_dict["timestamp"][index]/1000000)
                    counter-=1
            
            closest_timestamps_arming_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.actuator_output_main_dict["timestamp"], armed_ts)
            ts_index_first_armed = closest_timestamps_arming_indexes[0]
            closest_timestamps_arming_indexes
        
            if self.ulog_config.drone_type == "altax": 
                type_of_motor = self.ulog_config.params_from_ulog["FF_IESC_TYPE"]
            else: 
                type_of_motor = 3 # FF_IESC_TYPE 0,1,2 are taken byb alta already

            # DJI Motors with NO iESC board
            if type_of_motor == 0:
                #@TODO handle this better in the future: notify that no iesc board
                pass # do nothing as it does not have an iesc board, so no esc data coming through

            # DJI Motors with iESC board
            elif type_of_motor == 1:
                thresholds = self.ulog_config.get_threshold("actuator_aux_main_start_dji_iesc")
                if not (self.actuator_output_main_dict["output[0]"][ts_index_first_armed] == thresholds).all() and\
                    (self.actuator_output_main_dict["output[1]"][ts_index_first_armed] == thresholds).all() and\
                    (self.actuator_output_main_dict["output[2]"][ts_index_first_armed] == thresholds).all() and\
                    (self.actuator_output_main_dict["output[3]"][ts_index_first_armed] == thresholds).all(): 
                    aux_main_start_value_dict={}
                    aux_main_start_value_dict[99999999]=[self.actuator_output_main_dict["output[0]"][ts_index_first_armed], self.actuator_output_main_dict["output[1]"][ts_index_first_armed], self.actuator_output_main_dict["output[2]"][ts_index_first_armed], self.actuator_output_main_dict["output[3]"][ts_index_first_armed]]
                    aux_main_start_value_listdict.append(aux_main_start_value_dict)
                    

            # Hobbywing Motors with iESC board
            elif type_of_motor == 2: 
                thresholds = self.ulog_config.get_threshold("actuator_aux_main_start_hw_iesc")
                if not (self.actuator_output_main_dict["output[0]"][ts_index_first_armed] in thresholds) and\
                    (self.actuator_output_main_dict["output[1]"][ts_index_first_armed] in thresholds) and\
                    (self.actuator_output_main_dict["output[2]"][ts_index_first_armed] in thresholds) and\
                    (self.actuator_output_main_dict["output[3]"][ts_index_first_armed] in thresholds): 
                    aux_main_start_value_dict={}
                    aux_main_start_value_dict[99999999]=[self.actuator_output_main_dict["output[0]"][ts_index_first_armed], self.actuator_output_main_dict["output[1]"][ts_index_first_armed], self.actuator_output_main_dict["output[2]"][ts_index_first_armed], self.actuator_output_main_dict["output[3]"][ts_index_first_armed]]
                    aux_main_start_value_listdict.append(aux_main_start_value_dict)

            elif type_of_motor == 3: 
                thresholds = self.ulog_config.get_threshold("actuator_aux_main_start_astro")
                if not (self.actuator_output_main_dict["output[0]"][ts_index_first_armed] in thresholds) and\
                    (self.actuator_output_main_dict["output[1]"][ts_index_first_armed] in thresholds) and\
                    (self.actuator_output_main_dict["output[2]"][ts_index_first_armed] in thresholds) and\
                    (self.actuator_output_main_dict["output[3]"][ts_index_first_armed] in thresholds): 
                    aux_main_start_value_dict={}
                    aux_main_start_value_dict[99999999]=[self.actuator_output_main_dict["output[0]"][ts_index_first_armed], self.actuator_output_main_dict["output[1]"][ts_index_first_armed], self.actuator_output_main_dict["output[2]"][ts_index_first_armed], self.actuator_output_main_dict["output[3]"][ts_index_first_armed]]
                    aux_main_start_value_listdict.append(aux_main_start_value_dict)
        return aux_main_start_value_listdict

    def _actuator_yaw_outputs_mean_at_hover(self, timestamp_indexes):
        if self.actuator_controls0_dict: 
            actuator_mean_hover_listdict = []
            
            actuator_controls_yaw_sum=0
            actuator_controls_yaw_sum = sum(self.actuator_controls0_dict["control[2]"][i] for i in timestamp_indexes)
            actuator_controls_yaw_mean = actuator_controls_yaw_sum/len(timestamp_indexes)
            
            if (actuator_controls_yaw_mean > self.ulog_config.get_threshold("actuator_yaw_outputs_mean_at_hover")[0]) or \
                (actuator_controls_yaw_mean < self.ulog_config.get_threshold("actuator_yaw_outputs_mean_at_hover")[1]):

                actuator_mean_hover_dict = {}
                actuator_mean_hover_dict[99999999]=actuator_controls_yaw_mean
                actuator_mean_hover_listdict.append(actuator_mean_hover_dict)
        
        return actuator_mean_hover_listdict
    
    def _check_esc_faults_errors(self): 
        esc0_failure_listdict=[]
        esc1_failure_listdict=[]
        esc2_failure_listdict=[]
        esc3_failure_listdict=[]

        if self.ulog_config.drone_type == "astro" and self.esc_status: 
            for idx in range(len(self.esc_status["timestamp"])):
                if self.esc_status["esc[0].failures"][idx] > 0: 
                    fault={}
                    fault[self.esc_status["timestamp"][idx]/10e6] = self.esc_status["esc[0].failures"][idx]
                    esc0_failure_listdict.append(fault)
                if self.esc_status["esc[1].failures"][idx] > 0: 
                    fault={}
                    fault[self.esc_status["timestamp"][idx]/10e6] = self.esc_status["esc[1].failures"][idx]
                    esc1_failure_listdict.append(fault)
                if self.esc_status["esc[2].failures"][idx] > 0: 
                    fault={}
                    fault[self.esc_status["timestamp"][idx]/10e6] = self.esc_status["esc[2].failures"][idx]
                    esc2_failure_listdict.append(fault)
                if self.esc_status["esc[3].failures"][idx] > 0: 
                    fault={}
                    fault[self.esc_status["timestamp"][idx]/10e6] = self.esc_status["esc[3].failures"][idx]
                    esc3_failure_listdict.append(fault)
        return esc0_failure_listdict, esc1_failure_listdict, esc2_failure_listdict, esc3_failure_listdict

    
    def process_data(self):
        # @TODO: check for esc voltages and currents   
        # Clear previous data
        actuator_status_dict = {}
        log_fault_data = {}
        
        esc0_failure_listdict, esc1_failure_listdict, esc2_failure_listdict, esc3_failure_listdict = self._check_esc_faults_errors()
        
        log_fault_data["log_esc0_failure"] = esc0_failure_listdict
        log_fault_data["log_esc1_failure"] = esc1_failure_listdict
        log_fault_data["log_esc2_failure"] = esc2_failure_listdict
        log_fault_data["log_esc3_failure"] = esc3_failure_listdict
        actuator_status_dict = self.process_log_review_result.display_to_ui(esc0_failure_listdict, "disp_esc0_failure", actuator_status_dict)
        actuator_status_dict = self.process_log_review_result.display_to_ui(esc1_failure_listdict, "disp_esc1_failure", actuator_status_dict)
        actuator_status_dict = self.process_log_review_result.display_to_ui(esc2_failure_listdict, "disp_esc2_failure", actuator_status_dict)
        actuator_status_dict = self.process_log_review_result.display_to_ui(esc3_failure_listdict, "disp_esc3_failure", actuator_status_dict)


        # Only append if we actually have fault data
        if log_fault_data:
            self.log_output.append(log_fault_data)
        
        actuator_status_dict["status"] = len(esc0_failure_listdict)==0 and len(esc1_failure_listdict)==0 and len(esc2_failure_listdict)==0 and len(esc3_failure_listdict)==0
        
        if len(self.hover_ts) != 0:
            hover_ts_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.actuator_controls0_dict["timestamp"], self.hover_ts)
            
            actuator_thrust_hover_listdict = self._actuator_thrust_hover_check(hover_ts_indexes)
            actuator_yaw_outputs_mean_at_hover_listdict = self._actuator_yaw_outputs_mean_at_hover(hover_ts_indexes) 

            log_fault_data["log_actuator_thrust_hover"]= actuator_thrust_hover_listdict
            log_fault_data["log_actuator_yaw_outputs_mean_at_hover"]=actuator_yaw_outputs_mean_at_hover_listdict
            self.log_output.append(log_fault_data)

            actuator_status_dict = self.process_log_review_result.display_to_ui(actuator_thrust_hover_listdict, "disp_actuator_thrust_hover", actuator_status_dict)
            actuator_status_dict = self.process_log_review_result.display_to_ui(actuator_yaw_outputs_mean_at_hover_listdict, "disp_actuator_yaw_outputs_mean_at_hover", actuator_status_dict)
            
            prev_status = actuator_status_dict["status"] 
            actuator_status_dict["status"] = prev_status and len(actuator_thrust_hover_listdict) == 0 and len(actuator_yaw_outputs_mean_at_hover_listdict)==0
        return actuator_status_dict