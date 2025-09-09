"""
MCP Tool Discovery Manager

This module implements agentic discovery of MCP tools, allowing agents to
dynamically discover and coordinate with each other without hardcoded configurations.
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime, timedelta

try:
    from modules.mcp.mcp_client_proper import ProperMCPClient, MCPTool
    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False


@dataclass
class DiscoveredTool:
    """Represents a discovered MCP tool with metadata"""
    name: str
    description: str
    server_url: str
    input_schema: Dict[str, Any]
    output_schema: Optional[Dict[str, Any]]
    capabilities: List[str]
    confidence_threshold: float
    last_seen: datetime
    is_available: bool = True


class MCPToolDiscovery:
    """
    Discovers and manages MCP tools dynamically.
    
    This implements the agentic approach where tools discover each other
    through the MCP protocol rather than hardcoded configurations.
    """
    
    def __init__(self, discovery_urls: Optional[List[str]] = None):
        """
        Initialize MCP tool discovery.
        
        Args:
            discovery_urls: List of MCP server URLs to discover. If None, uses defaults.
        """
        self.logger = logging.getLogger(__name__)
        
        # Use proper MCP protocol servers
        if discovery_urls is None:
            self.discovery_urls = [
                "http://px4-agent:8080",  # PX4 Agent MCP server
                "http://log-agent:8080",  # Log Expert MCP server
            ]
        else:
            self.discovery_urls = discovery_urls
        
        # Custom API servers (for future agents that don't support MCP)
        self.custom_api_urls = []
        
        # Discovered tools cache
        self.discovered_tools: Dict[str, DiscoveredTool] = {}
        
        # Discovery settings
        self.discovery_interval = 300  # 5 minutes
        self.tool_ttl = 600  # 10 minutes
        self.last_discovery = None
        
        self.logger.info(f"[MCP_DISCOVERY] Initialized with {len(self.discovery_urls)} discovery URLs")
    
    async def discover_tools(self) -> Dict[str, DiscoveredTool]:
        """
        Discover available MCP tools from all configured servers.
        
        Returns:
            Dictionary of discovered tools
        """
        if not MCP_AVAILABLE:
            self.logger.warning("[MCP_DISCOVERY] MCP not available, returning empty discovery")
            return {}
        
        self.logger.info(f"[MCP_DISCOVERY] Starting tool discovery from {len(self.discovery_urls)} MCP servers")
        
        # Discover tools from MCP servers
        mcp_discovery_tasks = [
            self._discover_from_server(url) for url in self.discovery_urls
        ]
        
        # Execute discovery tasks
        results = await asyncio.gather(*mcp_discovery_tasks, return_exceptions=True)
        
        # Process MCP results
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                self.logger.error(f"[MCP_DISCOVERY] Failed to discover from MCP server {self.discovery_urls[i]}: {result}")
            elif result:
                self.discovered_tools.update(result)
        
        # Clean up stale tools
        self._cleanup_stale_tools()
        
        self.last_discovery = datetime.now()
        self.logger.info(f"[MCP_DISCOVERY] Discovered {len(self.discovered_tools)} tools")
        
        return self.discovered_tools
    
    async def _discover_from_server(self, server_url: str) -> Dict[str, DiscoveredTool]:
        """Discover tools from a specific MCP server."""
        try:
            async with ProperMCPClient(server_url) as client:
                tools = await client.discover_tools()
                
                discovered = {}
                for tool in tools:
                    # Extract capabilities from tool description/schema
                    capabilities = self._extract_capabilities(tool)
                    
                    # Determine confidence threshold based on tool type
                    confidence_threshold = self._determine_confidence_threshold(tool)
                    
                    discovered_tool = DiscoveredTool(
                        name=tool.name,
                        description=tool.description,
                        server_url=server_url,
                        input_schema=tool.input_schema,
                        output_schema=tool.output_schema,
                        capabilities=capabilities,
                        confidence_threshold=confidence_threshold,
                        last_seen=datetime.now()
                    )
                    
                    discovered[tool.name] = discovered_tool
                    self.logger.info(f"[MCP_DISCOVERY] Discovered tool: {tool.name} from {server_url}")
                
                return discovered
                
        except Exception as e:
            self.logger.error(f"[MCP_DISCOVERY] Error discovering from {server_url}: {e}")
            return {}
    
    async def _discover_from_custom_api(self, api_url: str) -> Dict[str, DiscoveredTool]:
        """Discover tools from custom API servers (not MCP protocol)."""
        try:
            import aiohttp
            
            async with aiohttp.ClientSession() as session:
                # Try to get tools list from custom API
                async with session.get(f"{api_url}/tools") as response:
                    if response.status == 200:
                        tools_data = await response.json()
                        
                        discovered = {}
                        for tool_data in tools_data:
                            tool_name = tool_data.get("name", "")
                            description = tool_data.get("description", "")
                            
                            # Extract capabilities from description
                            capabilities = self._extract_capabilities_from_description(description)
                            
                            # Determine confidence threshold
                            confidence_threshold = self._determine_confidence_threshold_from_description(description)
                            
                            discovered_tool = DiscoveredTool(
                                name=tool_name,
                                description=description,
                                server_url=api_url,
                                input_schema=tool_data.get("inputSchema", {}),
                                output_schema=None,
                                capabilities=capabilities,
                                confidence_threshold=confidence_threshold,
                                last_seen=datetime.now()
                            )
                            
                            discovered[tool_name] = discovered_tool
                            self.logger.info(f"[MCP_DISCOVERY] Discovered custom API tool: {tool_name} from {api_url}")
                        
                        return discovered
                    else:
                        self.logger.warning(f"[MCP_DISCOVERY] Custom API {api_url} returned status {response.status}")
                        return {}
                        
        except Exception as e:
            self.logger.error(f"[MCP_DISCOVERY] Error discovering from custom API {api_url}: {e}")
            return {}
    
    def _extract_capabilities_from_description(self, description: str) -> List[str]:
        """Extract capabilities from tool description."""
        capabilities = []
        description_lower = description.lower()
        
        # PX4-related capabilities
        if any(keyword in description_lower for keyword in ["px4", "firmware", "autopilot"]):
            capabilities.extend(["px4_firmware", "autopilot"])
        
        if any(keyword in description_lower for keyword in ["query", "question", "knowledge"]):
            capabilities.append("general_query")
        
        if any(keyword in description_lower for keyword in ["code", "search"]):
            capabilities.append("code_search")
        
        if any(keyword in description_lower for keyword in ["flight", "mode"]):
            capabilities.extend(["flight_modes", "navigation"])
        
        if any(keyword in description_lower for keyword in ["domain", "knowledge"]):
            capabilities.append("domain_knowledge")
        
        if any(keyword in description_lower for keyword in ["categorize", "category"]):
            capabilities.append("question_categorization")
        
        if any(keyword in description_lower for keyword in ["issue", "problem"]):
            capabilities.append("troubleshooting")
        
        return list(set(capabilities))  # Remove duplicates
    
    def _determine_confidence_threshold_from_description(self, description: str) -> float:
        """Determine confidence threshold based on tool description."""
        description_lower = description.lower()
        
        # High confidence for specific technical tools
        if any(keyword in description_lower for keyword in ["px4", "firmware", "query"]):
            return 0.75
        
        # Medium confidence for general tools
        if any(keyword in description_lower for keyword in ["search", "categorize"]):
            return 0.6
        
        # Default threshold
        return 0.5
    
    def _extract_capabilities(self, tool: MCPTool) -> List[str]:
        """Extract capabilities from tool description and schema."""
        capabilities = []
        
        # Extract from description
        description_lower = tool.description.lower()
        
        # PX4-related capabilities
        if any(keyword in description_lower for keyword in ["px4", "firmware", "autopilot"]):
            capabilities.extend(["px4_firmware", "autopilot"])
        
        if any(keyword in description_lower for keyword in ["parameter", "config", "setting"]):
            capabilities.append("parameters")
        
        if any(keyword in description_lower for keyword in ["flight", "mode", "navigation"]):
            capabilities.extend(["flight_modes", "navigation"])
        
        if any(keyword in description_lower for keyword in ["failsafe", "safety"]):
            capabilities.append("failsafe")
        
        # Log-related capabilities
        if any(keyword in description_lower for keyword in ["log", "flight data", "timeline"]):
            capabilities.extend(["flight_data", "timeline"])
        
        if any(keyword in description_lower for keyword in ["health", "status", "diagnostic"]):
            capabilities.append("health_status")
        
        # General capabilities
        if any(keyword in description_lower for keyword in ["query", "question", "answer"]):
            capabilities.append("general_query")
        
        return list(set(capabilities))  # Remove duplicates
    
    def _determine_confidence_threshold(self, tool: MCPTool) -> float:
        """Determine confidence threshold based on tool type."""
        description_lower = tool.description.lower()
        
        # High confidence for specific technical tools
        if any(keyword in description_lower for keyword in ["px4", "firmware", "parameter"]):
            return 0.75
        
        # Medium confidence for general tools
        if any(keyword in description_lower for keyword in ["query", "question"]):
            return 0.6
        
        # Default threshold
        return 0.5
    
    def _cleanup_stale_tools(self):
        """Remove tools that haven't been seen recently."""
        cutoff_time = datetime.now() - timedelta(seconds=self.tool_ttl)
        stale_tools = [
            name for name, tool in self.discovered_tools.items()
            if tool.last_seen < cutoff_time
        ]
        
        for name in stale_tools:
            del self.discovered_tools[name]
            self.logger.info(f"[MCP_DISCOVERY] Removed stale tool: {name}")
    
    def get_tools_by_capability(self, capability: str) -> List[DiscoveredTool]:
        """Get tools that have a specific capability."""
        return [
            tool for tool in self.discovered_tools.values()
            if tool.is_available and capability in tool.capabilities
        ]
    
    def get_available_tools(self) -> List[DiscoveredTool]:
        """Get all available tools."""
        return [tool for tool in self.discovered_tools.values() if tool.is_available]
    
    def get_tool(self, tool_name: str) -> Optional[DiscoveredTool]:
        """Get a specific tool by name."""
        return self.discovered_tools.get(tool_name)
    
    async def refresh_discovery(self) -> Dict[str, DiscoveredTool]:
        """Refresh tool discovery if needed."""
        if (self.last_discovery is None or 
            datetime.now() - self.last_discovery > timedelta(seconds=self.discovery_interval)):
            return await self.discover_tools()
        
        return self.discovered_tools 