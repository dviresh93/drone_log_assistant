"""
Standardized MCP client interface for communicating with px4_agent MCP server.
"""

import os
import json
import logging
import asyncio
import aiohttp
from typing import Dict, Any, Optional, List
from datetime import datetime
import time
import weakref

class MCPClient:
    """
    Standardized interface for communicating with MCP servers.
    Currently supports px4_agent MCP server.
    """
    
    def __init__(self, server_url: str = None, timeout: int = 30):
        """
        Initialize MCP client with server configuration.
        
        Args:
            server_url: MCP server URL (defaults to PX4_AGENT_URL env var)
            timeout: Request timeout in seconds
        """
        self.server_url = server_url or os.getenv("PX4_AGENT_URL", "http://localhost:8080")
        self.timeout = timeout
        self.retry_attempts = int(os.getenv("MCP_RETRY_ATTEMPTS", "3"))
        self.retry_delay = 1  # seconds
        
        # Setup logging
        self.logger = logging.getLogger(__name__)
        
        # Session for HTTP requests - lazy initialization
        self._session = None
        self._session_lock = asyncio.Lock()
        
        self.logger.info(f"MCP Client initialized with server: {self.server_url}")
    
    async def _ensure_session(self):
        """Ensure session exists and is not closed."""
        if self._session is None or self._session.closed:
            async with self._session_lock:
                # Double-check after acquiring lock
                if self._session is None or self._session.closed:
                    self.logger.debug("[MCP] Creating new aiohttp session")
                    self._session = aiohttp.ClientSession(
                        timeout=aiohttp.ClientTimeout(total=self.timeout)
                    )
        return self._session
    
    async def __aenter__(self):
        """Async context manager entry."""
        await self._ensure_session()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()
    
    async def call_tool(self, tool_name: str, query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Call a specific MCP tool with query and optional context.
        
        Args:
            tool_name: Name of the tool to call
            query: The query to send to the tool
            context: Optional context data to include
            
        Returns:
            Standardized response format: {"success": bool, "data": any, "error": str}
        """
        session = await self._ensure_session()
        
        payload = {
            "tool": tool_name,
            "query": query,
            "timestamp": datetime.now().isoformat()
        }
        
        if context:
            payload["context"] = context
        
        for attempt in range(self.retry_attempts):
            try:
                self.logger.info(f"[MCP] Calling tool '{tool_name}' (attempt {attempt + 1})")
                self.logger.debug(f"[MCP] Request payload: {json.dumps(payload, indent=2)}")
                
                async with session.post(
                    f"{self.server_url}/tool",
                    json=payload,
                    headers={"Content-Type": "application/json"}
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        self.logger.info(f"[MCP] Tool '{tool_name}' call successful")
                        self.logger.debug(f"[MCP] Response data: {json.dumps(data, indent=2)}")
                        return {
                            "success": True,
                            "data": data,
                            "error": None
                        }
                    else:
                        error_text = await response.text()
                        self.logger.warning(f"[MCP] Tool '{tool_name}' failed with status {response.status}: {error_text}")
                        if attempt == self.retry_attempts - 1:
                            return {
                                "success": False,
                                "data": None,
                                "error": f"HTTP {response.status}: {error_text}"
                            }
                        
            except asyncio.TimeoutError:
                self.logger.warning(f"[MCP] Tool '{tool_name}' timeout (attempt {attempt + 1})")
                if attempt == self.retry_attempts - 1:
                    return {
                        "success": False,
                        "data": None,
                        "error": "Request timeout"
                    }
                    
            except aiohttp.ClientError as e:
                self.logger.warning(f"[MCP] Tool '{tool_name}' connection error (attempt {attempt + 1}): {e}")
                if attempt == self.retry_attempts - 1:
                    return {
                        "success": False,
                        "data": None,
                        "error": f"Connection error: {str(e)}"
                    }
                    
            except Exception as e:
                self.logger.error(f"[MCP] Tool '{tool_name}' unexpected error (attempt {attempt + 1}): {e}")
                if attempt == self.retry_attempts - 1:
                    return {
                        "success": False,
                        "data": None,
                        "error": f"Unexpected error: {str(e)}"
                    }
            
            # Exponential backoff
            if attempt < self.retry_attempts - 1:
                await asyncio.sleep(self.retry_delay * (2 ** attempt))
        
        return {
            "success": False,
            "data": None,
            "error": "All retry attempts failed"
        }
    
    async def get_available_tools(self) -> List[Dict[str, Any]]:
        """
        Discover available tools from MCP server.
        
        Returns:
            List of available tools with their capabilities
        """
        session = await self._ensure_session()
        
        try:
            self.logger.info(f"[MCP] Discovering available tools from {self.server_url}/tools")
            async with session.get(f"{self.server_url}/tools") as response:
                if response.status == 200:
                    tools = await response.json()
                    self.logger.info(f"[MCP] Discovered {len(tools)} available MCP tools")
                    self.logger.debug(f"[MCP] Available tools: {json.dumps(tools, indent=2)}")
                    return tools
                else:
                    self.logger.warning(f"[MCP] Failed to get tools: HTTP {response.status}")
                    return []
                    
        except Exception as e:
            self.logger.error(f"[MCP] Error discovering MCP tools: {e}")
            return []
    
    async def health_check(self) -> bool:
        """
        Check if MCP server is available and responsive.
        
        Returns:
            True if server is healthy, False otherwise
        """
        session = await self._ensure_session()
        
        try:
            self.logger.info(f"[MCP] Checking server health at {self.server_url}/health")
            async with session.get(f"{self.server_url}/health") as response:
                is_healthy = response.status == 200
                self.logger.info(f"[MCP] Server health check: {'PASS' if is_healthy else 'FAIL'} (status: {response.status})")
                return is_healthy
                
        except Exception as e:
            self.logger.error(f"[MCP] Server health check failed: {e}")
            return False
    
    async def close(self):
        """Close the HTTP session properly."""
        if self._session and not self._session.closed:
            self.logger.debug("[MCP] Closing aiohttp session")
            await self._session.close()
            self._session = None

    def __del__(self):
        """Cleanup on garbage collection - but don't create tasks."""
        # Just log that cleanup is needed - don't create async tasks in __del__
        if self._session and not self._session.closed:
            self.logger.warning("[MCP] MCPClient destroyed with active session - potential resource leak") 