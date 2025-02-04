from utils.process_log_review_results import ProcessLogReviewResult
from utils.get_vehicle_motion_state_ts import GetVehicleMotionStateTS

class BaseLogParserModule: 
    def __init__(self,*args, **kwargs):
        self.ulog_config = None
        self.ulog_object = None
        self.is_blue = None
        self.processing_mode = None
        self.ulog_dict = None
        self.hover_ts = []
        self.fastforward_ts = []
        self.vehicle_motion_ts = []
        self.vehicle_not_landed_indexes = []
        self.process_log_review_result = ProcessLogReviewResult(ulog_config=self.ulog_config)
        self.vehicle_motion_state_instance = GetVehicleMotionStateTS()  # Make it an attribute
        self.log_output=[]
    
    # def process_data(): 
    #     pass 

