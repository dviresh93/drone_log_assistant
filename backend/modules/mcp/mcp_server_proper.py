"""
Proper MCP Server implementation using real MCP protocol.

This module implements the actual MCP protocol server instead of HTTP JSON endpoints,
including tool registration, schema validation, and proper message handling.
"""

import asyncio
import json
import logging
from typing import Dict, Any, List, Optional, Callable, Union
from dataclasses import dataclass
from datetime import datetime
import os
import aiohttp

try:
    from fastapi import FastAPI, Request
    from fastapi.responses import JSONResponse
    import uvicorn
    FASTAPI_AVAILABLE = True
except Exception:
    FASTAPI_AVAILABLE = False

try:
    from pydantic import BaseModel, ValidationError
    from typing import Literal
    PYDANTIC_AVAILABLE = True
except Exception:
    PYDANTIC_AVAILABLE = False

try:
    import jsonschema
    from jsonschema import ValidationError as JSONSchemaValidationError
    JSONSCHEMA_AVAILABLE = True
except Exception:
    JSONSCHEMA_AVAILABLE = False

EXPERTS_AVAILABLE = False


@dataclass
class MCPTool:
    """Represents an MCP tool with schema information."""
    name: str
    description: str
    input_schema: Dict[str, Any]
    output_schema: Optional[Dict[str, Any]] = None
    handler: Optional[Callable] = None


@dataclass
class MCPToolResult:
    """Result from an MCP tool call."""
    content: str
    is_error: bool = False
    error_message: Optional[str] = None


if PYDANTIC_AVAILABLE:
    class JSONRPCRequest(BaseModel):
        jsonrpc: "Literal['2.0']"  # type: ignore
        id: Union[str, int]
        method: str
        params: Dict[str, Any] = {}


