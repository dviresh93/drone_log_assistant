import logging
from typing import List, Tuple, Dict, Any, Type, Callable

from modules.health_check.sensor_status import SensorStatus
from modules.health_check.battery_status import BatteryStatus
from modules.health_check.manual_control_setpoints import ManualControlSetpoint
from modules.health_check.check_firmware_status import FirmwareInfo
from modules.health_check.actuator_status import ActuatorStatus
from modules.health_check.parse_logged_messages import LoggedMessages
from modules.health_check.gps_status import GpsStatus
from modules.health_check.cpuload_status import CpuLoadStatus
from modules.health_check.param_diff import ParamDiff
from modules.health_check.pos_vel_alt_estimate_status import PosVelAltEstimateStatus
from modules.health_check.ekf_innovations_status import EKFInnovationsStatus
from modules.flight_analysis.vehicle_motion_analysis import VehicleMotionAnalysis
from modules.flight_analysis.vehicle_mag_analysis import VehicleMagAnalysis

logger = logging.getLogger(__name__)

class ModuleConfigFactory:
    """
    Factory for creating module configurations based on processing mode,
    file type, and other parameters.
    """
    
    @staticmethod
    def get_health_check_modules(base_log_parser_module, processing_mode: str) -> List[Tuple[str, Type, List]]:
        """
        Get the list of health check modules to run.
        
        Args:
            base_log_parser_module: The base log parser module instance
            processing_mode: The processing mode ('single' or 'batch')
            
        Returns:
            List of tuples containing (module_name, module_class, module_args)
        """
        modules = [
            ("check_firmware_status_instance", FirmwareInfo, [base_log_parser_module]),
            ("battery_status_instance", BatteryStatus, [base_log_parser_module]),
            ("manual_control_setpoints_instance", ManualControlSetpoint, [base_log_parser_module]),
            ("gps_status_instance", GpsStatus, [base_log_parser_module]),
            ("actuator_status_instance", ActuatorStatus, [base_log_parser_module]),
            ("sensor_status_instance", SensorStatus, [base_log_parser_module]),
            ("cpu_load_instance", CpuLoadStatus, [base_log_parser_module]),
            ("logged_messages_instance", LoggedMessages, [base_log_parser_module]),
            ("posvelalt_estimate_instance", PosVelAltEstimateStatus, [base_log_parser_module]),
            ("ekf_innovations_instance", EKFInnovationsStatus, [base_log_parser_module]),
        ]
        
        # Only run param diff in single file mode
        if processing_mode == "single":
            modules.append(("param_diff_instance", ParamDiff, [base_log_parser_module]))
            
        return modules
    
    @staticmethod
    def get_analysis_modules(base_log_parser_module) -> List[Tuple[str, Type, List]]:
        """
        Get the list of analysis modules to run.
        
        Args:
            base_log_parser_module: The base log parser module instance
            
        Returns:
            List of tuples containing (module_name, module_class, module_args)
        """
        return [
            ("vehicle_motion_analysis_instance", VehicleMotionAnalysis, [base_log_parser_module]),
            ("vehicle_mag_analysis_instance", VehicleMagAnalysis, [base_log_parser_module])
        ]
        
    @staticmethod
    def get_critical_modules() -> List[str]:
        """
        Get the list of module names that are critical - their failure should stop processing.
        
        Returns:
            List of critical module names
        """
        return [
            "check_firmware_status_instance",
            "battery_status_instance",
            "gps_status_instance"
        ] 