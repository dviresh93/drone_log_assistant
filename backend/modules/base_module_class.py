from utils.process_log_review_results import ProcessLogReviewResult
from utils.get_vehicle_motion_state_ts import GetVehicleMotionStateTS

class BaseLogParserModule: 
    def __init__(self,*args, **kwargs):
        self.ulog_config = None
        self.ulog_object = None
        self.ulog_filename = None
        self.is_blue = None
        self.pos_data_available = None
        self.processing_mode = None # single or batch 
        self.ulog_dict = None
        self.hover_ts = []
        self.fastforward_ts = []
        self.vehicle_motion_ts = []
        self.hover_ts_window = []
        self.movement_ts_window = []
        self.fastforward_ts_window = []
        self.vehicle_not_landed_indexes = []
        self.process_log_review_result = None 
        self.vehicle_motion_state_instance = GetVehicleMotionStateTS()
        self.log_output=[]
        self.log_files=[]
        self.ulg_err = {}
        self.logging_data = []
        self.module_err = None # just a place holder for now
        self.validation_results = {}  # Add this to store validation results
    
    # def process_data(): 
    #     pass 

