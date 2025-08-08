"""
Expert registry for automatic discovery and management of available experts.
"""

import os
import importlib
import inspect
from typing import Dict, List, Optional, Type
from .base_expert import BaseExpert


class ExpertRegistry:
    """Registry that discovers and manages available experts"""
    
    def __init__(self):
        self.experts: Dict[str, BaseExpert] = {}
        self._discover_experts()
    
    def _discover_experts(self):
        """Scan experts directory and load all expert classes"""
        experts_dir = os.path.dirname(__file__)
        
        # Get all Python files in the experts directory
        for file in os.listdir(experts_dir):
            if file.endswith('_expert.py') and file != 'base_expert.py':
                module_name = file[:-3]  # Remove .py extension
                
                try:
                    # Import the module
                    module = importlib.import_module(f'.{module_name}', package='modules.experts')
                    
                    # Find all classes in the module that inherit from BaseExpert
                    for name, obj in inspect.getmembers(module):
                        if (inspect.isclass(obj) and 
                            issubclass(obj, BaseExpert) and 
                            obj != BaseExpert):
                            
                            # Create instance of the expert
                            try:
                                expert_instance = obj()
                                expert_name = expert_instance.get_capabilities()["name"]
                                self.experts[expert_name] = expert_instance
                                print(f"✅ Discovered expert: {expert_name}")
                            except Exception as e:
                                print(f"⚠️ Failed to instantiate expert {name}: {e}")
                                
                except Exception as e:
                    print(f"⚠️ Failed to load expert module {module_name}: {e}")
    
    def get_expert(self, name: str) -> Optional[BaseExpert]:
        """
        Get specific expert by name.
        
        Args:
            name: Expert name to retrieve
            
        Returns:
            Expert instance or None if not found
        """
        return self.experts.get(name)
    
    def get_available_experts(self) -> List[BaseExpert]:
        """
        Return only experts that are currently available.
        
        Returns:
            List of available expert instances
        """
        return [expert for expert in self.experts.values() if expert.is_available()]
    
    def has_expert(self, name: str) -> bool:
        """
        Check if expert exists.
        
        Args:
            name: Expert name to check
            
        Returns:
            True if expert exists
        """
        return name in self.experts
    
    def get_expert_by_query(self, query: str) -> Optional[BaseExpert]:
        """
        Find the best expert for a given query.
        
        Args:
            query: User's query
            
        Returns:
            Best matching expert or None if no match
        """
        available_experts = self.get_available_experts()
        
        # First, try to find experts that can handle this query
        matching_experts = [expert for expert in available_experts if expert.can_handle_query(query)]
        
        if matching_experts:
            # Return the highest priority expert (lowest priority number)
            return min(matching_experts, key=lambda e: e.get_priority())
        
        return None
    
    def get_all_experts(self) -> List[BaseExpert]:
        """
        Get all registered experts (available and unavailable).
        
        Returns:
            List of all expert instances
        """
        return list(self.experts.values())
    
    def get_expert_names(self) -> List[str]:
        """
        Get names of all registered experts.
        
        Returns:
            List of expert names
        """
        return list(self.experts.keys())
    
    def get_expert_capabilities(self) -> Dict[str, Dict]:
        """
        Get capabilities of all experts.
        
        Returns:
            Dict mapping expert names to their capabilities
        """
        return {name: expert.get_capabilities() for name, expert in self.experts.items()}
    
    def register_expert(self, name: str, expert: BaseExpert):
        """
        Manually register an expert.
        
        Args:
            name: Expert name
            expert: Expert instance
        """
        self.experts[name] = expert
    
    def unregister_expert(self, name: str):
        """
        Remove an expert from the registry.
        
        Args:
            name: Expert name to remove
        """
        if name in self.experts:
            del self.experts[name]
    
    def get_registry_status(self) -> Dict[str, any]:
        """
        Get status information about the registry.
        
        Returns:
            Dict with registry statistics
        """
        total_experts = len(self.experts)
        available_experts = len(self.get_available_experts())
        
        return {
            "total_experts": total_experts,
            "available_experts": available_experts,
            "unavailable_experts": total_experts - available_experts,
            "expert_names": self.get_expert_names(),
            "capabilities": self.get_expert_capabilities()
        } 