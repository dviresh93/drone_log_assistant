"""
MCP tool registry for managing registered MCP tools and their capabilities.
"""

import os
import logging
from dataclasses import dataclass
from typing import List, Dict, Any, Optional

@dataclass
class ToolInfo:
    """Information about a registered MCP tool."""
    name: str
    description: str
    server_url: str
    capabilities: List[str]
    example_queries: List[str]
    enabled: bool = True
    timeout: int = 30

class ToolRegistry:
    """
    Registry for managing MCP tools and their capabilities.
    Provides formatted tool descriptions for LLM prompts.
    """
    
    def __init__(self):
        """Initialize the tool registry."""
        self.tools: Dict[str, ToolInfo] = {}
        self.logger = logging.getLogger(__name__)
        
        # Register default tools
        self._register_default_tools()
    
    def _register_default_tools(self):
        """Register the default MCP tools."""
        px4_agent_tool = ToolInfo(
            name="px4_agent",
            description="PX4 firmware and codebase expert. Answers technical questions about PX4 systems, algorithms, failsafes, and implementation details.",
            server_url=os.getenv("PX4_AGENT_URL", "http://localhost:8080"),
            capabilities=["px4_systems", "failsafe_logic", "parameter_explanations", "algorithm_details"],
            example_queries=[
                "How does RC loss failsafe work in PX4?",
                "What causes roll oscillations in multicopter?",
                "Explain EKF GPS handling during outages",
                "What parameters affect battery failsafe?",
                "How does the PX4 flight controller handle GPS loss?",
                "What are the different flight modes in PX4?",
                "How does the EKF algorithm work in PX4?",
                "What causes altitude hold issues?"
            ]
        )
        
        self.register_tool(px4_agent_tool)
        self.logger.info("Default MCP tools registered")
    
    def register_tool(self, tool_info: ToolInfo):
        """
        Register an MCP tool.
        
        Args:
            tool_info: Tool information to register
        """
        self.tools[tool_info.name] = tool_info
        self.logger.info(f"Registered MCP tool: {tool_info.name}")
    
    def get_tool_info(self, tool_name: str) -> Optional[ToolInfo]:
        """
        Get information about a specific tool.
        
        Args:
            tool_name: Name of the tool
            
        Returns:
            ToolInfo if found, None otherwise
        """
        return self.tools.get(tool_name)
    
    def get_enabled_tools(self) -> List[ToolInfo]:
        """
        Get all enabled tools.
        
        Returns:
            List of enabled ToolInfo objects
        """
        return [tool for tool in self.tools.values() if tool.enabled]
    
    def get_tools_for_llm(self) -> str:
        """
        Get formatted tool descriptions for LLM prompt.
        
        Returns:
            Formatted string describing available tools
        """
        enabled_tools = self.get_enabled_tools()
        
        if not enabled_tools:
            return "No MCP tools are currently available."
        
        tool_descriptions = []
        for tool in enabled_tools:
            examples = "\n".join([f"  - {query}" for query in tool.example_queries[:3]])
            description = f"""
{tool.name.upper()}:
Description: {tool.description}
Capabilities: {', '.join(tool.capabilities)}
Example queries:
{examples}
"""
            tool_descriptions.append(description)
        
        return "\n".join(tool_descriptions)
    
    def get_tool_capabilities(self, tool_name: str) -> List[str]:
        """
        Get capabilities of a specific tool.
        
        Args:
            tool_name: Name of the tool
            
        Returns:
            List of capabilities
        """
        tool_info = self.get_tool_info(tool_name)
        return tool_info.capabilities if tool_info else []
    
    def is_tool_available(self, tool_name: str) -> bool:
        """
        Check if a tool is available and enabled.
        
        Args:
            tool_name: Name of the tool
            
        Returns:
            True if tool is available and enabled
        """
        tool_info = self.get_tool_info(tool_name)
        return tool_info is not None and tool_info.enabled
    
    def get_tool_examples(self, tool_name: str) -> List[str]:
        """
        Get example queries for a specific tool.
        
        Args:
            tool_name: Name of the tool
            
        Returns:
            List of example queries
        """
        tool_info = self.get_tool_info(tool_name)
        return tool_info.example_queries if tool_info else []
    
    def list_tools(self) -> List[str]:
        """
        Get list of all registered tool names.
        
        Returns:
            List of tool names
        """
        return list(self.tools.keys())
    
    def enable_tool(self, tool_name: str):
        """Enable a tool."""
        if tool_name in self.tools:
            self.tools[tool_name].enabled = True
            self.logger.info(f"Enabled MCP tool: {tool_name}")
    
    def disable_tool(self, tool_name: str):
        """Disable a tool."""
        if tool_name in self.tools:
            self.tools[tool_name].enabled = False
            self.logger.info(f"Disabled MCP tool: {tool_name}")
    
    def get_tool_stats(self) -> Dict[str, Any]:
        """
        Get statistics about registered tools.
        
        Returns:
            Dictionary with tool statistics
        """
        total_tools = len(self.tools)
        enabled_tools = len(self.get_enabled_tools())
        
        return {
            "total_tools": total_tools,
            "enabled_tools": enabled_tools,
            "disabled_tools": total_tools - enabled_tools,
            "tool_names": self.list_tools()
        } 