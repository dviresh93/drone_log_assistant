"""
PX4 Expert implementation using MCP server.

This expert wraps the existing MCP client logic to provide PX4 firmware,
parameters, and flight controller expertise.
"""

import asyncio
import aiohttp
import time
import logging
from typing import Dict, Any, Optional
from datetime import datetime
import json

from .base_expert import BaseExpert
from .response_validator import ResponseValidator
from .consultation_manager import ConsultationManager


class PX4Expert(BaseExpert):
    """PX4 firmware expert using MCP server - wraps existing send_to_mcp logic"""
    
    def __init__(self, mcp_client=None, tool_registry=None):
        """
        Initialize PX4 expert with MCP components.
        
        Args:
            mcp_client: MCP client instance for communication
            tool_registry: Tool registry for available tools
        """
        self.mcp_client = mcp_client
        self.tool_registry = tool_registry
        self.logger = logging.getLogger(__name__)
        
        # Initialize response validation and consultation management
        self.response_validator = ResponseValidator()
        self.consultation_manager = ConsultationManager(max_attempts=3, min_quality_threshold=60.0)
    
    def get_capabilities(self) -> Dict[str, Any]:
        """Return PX4 expert capabilities"""
        return {
            "name": "PX4 Expert",
            "description": "PX4 firmware, parameters, and flight controller expertise via MCP server",
            "query_types": ["firmware", "parameters", "px4", "flight_controller", "mavlink", "failsafe", "flight_modes"],
            "keywords": [
                "px4", "firmware", "parameters", "flight controller", "mavlink",
                "failsafe", "flight modes", "autopilot", "pixhawk", "ardupilot",
                "parameter", "setting", "configuration", "code", "implementation",
                "algorithm", "system", "architecture", "technical", "how does",
                "what is", "explain", "describe", "define"
            ]
        }
    
    def is_available(self) -> bool:
        """Check if MCP server is responsive"""
        return self.mcp_client is not None and self.tool_registry is not None
    
    async def consult(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enhanced consultation with response validation and iterative retry logic.
        
        Args:
            query: The user's question
            context: Additional context (flight data, parameters, etc.)
            
        Returns:
            Standardized response format with validation results
        """
        if not self.mcp_client:
            return {
                "success": False, 
                "data": None, 
                "error": "MCP client not available",
                "user_message": "The PX4 expert system is not available. Error: MCP client not initialized.",
                "debug_info": "Check MCP server configuration and ensure px4_agent is running",
                "error_type": "mcp_client_unavailable"
            }
        
        # Use consultation manager for iterative consultation with validation
        consultation_result = await self.consultation_manager.consult_with_retries(
            self._single_consultation,
            query,
            context
        )
        
        # Return standardized response format
        if consultation_result.consultation_successful:
            return {
                "success": True,
                "data": {
                    "response": consultation_result.final_response,
                    "validation": consultation_result.final_validation,
                    "consultation_summary": self.consultation_manager.get_consultation_summary(consultation_result)
                },
                "response": consultation_result.final_response,
                "error": None,
                "user_message": None,
                "error_type": None,
                "debug_info": f"PX4 expert consultation successful after {consultation_result.total_attempts} attempts"
            }
        else:
            return {
                "success": False,
                "data": {
                    "response": consultation_result.final_response,
                    "validation": consultation_result.final_validation,
                    "consultation_summary": self.consultation_manager.get_consultation_summary(consultation_result)
                },
                "response": consultation_result.final_response,
                "error": "All consultation attempts failed",
                "user_message": "The PX4 expert consultation failed after multiple attempts. Please contact support if this issue persists.",
                "error_type": "consultation_failed",
                "debug_info": f"Consultation failed after {consultation_result.total_attempts} attempts"
            }
    
    async def _single_consultation(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Perform a single consultation attempt (used by consultation manager).
        
        Args:
            query: The query to send to px4_agent
            context: Additional context
            
        Returns:
            Standardized response format
        """
        try:
            # Prepare context for px4_agent
            px4_context = {
                "query": query,
                "timestamp": datetime.now().isoformat()
            }
            
            if context:
                px4_context["flight_data"] = context
                if self.logger:
                    self.logger.info(f"[PX4_EXPERT] Flight context provided with {len(str(context))} chars")
            else:
                px4_context["flight_data"] = {}
                if self.logger:
                    self.logger.info(f"[PX4_EXPERT] No flight context provided")
            
            if self.logger:
                self.logger.info(f"[PX4_EXPERT] Calling px4_agent with query: '{query}'")
                self.logger.debug(f"[PX4_EXPERT] PX4 context: {px4_context}")
            
            # Call px4_agent using MCP client
            call_start = time.time()
            result = await self.mcp_client.call_tool("px4_agent", query, px4_context)
            call_duration = time.time() - call_start
            
            if self.logger:
                self.logger.info(f"[PX4_EXPERT] MCP call completed in {call_duration:.2f}s")
            
            success = result.get('success', False)
            
            if success:
                data = result.get('data', {})
                if self.logger:
                    self.logger.debug(f"[PX4_EXPERT] Raw MCP response data: {data}")
                
                # Handle different response structures from px4-agent
                response_text = ""
                if self.logger:
                    self.logger.info(f"[PX4_EXPERT] Raw MCP response data type: {type(data)}")
                if isinstance(data, dict):
                    if self.logger:
                        self.logger.info(f"[PX4_EXPERT] Raw MCP response data keys: {list(data.keys())}")
                    # The MCP server returns: {"success": true, "data": {"response": "...", "tool": "...", "metadata": {...}}}
                    if 'response' in data:
                        response_text = data['response']
                        if self.logger:
                            self.logger.info(f"[PX4_EXPERT] Found response in data.response: {len(response_text)} chars")
                            self.logger.debug(f"[PX4_EXPERT] Data.response preview: {response_text[:100]}...")
                    elif 'data' in data and isinstance(data['data'], dict):
                        if self.logger:
                            self.logger.info(f"[PX4_EXPERT] Data field keys: {list(data['data'].keys())}")
                        if 'response' in data['data']:
                            response_text = data['data']['response']
                            if self.logger:
                                self.logger.info(f"[PX4_EXPERT] Found response in data.data.response: {len(response_text)} chars")
                                self.logger.debug(f"[PX4_EXPERT] Data.data.response preview: {response_text[:100]}...")
                        else:
                            response_text = str(data['data'])
                            if self.logger:
                                self.logger.info(f"[PX4_EXPERT] Converting data.data to string: {len(response_text)} chars")
                                self.logger.debug(f"[PX4_EXPERT] Converted data.data preview: {response_text[:100]}...")
                    else:
                        response_text = str(data)
                        if self.logger:
                            self.logger.info(f"[PX4_EXPERT] Converting entire data to string: {len(response_text)} chars")
                            self.logger.debug(f"[PX4_EXPERT] Converted data preview: {response_text[:100]}...")
                else:
                    response_text = str(data)
                    if self.logger:
                        self.logger.info(f"[PX4_EXPERT] Converting non-dict data to string: {len(response_text)} chars")
                        self.logger.debug(f"[PX4_EXPERT] Non-dict data preview: {response_text[:100]}...")
                
                if self.logger:
                    self.logger.info(f"[PX4_EXPERT] Final response length: {len(response_text)} chars")
                
                return {
                    "success": True,
                    "data": data,
                    "response": response_text,
                    "error": None,
                    "user_message": None,
                    "error_type": None,
                    "debug_info": "PX4 expert consultation successful"
                }
            else:
                error = result.get('error', 'Unknown error')
                if self.logger:
                    self.logger.warning(f"[PX4_EXPERT] Consultation failed: {error}")
                
                # Provide specific user feedback based on error type
                if "timeout" in error.lower():
                    user_message = "The PX4 expert consultation timed out. I'll provide an answer based on the flight data available."
                    error_type = "timeout"
                elif "connection" in error.lower():
                    user_message = "I couldn't connect to the PX4 expert system. I'll help you with the flight data I have access to."
                    error_type = "connection_error"
                elif "not found" in error.lower() or "404" in error:
                    user_message = "The PX4 expert service is not available. I'll answer using the flight data."
                    error_type = "service_unavailable"
                else:
                    user_message = "I encountered an issue consulting the PX4 expert. I'll try to help with the flight data available."
                    error_type = "unknown_error"
                
                return {
                    "success": False,
                    "data": None,
                    "response": "",
                    "error": error,
                    "user_message": user_message,
                    "error_type": error_type,
                    "debug_info": f"Error details: {error}"
                }
                
        except asyncio.TimeoutError:
            if self.logger:
                self.logger.warning(f"[PX4_EXPERT] Timeout error during consultation")
            return {
                "success": False, 
                "data": None, 
                "response": "",
                "error": "Request timeout",
                "user_message": "The PX4 expert consultation timed out. I'll provide an answer based on the flight data available.",
                "error_type": "timeout",
                "debug_info": "MCP server took too long to respond"
            }
        except (aiohttp.ClientError, ConnectionError) as e:
            if self.logger:
                self.logger.warning(f"[PX4_EXPERT] Connection error during consultation: {e}")
            return {
                "success": False, 
                "data": None, 
                "response": "",
                "error": f"Connection error: {str(e)}",
                "user_message": "I couldn't connect to the PX4 expert system. I'll help you with the flight data I have access to.",
                "error_type": "connection_error",
                "debug_info": f"Network error: {str(e)}"
            }
        except Exception as e:
            if self.logger:
                self.logger.error(f"[PX4_EXPERT] Unexpected error during consultation: {e}")
            return {
                "success": False, 
                "data": None, 
                "response": "",
                "error": str(e),
                "user_message": "I encountered an unexpected issue while consulting the PX4 expert. I'll try to help with the flight data available.",
                "error_type": "unexpected_error",
                "debug_info": f"Unexpected error: {str(e)}"
            }
    
    def get_timeout(self) -> int:
        """PX4 expert timeout (30 seconds)"""
        return 30
    
    def get_priority(self) -> int:
        """PX4 expert priority (high priority for PX4 queries)"""
        return 1
    
    def can_handle_query(self, query: str) -> bool:
        """
        Enhanced query matching for PX4-specific queries.
        
        Args:
            query: The user's query
            
        Returns:
            True if this expert should handle this query
        """
        query_lower = query.lower()
        
        # PX4-specific keywords that indicate this expert should be used
        px4_keywords = [
            "px4", "firmware", "parameter", "failsafe", "flight mode", "autopilot",
            "pixhawk", "mavlink", "flight controller", "ardupilot", "setting",
            "configuration", "code", "implementation", "algorithm", "system",
            "architecture", "technical", "how does", "what is", "explain",
            "describe", "define", "why", "when", "where"
        ]
        
        # Check for PX4-specific keywords
        if any(keyword in query_lower for keyword in px4_keywords):
            return True
        
        # Check for technical questions that might need PX4 expertise
        technical_indicators = [
            "how does", "what is", "explain", "describe", "define", "why",
            "when", "where", "algorithm", "implementation", "code", "system"
        ]
        
        if any(indicator in query_lower for indicator in technical_indicators):
            # Additional check for context that suggests PX4 knowledge needed
            px4_context_keywords = [
                "firmware", "parameter", "failsafe", "flight", "controller",
                "autopilot", "pixhawk", "mavlink", "ardupilot"
            ]
            
            if any(context_keyword in query_lower for context_keyword in px4_context_keywords):
                return True
        
        return False 