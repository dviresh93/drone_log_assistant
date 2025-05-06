import logging
from pyulog import ULog

logger = logging.getLogger(__name__)

class LogValidator:
    """
    Handles all validation-related tasks for ULog files.
    """
    def __init__(self, config_loader):
        self.config_loader = config_loader
    
    def validate_ulog(self, base_log_parser_module):
        """Main validation entry point that runs all validation checks"""
        logger.debug(f"\n=== Starting ULog validation for file: {base_log_parser_module.customer_log_file.filename} ===")
        
        # Initialize error containers
        base_log_parser_module.ulg_err["Invalid FW"] = []
        base_log_parser_module.ulg_err["Req ulg topics not present"] = []
        
        # Step 1: Validate basic file structure
        if not self._validate_file_structure(base_log_parser_module):
            return base_log_parser_module
            
        # Step 2: Validate config
        if not self._validate_config(base_log_parser_module):
            return base_log_parser_module
        
        # Step 3: Validate firmware
        base_log_parser_module = self._validate_fw(base_log_parser_module)
        
        logger.debug(f"=== Validation complete. Final error state: {base_log_parser_module.ulg_err} ===\n")
        return base_log_parser_module
    
    def _validate_file_structure(self, base_log_parser_module):
        """Validates the ULog file structure"""
        try:
            logger.debug("Attempting to read ULog file...")
            base_log_parser_module.ulog_object = ULog(base_log_parser_module.customer_log_file.stream)
            logger.debug("Successfully created ULog object")
        except Exception as e:
            self._add_corruption_error(base_log_parser_module, 
                f"Corrupted File: The file {base_log_parser_module.customer_log_file.filename} corrupted. Unable to initialize ULog Object")
            return False

        # Check basic attributes
        if not hasattr(base_log_parser_module.ulog_object, 'data_list'):
            self._add_corruption_error(base_log_parser_module,
                f"The file {base_log_parser_module.customer_log_file.filename} appears to be corrupted (no data_list found)")
            return False

        if not base_log_parser_module.ulog_object.data_list:
            self._add_corruption_error(base_log_parser_module,
                f"The file {base_log_parser_module.customer_log_file.filename} appears to be corrupted (empty data_list)")
            return False

        if len(base_log_parser_module.ulog_object.data_list) < 1:
            self._add_corruption_error(base_log_parser_module,
                f"The file {base_log_parser_module.customer_log_file.filename} contains no valid data sections")
            return False
            
        return True
    
    def _validate_config(self, base_log_parser_module):
        """Validates the ULog configuration"""
        try:
            logger.debug("Attempting to load config...")
            base_log_parser_module.ulog_config = self.config_loader(
                ulog_file_object = base_log_parser_module.ulog_object,
                ulog_file_name = base_log_parser_module.ulog_filename
            )
            logger.debug("Successfully loaded config")
            return True
        except Exception as config_error:
            logger.debug(f"ERROR loading config: {str(config_error)}")
            self._add_corruption_error(base_log_parser_module,
                f"The file {base_log_parser_module.customer_log_file.filename} has invalid configuration data: {str(config_error)}")
            return False
    
    def _validate_fw(self, base_log_parser_module):
        """Validates the firmware version"""
        if not hasattr(base_log_parser_module.ulog_config, 'drone_type') or \
            base_log_parser_module.ulog_config.drone_type is None:
            err_details = {
                "status": False,
                "value_status": False,
                "value": {"Invalid FW": "No valid firmware version found"}
            }
            base_log_parser_module.ulg_err["Invalid FW"].append(err_details)
        return base_log_parser_module
    
    def validate_ulg_topics(self, base_log_parser_module):
        """Validates that required topics are present in the ULog file"""
        required_topics = ["vehicle_local_position", "vehicle_gps_position", 
                          "vehicle_global_position", "vehicle_local_position_setpoint"]
        
        if not base_log_parser_module.is_blue:
            current_topics = {d.name for d in base_log_parser_module.ulog_config.ulog_file_object.data_list}
            missing_topics = [topic for topic in required_topics if topic not in current_topics]
            
            if missing_topics:
                error_msg = f"Required topics not found: {', '.join(missing_topics)}"
                logger.warning(error_msg)
                validation_result = {
                    "status": True,  # True because no error, just missing data
                    "value_status": False,
                    "value": {"Missing Topics": error_msg}
                }
                base_log_parser_module.validation_results["base_topics"] = validation_result
                base_log_parser_module.ulg_err.setdefault("Req ulg topics not present", []).append(validation_result)
        
        return base_log_parser_module
    
    def validate_vehicle_motion_state(self, base_log_parser_module):
        """Validates vehicle motion state data"""
        error_details = {}
        base_log_parser_module.ulg_err["No Hover Flight"] = []
        base_log_parser_module.ulg_err["No Fast Forward Flight"] = []
        base_log_parser_module.ulg_err["No Drone Takeoff"] = []

        if len(base_log_parser_module.hover_ts) == 0:
            error_details["Hover Status"] = "No hover sections present in the log"
            base_log_parser_module.ulg_err["No Hover Flight"].append(error_details)

        if len(base_log_parser_module.fastforward_ts) == 0:
            error_details["Fast Forward Status"] = "No velocities > 10 m/sec present in log"
            base_log_parser_module.ulg_err["No Fast Forward Flight"].append(error_details)

        if base_log_parser_module.vehicle_motion_ts is None:
            if len(base_log_parser_module.vehicle_not_landed_indexes) < \
                base_log_parser_module.ulog_config.get_threshold("vehicle_not_landed_count_min"):
                error_details["Drone never tookoff"] = "Please re-upload an actual flight log"
            else: 
                error_details["No motion ts"] = "No motion timestamps detected"
            base_log_parser_module.ulg_err["No Drone Takeoff"].append(error_details)
        
        return base_log_parser_module
    
    def _add_corruption_error(self, base_log_parser_module, message):
        """Helper to add a corruption error message"""
        error_obj = {
            "status": False,
            "value_status": False,
            "value": {
                "Corrupted File": message
            }
        }
        logger.debug(f"Adding corruption error: {error_obj}")
        base_log_parser_module.ulg_err["Invalid FW"].append(error_obj) 