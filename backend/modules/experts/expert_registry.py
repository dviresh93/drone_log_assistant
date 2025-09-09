"""
Expert registry for automatic discovery and management of available experts.
Supports both confidence-based and legacy experts.
"""

import os
import importlib
import inspect
import json
import logging
from typing import Dict, List, Optional, Type, Union
from .base_expert import BaseExpert
from .confidence_expert import ConfidenceBasedExpert

# Import LLM client for intelligent expert selection
try:
    from modules.llm.ollama_client import OllamaClient
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False


class ExpertRegistry:
    """Registry that discovers and manages available experts"""
    
    def __init__(self, base_module=None, llm_client=None):
        """
        Initialize expert registry.
        
        Args:
            base_module: BaseLogParserModule instance for LogExpert initialization
            llm_client: LLM client for intelligent expert selection
        """
        self.experts: Dict[str, Union[BaseExpert, ConfidenceBasedExpert]] = {}
        self.base_module = base_module
        self.llm_client = llm_client
        self.logger = logging.getLogger(__name__)
        self._discover_experts()
    
    def _discover_experts(self):
        """Scan experts directory and load all expert classes"""
        experts_dir = os.path.dirname(__file__)
        
        # Get all Python files in the experts directory
        for file in os.listdir(experts_dir):
            if file.endswith('_expert.py') and file != 'base_expert.py' and not file.startswith('test_'):
                module_name = file[:-3]  # Remove .py extension
                
                try:
                    # Import the module
                    module = importlib.import_module(f'.{module_name}', package='modules.experts')
                    
                    # Find all classes in the module that inherit from BaseExpert or ConfidenceBasedExpert
                    for name, obj in inspect.getmembers(module):
                        if (inspect.isclass(obj) and 
                            (issubclass(obj, BaseExpert) or issubclass(obj, ConfidenceBasedExpert)) and 
                            obj != BaseExpert and obj != ConfidenceBasedExpert):
                            
                            # Create instance of the expert with appropriate parameters
                            try:
                                expert_instance = self._create_expert_instance(obj, name)
                                if expert_instance:
                                    expert_name = expert_instance.get_capabilities()["name"]
                                    self.experts[expert_name] = expert_instance
                                    print(f"✅ Discovered expert: {expert_name}")
                            except Exception as e:
                                print(f"⚠️ Failed to instantiate expert {name}: {e}")
                                
                except Exception as e:
                    print(f"⚠️ Failed to load expert module {module_name}: {e}")
    
    def _create_expert_instance(self, expert_class, class_name: str):
        """
        Create expert instance with appropriate parameters.
        
        Args:
            expert_class: The expert class to instantiate
            class_name: Name of the expert class
            
        Returns:
            Expert instance or None if creation fails
        """
        try:
            # Check if it's a confidence-based expert that needs base_module
            if issubclass(expert_class, ConfidenceBasedExpert):
                if class_name == "LogExpert" and self.base_module:
                    # LogExpert needs base_module
                    return expert_class(base_module=self.base_module)
                else:
                    # Other confidence-based experts
                    return expert_class()
            else:
                # Legacy experts
                return expert_class()
                
        except Exception as e:
            print(f"⚠️ Failed to create expert instance {class_name}: {e}")
            return None
    
    async def get_expert_by_query_llm(self, query: str) -> Optional[BaseExpert]:
        """
        Use LLM to intelligently select the best expert for a query.
        
        This replaces the naive keyword matching with semantic understanding.
        
        Args:
            query: User's query
            
        Returns:
            Best matching expert or None if no match
        """
        if not self.llm_client or not LLM_AVAILABLE:
            self.logger.warning("[EXPERT_REGISTRY] LLM not available, falling back to keyword matching")
            return self.get_expert_by_query_keywords(query)
        
        try:
            # Get available experts
            available_experts = self.get_available_experts()
            if not available_experts:
                return None
            
            # Build expert descriptions for LLM
            expert_descriptions = []
            for expert in available_experts:
                capabilities = expert.get_capabilities()
                description = f"{capabilities['name']}: {capabilities['description']}"
                expert_descriptions.append(description)
            
            # Create LLM prompt for expert selection
            prompt = self._build_expert_selection_prompt(query, expert_descriptions)
            
            # Get LLM response
            response = await self.llm_client.generate(prompt, max_tokens=100)
            
            # Parse LLM response to get selected expert
            selected_expert = self._parse_expert_selection_response(response, available_experts)
            
            if selected_expert:
                self.logger.info(f"[EXPERT_REGISTRY] LLM selected expert: {selected_expert.get_capabilities()['name']}")
            else:
                self.logger.warning("[EXPERT_REGISTRY] LLM could not determine expert, falling back to keyword matching")
                return self.get_expert_by_query_keywords(query)
            
            return selected_expert
            
        except Exception as e:
            self.logger.error(f"[EXPERT_REGISTRY] Error in LLM expert selection: {e}")
            return self.get_expert_by_query_keywords(query)
    
    def _build_expert_selection_prompt(self, query: str, expert_descriptions: List[str]) -> str:
        """Build prompt for LLM-based expert selection."""
        experts_text = "\n".join([f"{i+1}. {desc}" for i, desc in enumerate(expert_descriptions)])
        
        return f"""You are an expert routing system. Given a user query, determine which expert should handle it.

AVAILABLE EXPERTS:
{experts_text}

USER QUERY: {query}

INSTRUCTIONS:
1. Analyze the query to understand what type of question it is
2. Match the query to the most appropriate expert based on their descriptions
3. Respond with ONLY the expert number (1, 2, 3, etc.) or "none" if no expert matches

Consider:
- Technical questions about PX4 firmware, parameters, flight modes → PX4 Expert
- Questions about flight data, timeline, motion, health → Log Expert
- General questions that don't fit specific experts → none

RESPONSE (expert number only):"""
    
    def _parse_expert_selection_response(self, response: str, available_experts: List[BaseExpert]) -> Optional[BaseExpert]:
        """Parse LLM response to get selected expert."""
        try:
            # Clean response
            response = response.strip().lower()
            
            # Extract number
            if response.isdigit():
                expert_index = int(response) - 1
                if 0 <= expert_index < len(available_experts):
                    return available_experts[expert_index]
            
            # Check for "none" or similar
            if any(word in response for word in ["none", "no", "n/a", "0"]):
                return None
                
        except Exception as e:
            self.logger.error(f"[EXPERT_REGISTRY] Error parsing expert selection response: {e}")
        
        return None
    
    def get_expert_by_query_keywords(self, query: str) -> Optional[BaseExpert]:
        """
        Legacy keyword-based expert selection (fallback method).
        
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
    
    def get_expert(self, name: str) -> Optional[BaseExpert]:
        """
        Get specific expert by name.
        
        Args:
            name: Expert name to retrieve
            
        Returns:
            Expert instance or None if not found
        """
        return self.experts.get(name)
    
    def get_expert_by_query(self, query: str) -> Optional[BaseExpert]:
        """
        Find the best expert for a given query using LLM-based selection.
        
        Args:
            query: User's query
            
        Returns:
            Best matching expert or None if no match
        """
        # For now, use keyword matching as fallback since LLM selection is async
        # TODO: Make this method async and use LLM selection
        return self.get_expert_by_query_keywords(query)
    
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
            "capabilities": self.get_expert_capabilities(),
            "confidence_based_experts": self.get_confidence_based_experts(),
            "legacy_experts": self.get_legacy_experts()
        }
    
    def get_confidence_based_experts(self) -> List[str]:
        """
        Get names of confidence-based experts.
        
        Returns:
            List of confidence-based expert names
        """
        return [
            name for name, expert in self.experts.items()
            if isinstance(expert, ConfidenceBasedExpert)
        ]
    
    def get_legacy_experts(self) -> List[str]:
        """
        Get names of legacy experts.
        
        Returns:
            List of legacy expert names
        """
        return [
            name for name, expert in self.experts.items()
            if isinstance(expert, BaseExpert) and not isinstance(expert, ConfidenceBasedExpert)
        ]
    
    def route_to_experts(self, expert_names: List[str]) -> List[Union[BaseExpert, ConfidenceBasedExpert]]:
        """
        Get multiple experts by name for routing.
        
        Args:
            expert_names: List of expert names to retrieve
            
        Returns:
            List of expert instances
        """
        experts = []
        for name in expert_names:
            expert = self.get_expert(name)
            if expert and expert.is_available():
                experts.append(expert)
        return experts
    
    def get_expert_by_confidence_suggestion(self, suggested_expert: str) -> Optional[Union[BaseExpert, ConfidenceBasedExpert]]:
        """
        Get expert by confidence suggestion (handles name variations).
        
        Args:
            suggested_expert: Expert name from confidence assessment
            
        Returns:
            Expert instance or None if not found
        """
        # Normalize suggested expert name
        normalized_suggested = suggested_expert.lower().replace(" ", "_").replace("-", "_")
        
        # Try exact match first
        for name, expert in self.experts.items():
            normalized_name = name.lower().replace(" ", "_").replace("-", "_")
            if normalized_name == normalized_suggested:
                return expert
        
        # Try partial match
        for name, expert in self.experts.items():
            normalized_name = name.lower().replace(" ", "_").replace("-", "_")
            if normalized_suggested in normalized_name or normalized_name in normalized_suggested:
                return expert
        
        return None 