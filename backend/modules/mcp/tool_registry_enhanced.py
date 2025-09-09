"""
Enhanced Tool Registry for proper MCP protocol.

This module provides dynamic tool discovery and management for the proper MCP protocol,
including tool registration, schema validation, and LLM integration for tool selection.
"""

import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

from .mcp_client_proper import ProperMCPClient, MCPTool


@dataclass
class ToolDescription:
    """Enhanced tool description for LLM integration."""
    name: str
    description: str
    capabilities: List[str]
    input_schema: Dict[str, Any]
    output_schema: Optional[Dict[str, Any]] = None


class EnhancedToolRegistry:
    """
    Enhanced tool registry for proper MCP protocol.
    
    This provides dynamic tool discovery, schema validation, and LLM integration
    for intelligent tool selection based on user queries.
    """
    
    def __init__(self, mcp_client: Optional[ProperMCPClient] = None):
        """
        Initialize enhanced tool registry.
        
        Args:
            mcp_client: MCP client for tool discovery
        """
        self.mcp_client = mcp_client
        self.logger = logging.getLogger(__name__)
        
        # Registered tools with enhanced descriptions
        self.tools: Dict[str, ToolDescription] = {}
        
        # Tool capabilities mapping
        self.capability_mapping = {
            "px4_query": ["px4", "firmware", "parameters", "failsafes", "flight_modes"],
            "ardupilot_query": ["ardupilot", "firmware", "parameters", "failsafes"],
            "dronecan_query": ["dronecan", "protocol", "communication", "can_bus"],
            "mavlink_query": ["mavlink", "protocol", "communication", "messages"]
        }
    
    async def discover_and_register_tools(self, mcp_client: ProperMCPClient):
        """
        Discover tools from MCP server and register them.
        
        Args:
            mcp_client: MCP client for discovery
        """
        try:
            self.logger.info("[TOOL_REGISTRY] Discovering tools from MCP server")
            
            discovered_tools = await mcp_client.discover_tools()
            
            for tool in discovered_tools:
                # Create enhanced tool description
                capabilities = self.capability_mapping.get(tool.name, [])
                
                tool_desc = ToolDescription(
                    name=tool.name,
                    description=tool.description,
                    capabilities=capabilities,
                    input_schema=tool.input_schema,
                    output_schema=tool.output_schema
                )
                
                self.tools[tool.name] = tool_desc
                self.logger.info(f"[TOOL_REGISTRY] Registered tool: {tool.name} with capabilities: {capabilities}")
            
            self.logger.info(f"[TOOL_REGISTRY] Total tools registered: {len(self.tools)}")
            
        except Exception as e:
            self.logger.error(f"[TOOL_REGISTRY] Error discovering tools: {str(e)}")
    
    def get_tools_for_llm(self) -> str:
        """
        Format tools for LLM prompt.
        
        Returns:
            Formatted string of available tools for LLM
        """
        if not self.tools:
            return "No tools available"
        
        tool_descriptions = []
        for tool in self.tools.values():
            capabilities_str = ", ".join(tool.capabilities)
            tool_descriptions.append(
                f"- {tool.name}: {tool.description} (Capabilities: {capabilities_str})"
            )
        
        return "\n".join(tool_descriptions)
    
    def get_tool_by_name(self, name: str) -> Optional[ToolDescription]:
        """Get tool by name."""
        return self.tools.get(name)
    
    def get_tools_by_capability(self, capability: str) -> List[ToolDescription]:
        """Get tools that have a specific capability."""
        matching_tools = []
        
        for tool in self.tools.values():
            if capability.lower() in [cap.lower() for cap in tool.capabilities]:
                matching_tools.append(tool)
        
        return matching_tools
    
    def get_all_tools(self) -> List[ToolDescription]:
        """Get all registered tools."""
        return list(self.tools.values())
    
    async def select_best_tools_for_query(self, query: str, llm_client=None) -> List[str]:
        """
        Use LLM to select the best tools for a given query.
        
        Args:
            query: User query
            llm_client: LLM client for tool selection (optional)
            
        Returns:
            List of tool names that should be used for the query
        """
        if not self.tools:
            return []
        
        if not llm_client:
            # Fallback to rule-based selection
            return self._rule_based_tool_selection(query)
        
        # Use LLM for intelligent tool selection
        try:
            tools_description = self.get_tools_for_llm()
            
            selection_prompt = f"""
            Available tools:
            {tools_description}
            
            User query: "{query}"
            
            Which tool(s) would be most appropriate for this query? 
            Consider the tool capabilities and the user's question.
            
            Return only the tool names as a JSON array of strings.
            """
            
            response = await llm_client.generate(
                prompt=selection_prompt,
                temperature=0.3,
                max_tokens=100
            )
            
            # Parse LLM response
            import json
            import re
            
            # Try to extract JSON array from response
            json_match = re.search(r'\[.*\]', response, re.DOTALL)
            if json_match:
                selected_tools = json.loads(json_match.group())
                if isinstance(selected_tools, list):
                    # Validate that selected tools exist
                    valid_tools = [tool for tool in selected_tools if tool in self.tools]
                    self.logger.info(f"[TOOL_REGISTRY] LLM selected tools: {valid_tools}")
                    return valid_tools
            
            # Fallback to rule-based selection
            return self._rule_based_tool_selection(query)
            
        except Exception as e:
            self.logger.error(f"[TOOL_REGISTRY] Error in LLM tool selection: {str(e)}")
            return self._rule_based_tool_selection(query)
    
    def _rule_based_tool_selection(self, query: str) -> List[str]:
        """Rule-based tool selection as fallback."""
        query_lower = query.lower()
        selected_tools = []
        
        # Simple keyword matching
        if any(term in query_lower for term in ["px4", "firmware", "parameter", "failsafe"]):
            if "px4_query" in self.tools:
                selected_tools.append("px4_query")
        
        if any(term in query_lower for term in ["ardupilot", "ardu"]):
            if "ardupilot_query" in self.tools:
                selected_tools.append("ardupilot_query")
        
        if any(term in query_lower for term in ["dronecan", "can", "protocol"]):
            if "dronecan_query" in self.tools:
                selected_tools.append("dronecan_query")
        
        if any(term in query_lower for term in ["mavlink", "message", "communication"]):
            if "mavlink_query" in self.tools:
                selected_tools.append("mavlink_query")
        
        # Default to PX4 if no specific match
        if not selected_tools and "px4_query" in self.tools:
            selected_tools.append("px4_query")
        
        self.logger.info(f"[TOOL_REGISTRY] Rule-based selection: {selected_tools}")
        return selected_tools
    
    def validate_tool_call(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate tool call arguments against schema.
        
        Args:
            tool_name: Name of the tool
            arguments: Arguments to validate
            
        Returns:
            Validation result
        """
        tool = self.tools.get(tool_name)
        if not tool:
            return {
                "valid": False,
                "errors": [f"Tool '{tool_name}' not found"]
            }
        
        # Basic schema validation
        errors = []
        schema = tool.input_schema
        
        if "properties" in schema:
            required = schema.get("required", [])
            
            # Check required fields
            for field in required:
                if field not in arguments:
                    errors.append(f"Missing required field: {field}")
            
            # Check field types
            for field_name, field_value in arguments.items():
                if field_name in schema["properties"]:
                    field_schema = schema["properties"][field_name]
                    expected_type = field_schema.get("type")
                    
                    if expected_type == "string" and not isinstance(field_value, str):
                        errors.append(f"Field '{field_name}' must be string")
                    elif expected_type == "object" and not isinstance(field_value, dict):
                        errors.append(f"Field '{field_name}' must be object")
                    elif expected_type == "array" and not isinstance(field_value, list):
                        errors.append(f"Field '{field_name}' must be array")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors
        }
    
    def get_tool_schema(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """Get tool schema by name."""
        tool = self.tools.get(tool_name)
        return tool.input_schema if tool else None
    
    def list_tools(self) -> List[str]:
        """List all available tool names."""
        return list(self.tools.keys())
    
    def get_tool_count(self) -> int:
        """Get the number of registered tools."""
        return len(self.tools)
    
    def validate_tool_availability(self) -> Dict[str, bool]:
        """
        Validate tool availability and health.
        
        Returns:
            Dictionary mapping tool names to availability status
        """
        availability = {}
        
        for tool_name in self.tools:
            # For now, assume tools are available if registered
            # In a real implementation, this would check actual service health
            availability[tool_name] = True
            
            # TODO: Add actual health checks for each tool
            # This could involve:
            # - Pinging the MCP server
            # - Checking tool-specific health endpoints
            # - Validating tool schemas
            
        return availability 