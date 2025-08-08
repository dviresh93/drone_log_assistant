"""
MCP (Model Context Protocol) integration module for ulog_parser_webapp.
Proper MCP client and enhanced tool registry are the supported interfaces.
"""

from .mcp_client_proper import ProperMCPClient, MCPTool, MCPToolResult
from .tool_registry_enhanced import EnhancedToolRegistry

__all__ = [
    'ProperMCPClient',
    'MCPTool',
    'MCPToolResult',
    'EnhancedToolRegistry',
] 