class AltitudeTrackingStatus:
    def __init__(self, base_module_class): 
        self.ulog_config = base_module_class.ulog_config
        self.vehicle_motion_state_ts = base_module_class.vehicle_motion_state_ts
        self.process_log_review_result = base_module_class.process_log_review_result
        self.log_output=base_module_class.log_output
        self.vehicle_motion_ts = base_module_class.vehicle_motion_ts

        self.vehicle_local_position = base_module_class.ulog_dict["vehicle_local_position"]
        self.vehicle_gps_position = base_module_class.ulog_dict["vehicle_gps_position"]
        self.vehicle_air_data = base_module_class.ulog_dict["vehicle_air_data"]
