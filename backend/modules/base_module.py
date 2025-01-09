from utils.process_log_review_results import ProcessLogReviewResult
from utils.get_vehicle_motion_state_ts import GetVehicleMotionStateTS

class BaseLogParserModule: 
    def __init__(self,*args, **kwargs):
        self.ulog_config = kwargs.get("ulog_config")
        self.ulog_object = kwargs.get("ulog_object")
        self.is_blue = kwargs.get("is_blue")
        self.processing_mode = kwargs.get("processing_mode")
        self.ulog_dict = kwargs.get("ulog_dict")
        self.hover_ts = kwargs.get("hover_ts")
        self.fastforward_ts = kwargs.get("fastforward_ts")
        self.vehicle_motion_ts = kwargs.get("vehicle_motion_ts")
        self.vehicle_not_landed_indexes = kwargs.get("vehicle_not_landed_indexes")
        self.process_log_review_result = ProcessLogReviewResult(ulog_config=self.ulog_config)
        self.vehicle_motion_state_instance = GetVehicleMotionStateTS()  # Make it an attribute
        self.log_output=[]
    
    # def process_data(): 
    #     pass 

