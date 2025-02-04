import numpy as np
import bisect

class ActuatorStatus: 
    def __init__(self, base_module_class):
        self.ulog_config = base_module_class.ulog_config
        self.vehicle_motion_state_instance = base_module_class.vehicle_motion_state_instance
        self.process_log_review_result = base_module_class.process_log_review_result
        
        self.hover_ts = base_module_class.hover_ts
        self.vehicle_motion_ts = base_module_class.vehicle_motion_ts

        self.actuator_output_main_dict = base_module_class.ulog_dict['actuator_outputs_0']
        self.actuator_controls0_dict = base_module_class.ulog_dict['actuator_controls_0']
        self.vehicle_status_dict=base_module_class.ulog_dict["vehicle_status"]
        self.log_output = base_module_class.log_output
    
    def _actuator_thrust_hover_check(self, timestamp_indexes): 
        hover_check_listdict=[]
        actuator_hvr_status_dict = {}
        actuator_hvr_status = None
        mean_sum=0
        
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
        #TODO improve the handling of this 
        aux_main_start_value_listdict=[]
        
        armed_ts = []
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

    def _process_data_with_no_hover_ts(self, timestamp_indexes): 
        actuator_status_dict={}
        log_fault_data={}
        actuator_aux_main_start_value_listdict = self._check_aux_main_start_value()

        log_fault_data["log_actuator_aux_main_start_value"]=actuator_aux_main_start_value_listdict
        
        self.log_output.append(log_fault_data)
        
        actuator_status_dict = self.process_log_review_result.display_to_ui(actuator_aux_main_start_value_listdict, "disp_actuator_aux_main_start_value", actuator_status_dict)
        actuator_status_dict["status"] = len(actuator_aux_main_start_value_listdict)==0

        return actuator_status_dict 

    def _process_data_with_hover_ts(self, timestamp_indexes): 
        actuator_status_dict={}
        log_fault_data={}

        actuator_thrust_hover_listdict = self._actuator_thrust_hover_check(timestamp_indexes)
        actuator_yaw_outputs_mean_at_hover_listdict = self._actuator_yaw_outputs_mean_at_hover(timestamp_indexes) 
        actuator_aux_main_start_value_listdict = self._check_aux_main_start_value()

        log_fault_data["log_actuator_thrust_hover"]= actuator_thrust_hover_listdict
        log_fault_data["log_actuator_yaw_outputs_mean_at_hover"]=actuator_yaw_outputs_mean_at_hover_listdict
        log_fault_data["log_actuator_aux_main_start_value"]=actuator_aux_main_start_value_listdict
        
        self.log_output.append(log_fault_data)
        
        actuator_status_dict = self.process_log_review_result.display_to_ui(actuator_thrust_hover_listdict, "disp_actuator_thrust_hover", actuator_status_dict)
        actuator_status_dict = self.process_log_review_result.display_to_ui(actuator_yaw_outputs_mean_at_hover_listdict, "disp_actuator_yaw_outputs_mean_at_hover", actuator_status_dict)
        actuator_status_dict = self.process_log_review_result.display_to_ui(actuator_aux_main_start_value_listdict, "disp_actuator_aux_main_start_value", actuator_status_dict)
        actuator_status_dict["status"] = len(actuator_thrust_hover_listdict) == 0 and len(actuator_yaw_outputs_mean_at_hover_listdict)==0 and len(actuator_aux_main_start_value_listdict)==0

        return actuator_status_dict
            
    def process_data(self):        
        actuator_status_dict={}
        log_fault_data={}
            
        actuator_aux_main_start_value_listdict = self._check_aux_main_start_value()
        log_fault_data["log_actuator_aux_main_start_value"]=actuator_aux_main_start_value_listdict
        self.log_output.append(log_fault_data)
            
        actuator_status_dict = self.process_log_review_result.display_to_ui(actuator_aux_main_start_value_listdict, "disp_actuator_aux_main_start_value", actuator_status_dict)
        actuator_status_dict["status"] = len(actuator_aux_main_start_value_listdict)==0

        if len(self.hover_ts) != 0:
            hover_ts_indexes = self.vehicle_motion_state_instance.find_closest_timestamps_indexes(self.actuator_controls0_dict["timestamp"], self.hover_ts)
            
            actuator_thrust_hover_listdict = self._actuator_thrust_hover_check(hover_ts_indexes)
            actuator_yaw_outputs_mean_at_hover_listdict = self._actuator_yaw_outputs_mean_at_hover(hover_ts_indexes) 

            log_fault_data["log_actuator_thrust_hover"]= actuator_thrust_hover_listdict
            log_fault_data["log_actuator_yaw_outputs_mean_at_hover"]=actuator_yaw_outputs_mean_at_hover_listdict
            self.log_output.append(log_fault_data)

            actuator_status_dict = self.process_log_review_result.display_to_ui(actuator_thrust_hover_listdict, "disp_actuator_thrust_hover", actuator_status_dict)
            actuator_status_dict = self.process_log_review_result.display_to_ui(actuator_yaw_outputs_mean_at_hover_listdict, "disp_actuator_yaw_outputs_mean_at_hover", actuator_status_dict)
            actuator_status_dict["status"] = len(actuator_thrust_hover_listdict) == 0 and len(actuator_yaw_outputs_mean_at_hover_listdict)==0 and len(actuator_aux_main_start_value_listdict)==0
        return actuator_status_dict