class ProperMCPServer:
    """
    Proper MCP server implementing the real MCP protocol.
    
    This replaces the HTTP JSON approach with actual MCP protocol
    including tool registration, schema validation, and proper message handling.
    """
    
    def __init__(self, server_name: str = "px4-mcp-server", version: str = "1.0.0"):
        """
        Initialize proper MCP server.
        
        Args:
            server_name: Name of the MCP server
            version: Version of the MCP server
        """
        self.server_name = server_name
        self.version = version
        self.logger = logging.getLogger(__name__)
        
        # Registered tools
        self.tools: Dict[str, MCPTool] = {}
        
        # FastAPI app if available
        self.app: Optional["FastAPI"] = None  # type: ignore
        if FASTAPI_AVAILABLE:
            self.app = FastAPI(title=server_name, version=version)
            self._setup_routes()
        
        self.logger.info(f"Proper MCP Server '{server_name}' v{version} initialized")
    
    def _setup_routes(self):
        """Setup routes for MCP protocol if FastAPI is available."""
        if not self.app:
            return
        
        if PYDANTIC_AVAILABLE:
            @self.app.post("/mcp")
            async def handle_mcp_request_pydantic(req: JSONRPCRequest):  # type: ignore
                try:
                    body = req.dict()
                except ValidationError as e:  # pragma: no cover
                    return JSONResponse(
                        status_code=400,
                        content={
                            "jsonrpc": "2.0",
                            "id": None,
                            "error": {"code": -32600, "message": f"Invalid Request: {e}"},
                        },
                    )
                return await self._route_jsonrpc(body)
        else:
            @self.app.post("/mcp")
            async def handle_mcp_request(request: Request):  # type: ignore
                try:
                    body = await request.json()
                except Exception:
                    return JSONResponse(
                        status_code=400,
                        content={
                            "jsonrpc": "2.0",
                            "id": None,
                            "error": {"code": -32600, "message": "Invalid Request"},
                        },
                    )
                return await self._route_jsonrpc(body)
        
        @self.app.get("/health")
        async def health():  # type: ignore
            return {"status": "healthy", "server": self.server_name, "version": self.version}
        
        # Add specific MCP endpoints for tool discovery and calls
        @self.app.get("/mcp/tools/list")
        async def list_tools():  # type: ignore
            """List all available MCP tools."""
            tools_data = []
            for tool in self.tools.values():
                data = {
                    "name": tool.name,
                    "description": tool.description,
                    "inputSchema": tool.input_schema,
                }
                if tool.output_schema:
                    data["outputSchema"] = tool.output_schema
                tools_data.append(data)
            return {"tools": tools_data, "count": len(tools_data)}
        
        @self.app.post("/mcp/tools/call")
        async def call_tool(request: Request):  # type: ignore
            """Call a specific MCP tool."""
            try:
                body = await request.json()
                tool_name = body.get("name")
                arguments = body.get("arguments", {})
                
                if not tool_name:
                    return JSONResponse(
                        status_code=400,
                        content={"error": "Missing tool name"}
                    )
                
                tool = self.tools.get(tool_name)
                if not tool:
                    return JSONResponse(
                        status_code=404,
                        content={"error": f"Tool not found: {tool_name}"}
                    )
                
                # Validate input
                try:
                    validated_args = self._validate_input(arguments, tool.input_schema)
                except Exception as e:
                    return JSONResponse(
                        status_code=400,
                        content={"error": f"Invalid arguments: {str(e)}"}
                    )
                
                # Call the tool
                if tool.handler:
                    try:
                        if asyncio.iscoroutinefunction(tool.handler):
                            result = await tool.handler(validated_args)
                        else:
                            result = tool.handler(validated_args)
                        return {"result": result, "tool": tool_name}
                    except Exception as e:
                        return JSONResponse(
                            status_code=500,
                            content={"error": f"Tool execution failed: {str(e)}"}
                        )
                else:
                    return JSONResponse(
                        status_code=500,
                        content={"error": f"Tool {tool_name} has no handler"}
                    )
                    
            except Exception as e:
                return JSONResponse(
                    status_code=400,
                    content={"error": f"Invalid request: {str(e)}"}
                )
    
    async def _route_jsonrpc(self, body: Dict[str, Any]):
        self.logger.info(f"[MCP] Received {body.get('method')} request")
        if not self._validate_jsonrpc_request(body):
            return JSONResponse(
                status_code=400,
                content={
                    "jsonrpc": "2.0",
                    "id": body.get("id"),
                    "error": {"code": -32600, "message": "Invalid Request"},
                },
            )
        method = body.get("method")
        params = body.get("params", {})
        request_id = body.get("id")
        if method == "tools/list":
            result = await self._handle_list_tools(request_id)
            return JSONResponse(content=result)
        elif method == "tools/call":
            result = await self._handle_call_tool(request_id, params)
            return JSONResponse(content=result)
        else:
            return JSONResponse(
                status_code=400,
                content={
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"},
                },
            )
    
    def _validate_jsonrpc_request(self, body: Dict[str, Any]) -> bool:
        """Validate JSON-RPC request format."""
        required_fields = ["jsonrpc", "id", "method"]
        return all(field in body for field in required_fields) and body.get("jsonrpc") == "2.0"
    
    async def _handle_list_tools(self, request_id: str) -> Dict[str, Any]:
        """Handle tools/list request."""
        tools_data = []
        for tool in self.tools.values():
            data = {
                "name": tool.name,
                "description": tool.description,
                "inputSchema": tool.input_schema,
            }
            if tool.output_schema:
                data["outputSchema"] = tool.output_schema
            tools_data.append(data)
        
        return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": tools_data}}
    
    async def _handle_call_tool(self, request_id: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle tools/call request."""
        tool_name = params.get("name")
        arguments = params.get("arguments", {})
        
        if not tool_name:
            return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32602, "message": "Missing tool name"}}
        
        tool = self.tools.get(tool_name)
        if not tool:
            return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": f"Tool not found: {tool_name}"}}
        
        validation_result = self._validate_input(arguments, tool.input_schema)
        if not validation_result["valid"]:
            return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32602, "message": f"Invalid arguments: {validation_result['errors']}"}}
        
        try:
            if tool.handler:
                if asyncio.iscoroutinefunction(tool.handler):
                    result = await tool.handler(arguments)
                else:
                    result = tool.handler(arguments)
                
                # Optional output validation if schema exists
                if tool.output_schema and JSONSCHEMA_AVAILABLE:
                    try:
                        jsonschema.validate(instance={"content": result}, schema=tool.output_schema)
                    except JSONSchemaValidationError as ve:
                        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32602, "message": f"Output schema validation failed: {ve.message}"}}
                
                return {"jsonrpc": "2.0", "id": request_id, "result": {"content": result}}
            else:
                return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32603, "message": f"Tool '{tool_name}' has no handler"}}
        except Exception as e:
            self.logger.error(f"[MCP] Tool '{tool_name}' error: {e}")
            return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32603, "message": f"Tool execution error: {e}"}}
    
    def _validate_input(self, arguments: Dict[str, Any], schema: Dict[str, Any]) -> Dict[str, Any]:
        """Validate input arguments against schema."""
        # Prefer jsonschema if available
        if JSONSCHEMA_AVAILABLE and schema:
            try:
                jsonschema.validate(instance=arguments, schema=schema)
                return {"valid": True, "errors": []}
            except JSONSchemaValidationError as ve:
                return {"valid": False, "errors": [ve.message]}
        
        # Fallback basic schema validation
        errors: List[str] = []
        if "properties" in schema:
            required = schema.get("required", [])
            for field in required:
                if field not in arguments:
                    errors.append(f"Missing required field: {field}")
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
        
        return {"valid": len(errors) == 0, "errors": errors}
    
    def register_tool(self, name: str, description: str, input_schema: Dict[str, Any], output_schema: Optional[Dict[str, Any]] = None, handler: Optional[Callable] = None):
        """
        Register a tool with the MCP server.
        """
        tool = MCPTool(name=name, description=description, input_schema=input_schema, output_schema=output_schema, handler=handler)
        self.tools[name] = tool
        self.logger.info(f"[MCP] Registered tool: {name}")
    
    def register_px4_tool(self):
        """Register px4_query tool that proxies to external px4-agent via HTTP (/tool)."""
        try:
            agent_url = os.getenv("PX4_AGENT_URL", "http://px4-agent:8080")

            async def px4_handler(args: Dict[str, Any]) -> str:
                query = args.get("query", "")
                context = args.get("context", {})
                if not query:
                    return "Empty query"
                payload = {
                    "tool": "px4_query",
                    "query": query,
                    "context": context or {}
                }
                timeout = aiohttp.ClientTimeout(total=30)
                async with aiohttp.ClientSession(timeout=timeout) as session:
                    async with session.post(f"{agent_url}/tool", json=payload) as resp:
                        data = await resp.json()
                        if resp.status != 200 or not data.get("success"):
                            err = data.get("error") if isinstance(data, dict) else None
                            raise RuntimeError(f"px4-agent error: HTTP {resp.status} {err}")
                        return data.get("data", {}).get("response", "")

            input_schema = {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "PX4 technical question"},
                    "context": {"type": "object", "description": "Flight data context", "optional": True},
                },
                "required": ["query"],
            }
            output_schema = {
                "type": "object",
                "properties": {"content": {"type": "string"}},
                "required": ["content"],
            }
            self.register_tool(
                "px4_query",
                "Query PX4 firmware and implementation details",
                input_schema,
                output_schema,
                px4_handler,
            )
            self.logger.info("PX4 tool registered to proxy to px4-agent")
        except Exception as e:
            self.logger.warning(f"Failed to register PX4 tool: {e}")
    
    def run(self, host: str = "0.0.0.0", port: int = 8080):
        """Run the MCP server if FastAPI is available."""
        if not FASTAPI_AVAILABLE or not self.app:
            self.logger.warning("FastAPI not available. Cannot start HTTP server.")
            return
        uvicorn.run(self.app, host=host, port=port)
    
    def get_app(self):
        """Get the FastAPI app for integration (None if FastAPI not available)."""
        return self.app 