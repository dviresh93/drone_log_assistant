from utils.process_log_review_results import ProcessLogReviewResult
from utils.get_vehicle_motion_state_ts import GetVehicleMotionStateTS

class BaseLogParserModule: 
    def __init__(self,*args, **kwargs):
        self.ulog_config = None
        self.ulog_object = None
        self.ulog_filename = None
        self.is_blue = None
        self.is_pos_data_available = None
        self.processing_mode = None
        self.ulog_dict = None
        self.hover_ts = []
        self.fastforward_ts = []
        self.vehicle_motion_ts = []
        self.hover_ts_window = []
        self.movement_ts_window = []
        self.fastforward_ts_window = []
        self.vehicle_not_landed_indexes = []
        self.process_log_review_result = None 
        self.vehicle_motion_state_instance = None
        self.log_output=[]
    
    # def process_data(): 
    #     pass 

