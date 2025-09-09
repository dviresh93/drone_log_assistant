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
    
    def get_processed_results(self) -> dict:
        """
        Return structured processed results containing summary, health check results, and parameters.
        
        Returns:
            Dict containing:
                - summary: Flight summary text
                - health_check_results: Dictionary of health check results
                - parameters: Dictionary of relevant parameters
        """
        try:
            # Initialize default structure
            results = {
                'summary': '',
                'health_check_results': {},
                'parameters': {}
            }
            
            # Extract summary from process_log_review_result if available
            if self.process_log_review_result:
                if hasattr(self.process_log_review_result, 'summary'):
                    results['summary'] = self.process_log_review_result.summary
                elif hasattr(self.process_log_review_result, 'get_summary'):
                    results['summary'] = self.process_log_review_result.get_summary()
            
            # Extract health check results from validation_results
            if self.validation_results:
                results['health_check_results'] = self.validation_results
            
            # Extract parameters from ulog_dict if available
            if self.ulog_dict:
                # Look for parameter data in the ulog dictionary
                if 'param' in self.ulog_dict:
                    results['parameters'] = self.ulog_dict['param']
                elif 'parameters' in self.ulog_dict:
                    results['parameters'] = self.ulog_dict['parameters']
            
            return results
            
        except Exception as e:
            # Return empty structure if there's an error
            return {
                'summary': f'Error extracting results: {str(e)}',
                'health_check_results': {},
                'parameters': {}
            }
    
    # def process_data(): 
    #     pass

