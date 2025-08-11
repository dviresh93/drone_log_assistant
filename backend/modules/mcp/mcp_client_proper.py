"""
Proper MCP Client implementation using real MCP protocol.

This module implements the actual MCP protocol instead of HTTP JSON calls,
including tool discovery, schema validation, and proper message formatting.
"""

import asyncio
import json
import logging
import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from datetime import datetime
import aiohttp

try:
    import jsonschema
    from jsonschema import ValidationError as JSONSchemaValidationError
    JSONSCHEMA_AVAILABLE = True
except Exception:
    JSONSCHEMA_AVAILABLE = False


@dataclass
class MCPTool:
    """Represents an MCP tool with schema information."""
    name: str
    description: str
    input_schema: Dict[str, Any]
    output_schema: Optional[Dict[str, Any]] = None


@dataclass
class MCPToolResult:
    """Result from an MCP tool call."""
    content: str
    is_error: bool = False
    error_message: Optional[str] = None


class ProperMCPClient:
    """
    Proper MCP client implementing the real MCP protocol.
    
    This replaces the HTTP JSON approach with actual MCP protocol
    including tool discovery, schema validation, and proper message format.
    """
    
    def __init__(self, server_url: str = None, timeout: int = 30):
        """
        Initialize proper MCP client.
        
        Args:
            server_url: MCP server URL (defaults to PX4_AGENT_URL env var)
            timeout: Request timeout in seconds
        """
        import os
        # Use dedicated MCP server URL; do not reuse PX4_AGENT_URL (that points to px4-agent)
        self.server_url = server_url or os.getenv("MCP_SERVER_URL", "http://localhost:8080")
        self.timeout = timeout
        self.retry_attempts = int(os.getenv("MCP_RETRY_ATTEMPTS", "3"))
        self.retry_delay = 1  # seconds
        self.retry_backoff_factor = 2  # exponential backoff multiplier
        
        # Setup logging
        self.logger = logging.getLogger(__name__)
        
        # Session for HTTP requests - lazy initialization
        self._session = None
        self._session_lock = asyncio.Lock()
        
        # Cache for discovered tools
        self._tools_cache: Dict[str, MCPTool] = {}
        self._tools_cache_timestamp = 0
        self._cache_ttl = 300  # 5 minutes
        
        self.logger.info(f"Proper MCP Client initialized with server: {self.server_url}")

    async def call_tool(self, tool_name: str, query: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Legacy-compatible adapter used by PX4Expert.
        Delegates to proper MCP call with validation and returns legacy dict shape.
        """
        # Map legacy tool name to proper one
        mapped_tool = "px4_query" if tool_name in ("px4_agent", "px4_query") else tool_name
        arguments: Dict[str, Any] = {"query": query}
        if context:
            arguments["context"] = context
        try:
            result = await self.call_tool_with_validation(mapped_tool, arguments)
            if result.is_error:
                return {"success": False, "data": None, "error": result.error_message}
            # Return in legacy structure expected by PX4Expert
            return {"success": True, "data": {"response": result.content}}
        except Exception as e:
            return {"success": False, "data": None, "error": str(e)}
    
    async def _ensure_session(self):
        """Ensure session exists and is not closed."""
        if self._session is None or self._session.closed:
            async with self._session_lock:
                if self._session is None or self._session.closed:
                    self.logger.debug("[MCP] Creating new aiohttp session")
                    self._session = aiohttp.ClientSession(
                        timeout=aiohttp.ClientTimeout(total=self.timeout)
                    )
        return self._session
    
    async def __aenter__(self):
        await self._ensure_session()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
    
    async def discover_tools(self) -> List[MCPTool]:
        """
        Discover available tools using MCP protocol.
        """
        if time.time() - self._tools_cache_timestamp < self._cache_ttl:
            self.logger.info(f"[MCP] Using cached tools ({len(self._tools_cache)} tools)")
            return list(self._tools_cache.values())
        
        session = await self._ensure_session()
        mcp_message = {
            "jsonrpc": "2.0",
            "id": self._generate_request_id(),
            "method": "tools/list",
            "params": {}
        }
        try:
            self.logger.info("[MCP] Discovering tools using MCP protocol")
            async with session.post(
                f"{self.server_url}/mcp",
                json=mcp_message,
                headers={"Content-Type": "application/json"}
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    tools = []
                    for tool_data in data.get("result", {}).get("tools", []):
                        tool = MCPTool(
                            name=tool_data.get("name", ""),
                            description=tool_data.get("description", ""),
                            input_schema=tool_data.get("inputSchema", {}),
                            output_schema=tool_data.get("outputSchema")
                        )
                        tools.append(tool)
                        self._tools_cache[tool.name] = tool
                    self._tools_cache_timestamp = time.time()
                    self.logger.info(f"[MCP] Discovered {len(tools)} tools")
                    return tools
                else:
                    self.logger.warning(f"[MCP] Tool discovery failed with status {response.status}")
                    return []
        except Exception as e:
            self.logger.error(f"[MCP] Error discovering tools: {str(e)}")
            return []
    
    async def call_tool_with_validation(self, tool_name: str, arguments: Dict[str, Any]) -> MCPToolResult:
        """
        Call tool with schema validation using MCP protocol.
        """
        tool = await self._get_tool(tool_name)
        if not tool:
            return MCPToolResult(content="", is_error=True, error_message=f"Tool '{tool_name}' not found")
        
        # Validate input
        input_valid, input_error = self._validate_with_jsonschema(arguments, tool.input_schema)
        if not input_valid:
            return MCPToolResult(content="", is_error=True, error_message=f"Invalid arguments: {input_error}")
        
        result = await self._call_tool_mcp(tool_name, arguments)
        
        # Optional output validation
        if tool.output_schema and not result.is_error:
            out_valid, out_error = self._validate_with_jsonschema({"content": result.content}, tool.output_schema)
            if not out_valid:
                return MCPToolResult(content="", is_error=True, error_message=f"Invalid output: {out_error}")
        
        return result
    
    def _validate_with_jsonschema(self, instance: Dict[str, Any], schema: Optional[Dict[str, Any]]):
        if JSONSCHEMA_AVAILABLE and schema:
            try:
                jsonschema.validate(instance=instance, schema=schema)
                return True, None
            except JSONSchemaValidationError as ve:
                return False, ve.message
        # Fallback accept
        return True, None
    
    async def _call_tool_mcp(self, tool_name: str, arguments: Dict[str, Any]) -> MCPToolResult:
        session = await self._ensure_session()
        mcp_message = {
            "jsonrpc": "2.0",
            "id": self._generate_request_id(),
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments
            }
        }
        for attempt in range(self.retry_attempts):
            try:
                self.logger.info(f"[MCP] Calling tool '{tool_name}' (attempt {attempt + 1})")
                call_start = time.time()
                async with session.post(
                    f"{self.server_url}/mcp",
                    json=mcp_message,
                    headers={"Content-Type": "application/json"}
                ) as response:
                    data = await response.json()
                    call_duration = time.time() - call_start
                    self.logger.info(f"[MCP] Tool '{tool_name}' call finished in {call_duration:.2f}s")
                    if response.status == 200 and "result" in data:
                        content = data["result"].get("content", "")
                        return MCPToolResult(content=content, is_error=False)
                    elif "error" in data:
                        return MCPToolResult(content="", is_error=True, error_message=data["error"].get("message", "Unknown error"))
                    else:
                        return MCPToolResult(content="", is_error=True, error_message=f"HTTP {response.status}")
            except asyncio.TimeoutError:
                self.logger.warning(f"[MCP] Tool '{tool_name}' timeout (attempt {attempt + 1})")
                if attempt < self.retry_attempts - 1:
                    delay = self.retry_delay * (self.retry_backoff_factor ** attempt)
                    self.logger.info(f"[MCP] Retrying in {delay}s with exponential backoff")
                    await asyncio.sleep(delay)
                else:
                    return MCPToolResult(content="", is_error=True, error_message="Request timeout")
            except Exception as e:
                self.logger.error(f"[MCP] Tool '{tool_name}' error (attempt {attempt + 1}): {str(e)}")
                if attempt < self.retry_attempts - 1:
                    delay = self.retry_delay * (self.retry_backoff_factor ** attempt)
                    self.logger.info(f"[MCP] Retrying in {delay}s with exponential backoff")
                    await asyncio.sleep(delay)
                else:
                    return MCPToolResult(content="", is_error=True, error_message=f"Connection error: {str(e)}")
        return MCPToolResult(content="", is_error=True, error_message="All retry attempts failed")
    
    async def _get_tool(self, tool_name: str) -> Optional[MCPTool]:
        if tool_name not in self._tools_cache:
            await self.discover_tools()
        return self._tools_cache.get(tool_name)
    
    def _generate_request_id(self) -> str:
        return f"req_{int(time.time() * 1000)}_{id(self)}"
    
    async def health_check(self) -> bool:
        try:
            session = await self._ensure_session()
            async with session.get(f"{self.server_url}/health") as response:
                return response.status == 200
        except Exception as e:
            self.logger.error(f"[MCP] Health check failed: {str(e)}")
            return False
    
    async def close(self):
        if self._session and not self._session.closed:
            await self._session.close()
            self.logger.info("[MCP] Client session closed")
    
    def __del__(self):
        if hasattr(self, '_session') and self._session and not self._session.closed:
            try:
                # Try to get the current event loop
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    # If loop is running, create a task
                    loop.create_task(self._session.close())
                else:
                    # If no running loop, run the coroutine in a new loop
                    asyncio.run(self._session.close())
            except RuntimeError:
                # No event loop available, just log the warning
                import warnings
                warnings.warn("MCP client session not properly closed - no event loop available", RuntimeWarning)
            except Exception as e:
                # Any other error, just log it
                import warnings
                warnings.warn(f"Failed to close MCP client session: {e}", RuntimeWarning) 