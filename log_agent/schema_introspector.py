"""
Schema Introspection Module for BaseLogParserModule

Dynamically discovers BaseLogParserModule structure and capabilities
without hardcoding attribute patterns.
"""

import inspect
from typing import Dict, Any, List, Optional
import logging

class BaseModuleSchemaIntrospector:
    """Dynamically discovers BaseLogParserModule structure and capabilities"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Description mappings for common attribute patterns
        self.description_map = {
            "hover_ts": "Timestamps when drone was hovering/stationary",
            "vehicle_motion_ts": "Vehicle motion and movement timestamps", 
            "fastforward_ts": "Fast forward movement periods",
            "hover_ts_window": "Time windows of hover periods with start/end",
            "movement_ts_window": "Time windows of movement periods",
            "fastforward_ts_window": "Time windows of fast forward periods",
            "vehicle_not_landed_indexes": "Indexes where vehicle was not landed",
            "ulog_filename": "Original ULog filename",
            "is_blue": "Whether this is a blue variant drone",
            "pos_data_available": "Whether position data is available",
            "processing_mode": "Processing mode (single or batch)",
            "ulog_dict": "Raw ULog data dictionary",
            "ulg_err": "ULog processing errors",
            "validation_results": "Health check and validation results",
            "log_output": "Log processing output",
            "log_files": "List of log files processed",
            "logging_data": "Raw logging data",
            "module_err": "Module processing errors",
            "process_log_review_result": "Process log review results",
            "vehicle_motion_state_instance": "Vehicle motion state analyzer instance"
        }
    
    def build_complete_schema(self, module_instance=None) -> Dict[str, Dict[str, Any]]:
        """
        Inspect BaseLogParserModule class and return comprehensive schema
        
        Args:
            module_instance: Optional instance to get actual data types
            
        Returns:
            {
                "hover_ts": {
                    "type": "List[float]",
                    "description": "Timestamps when drone was hovering/stationary",
                    "is_list": True,
                    "data_category": "timestamp",
                    "has_data": True
                },
                # ... all other attributes
            }
        """
        try:
            # Import BaseLogParserModule dynamically
            import sys
            import os
            sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))
            
            from modules.base_module_class import BaseLogParserModule
            
            schema = {}
            
            # Get all attributes from the class
            attributes = dir(BaseLogParserModule())
            
            for attr_name in attributes:
                # Skip private attributes and methods
                if attr_name.startswith('_'):
                    continue
                
                # Skip methods (callable attributes)
                if callable(getattr(BaseLogParserModule(), attr_name)):
                    continue
                
                # Get attribute info
                attr_info = self._analyze_attribute(attr_name, module_instance)
                if attr_info:
                    schema[attr_name] = attr_info
            
            self.logger.info(f"[SCHEMA_INTROSPECTOR] Discovered {len(schema)} attributes")
            return schema
            
        except Exception as e:
            self.logger.error(f"[SCHEMA_INTROSPECTOR] Error building schema: {e}")
            return {}
    
    def _analyze_attribute(self, attr_name: str, module_instance=None) -> Optional[Dict[str, Any]]:
        """
        Analyze a single attribute and return its metadata
        
        Args:
            attr_name: Name of the attribute
            module_instance: Optional instance to get actual data
            
        Returns:
            Attribute metadata dictionary or None if invalid
        """
        try:
            # Get description
            description = self.infer_attribute_purpose(attr_name)
            
            # Determine data type and category
            data_type, is_list, data_category = self._infer_data_type(attr_name)
            
            # Check if we have actual data
            has_data = False
            data_count = 0
            
            if module_instance and hasattr(module_instance, attr_name):
                attr_value = getattr(module_instance, attr_name)
                has_data = self._has_meaningful_data(attr_value)
                data_count = len(attr_value) if hasattr(attr_value, '__len__') else 1
            
            return {
                "type": data_type,
                "description": description,
                "is_list": is_list,
                "data_category": data_category,
                "has_data": has_data,
                "data_count": data_count
            }
            
        except Exception as e:
            self.logger.warning(f"[SCHEMA_INTROSPECTOR] Error analyzing attribute {attr_name}: {e}")
            return None
    
    def infer_attribute_purpose(self, attr_name: str) -> str:
        """Smart description inference from attribute names"""
        # Check exact matches first
        if attr_name in self.description_map:
            return self.description_map[attr_name]
        
        # Pattern matching for common suffixes
        if attr_name.endswith('_ts'):
            return f"Timestamps for {attr_name.replace('_ts', '').replace('_', ' ')}"
        
        if attr_name.endswith('_window'):
            return f"Time windows for {attr_name.replace('_window', '').replace('_', ' ')}"
        
        if attr_name.endswith('_indexes'):
            return f"Indexes for {attr_name.replace('_indexes', '').replace('_', ' ')}"
        
        if attr_name.endswith('_err'):
            return f"Error information for {attr_name.replace('_err', '').replace('_', ' ')}"
        
        if attr_name.endswith('_results'):
            return f"Results for {attr_name.replace('_results', '').replace('_', ' ')}"
        
        # Default description
        return f"Data attribute: {attr_name.replace('_', ' ')}"
    
    def _infer_data_type(self, attr_name: str) -> tuple[str, bool, str]:
        """
        Infer data type, list status, and category from attribute name
        
        Returns:
            (type_string, is_list, category)
        """
        # Timestamp attributes
        if attr_name.endswith('_ts'):
            return "List[float]", True, "timestamp"
        
        # Window attributes (tuples of start/end times)
        if attr_name.endswith('_window'):
            return "List[Tuple[float, float]]", True, "time_range"
        
        # Index attributes
        if attr_name.endswith('_indexes'):
            return "List[int]", True, "index"
        
        # Error attributes
        if attr_name.endswith('_err'):
            return "Dict[str, Any]", False, "error"
        
        # Results attributes
        if attr_name.endswith('_results'):
            return "Dict[str, Any]", False, "results"
        
        # List attributes
        if attr_name.endswith('_data') or attr_name.endswith('_files'):
            return "List[Any]", True, "data"
        
        # Boolean attributes
        if attr_name.startswith('is_') or attr_name.startswith('has_'):
            return "bool", False, "flag"
        
        # String attributes
        if attr_name.endswith('_filename') or attr_name.endswith('_name'):
            return "str", False, "filename"
        
        # Default to any type
        return "Any", False, "general"
    
    def _has_meaningful_data(self, value: Any) -> bool:
        """Check if attribute has meaningful data"""
        if value is None:
            return False
        
        if isinstance(value, (list, tuple)):
            return len(value) > 0
        
        if isinstance(value, dict):
            return len(value) > 0
        
        if isinstance(value, str):
            return len(value.strip()) > 0
        
        if isinstance(value, (int, float)):
            return True
        
        if isinstance(value, bool):
            return True
        
        return True
    
    def get_searchable_attributes(self, module_instance=None) -> List[str]:
        """
        Get list of attributes that are good for semantic search
        
        Args:
            module_instance: Optional instance to check for data availability
            
        Returns:
            List of attribute names that have meaningful data
        """
        schema = self.build_complete_schema(module_instance)
        
        searchable = []
        for attr_name, attr_info in schema.items():
            # Prefer attributes with actual data
            if attr_info.get('has_data', False):
                searchable.append(attr_name)
            # Also include timestamp and window attributes as they're commonly queried
            elif attr_info.get('data_category') in ['timestamp', 'time_range']:
                searchable.append(attr_name)
        
        return searchable
    
    def get_attribute_description(self, attr_name: str) -> str:
        """Get description for a specific attribute"""
        return self.infer_attribute_purpose(attr_name) 