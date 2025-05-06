import logging
from typing import List, Tuple, Dict, Any, Type, Callable

from utils.module_config_factory import ModuleConfigFactory

logger = logging.getLogger(__name__)

class ModuleProcessor:
    """
    Handles processing of various health check modules
    """
    def __init__(self, result_updater: Callable):
        self.result_updater = result_updater
        self.module_factory = ModuleConfigFactory
    
    def process_health_check_modules(self, base_log_parser_module, processing_mode: str) -> Dict[str, Any]:
        """
        Process all health check modules
        
        Args:
            base_log_parser_module: The base module containing ULog data
            processing_mode: The processing mode (single/batch)
            
        Returns:
            Dictionary with results from all modules
        """
        modules = self.module_factory.get_health_check_modules(
            base_log_parser_module, processing_mode)
        critical_modules = self.module_factory.get_critical_modules()
        
        results = {}
        for module_name, module_class, module_args in modules:
            try:
                logger.debug(f"Processing health check module: {module_name}")
                module_instance = module_class(*module_args)
                ignore_modules = ["check_firmware_status_instance", "logged_messages_instance"]
                # Check if topic validation failed
                if module_name not in ignore_modules:
                    if module_instance.validation_result:
                        results[module_name] = module_instance.validation_result
                        continue
                    
                # Process data if validation passed
                module_result = module_instance.process_data()
                results[module_name] = module_result
                self.result_updater(module_name, module_instance)
            except Exception as e:
                logger.error(f"Error in {module_name} module: {str(e)}", exc_info=True)
                # If this is a critical module, re-raise the exception
                if module_name in critical_modules:
                    logger.error(f"Critical module {module_name} failed, stopping processing")
                    raise
                
        return results
    
    def process_analysis_modules(self, base_log_parser_module) -> Dict[str, Any]:
        """
        Process all analysis modules
        
        Args:
            base_log_parser_module: The base module containing ULog data
            
        Returns:
            Dictionary with results from all modules
        """
        modules = self.module_factory.get_analysis_modules(base_log_parser_module)
        
        results = {}
        for module_name, module_class, module_args in modules:
            try:
                logger.debug(f"Processing analysis module: {module_name}")
                module_instance = module_class(*module_args)
                module_result = module_instance.process_data()
                results[module_name] = module_result
                self.result_updater(module_name, module_instance)
            except Exception as e:
                logger.error(f"Error in analysis module {module_name}: {str(e)}", exc_info=True)
                # Analysis module failures are non-critical
                
        return results 