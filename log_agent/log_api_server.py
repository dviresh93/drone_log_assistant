"""
Log Expert HTTP API Server

HTTP API server for Log Expert MCP communication.
Follows the px4_agent pattern for consistency.
"""

import asyncio
import json
import logging
import os
import sys
from typing import Dict, Any, List, Optional
from datetime import datetime
import traceback

# FastAPI imports
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# Add backend to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from log_mcp_server import SemanticLogMCPServer, MCP_TOOLS

# Initialize FastAPI app
app = FastAPI(
    title="Log Expert API Server",
    description="HTTP API server for Log Expert MCP communication",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize server
server = SemanticLogMCPServer()

@app.on_event("startup")
async def startup_event():
    """Initialize server on startup"""
    logger.info("[LOG_API_SERVER] Starting Log Expert API Server...")
    logger.info("[LOG_API_SERVER] Server initialized successfully")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("[LOG_API_SERVER] Shutting down Log Expert API Server...")

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "Log Expert API Server",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Get server stats
        stats = await server.get_stats_tool()
        
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "server_stats": stats.get("data", {}),
            "components": {
                "schema_introspector": server.schema_introspector is not None,
                "semantic_store": server.semantic_store is not None,
                "query_processor": server.query_processor is not None
            }
        }
    except Exception as e:
        logger.error(f"[LOG_API_SERVER] Health check failed: {e}")
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")

@app.get("/tools")
async def list_tools():
    """List available MCP tools"""
    return {
        "tools": MCP_TOOLS,
        "count": len(MCP_TOOLS)
    }

@app.post("/tool")
async def call_tool(request: Request):
    """Call an MCP tool"""
    try:
        # Parse request body
        body = await request.json()
        
        tool_name = body.get("name")
        arguments = body.get("arguments", {})
        
        if not tool_name:
            raise HTTPException(status_code=400, detail="Tool name is required")
        
        logger.info(f"[LOG_API_SERVER] Calling tool: {tool_name}")
        
        # Handle the MCP request
        mcp_request = {
            "name": tool_name,
            "arguments": arguments
        }
        
        response = await server.handle_mcp_request(mcp_request)
        
        # Extract the result from MCP response
        if response.get("content") and len(response["content"]) > 0:
            result_text = response["content"][0].get("text", "{}")
            try:
                result = json.loads(result_text)
                return result
            except json.JSONDecodeError:
                return {"error": "Invalid JSON response", "raw_response": result_text}
        else:
            return {"error": "No response content"}
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[LOG_API_SERVER] Error calling tool: {e}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.post("/embed")
async def embed_session_data(request: Request):
    """Embed session data (called when new flight data is processed)"""
    try:
        body = await request.json()
        
        session_id = body.get("session_id")
        action = body.get("action")
        
        if not session_id:
            raise HTTPException(status_code=400, detail="Session ID is required")
        
        if action != "embed_session_data":
            raise HTTPException(status_code=400, detail="Invalid action")
        
        logger.info(f"[LOG_API_SERVER] Embedding session data for: {session_id}")
        
        # Note: In a real implementation, the module data would be passed here
        # For now, we'll return success (the actual embedding happens when module is stored)
        
        return {
            "success": True,
            "message": f"Session {session_id} ready for embedding",
            "session_id": session_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[LOG_API_SERVER] Error embedding session data: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.post("/session/{session_id}/store")
async def store_session_module(session_id: str, request: Request):
    """Store a module instance for a session"""
    try:
        body = await request.json()
        
        action = body.get("action")
        module_data = body.get("module_data", {})
        
        if action != "store_module":
            raise HTTPException(status_code=400, detail="Invalid action")
        
        logger.info(f"[LOG_API_SERVER] Storing module for session: {session_id}")
        
        # Create a mock module from the serialized data
        mock_module = MockModuleFromData(module_data)
        
        # Store and embed the module
        success = await server.handle_session_data(session_id, mock_module)
        
        return {
            "success": success,
            "session_id": session_id,
            "message": f"Module stored and embedded for session {session_id}"
        }
        
    except Exception as e:
        logger.error(f"[LOG_API_SERVER] Error storing module: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

class MockModuleFromData:
    """Mock module created from serialized data"""
    
    def __init__(self, module_data: Dict[str, Any]):
        # Set attributes from the serialized data
        for attr_name, attr_value in module_data.items():
            setattr(self, attr_name, attr_value)

@app.get("/session/{session_id}")
async def get_session_info(session_id: str):
    """Get information about a specific session"""
    try:
        result = await server.get_session_info_tool(session_id)
        return result
    except Exception as e:
        logger.error(f"[LOG_API_SERVER] Error getting session info: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/sessions")
async def list_sessions():
    """List all available sessions"""
    try:
        result = await server.list_sessions_tool()
        return result
    except Exception as e:
        logger.error(f"[LOG_API_SERVER] Error listing sessions: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.delete("/session/{session_id}")
async def clear_session(session_id: str):
    """Clear a session and its data"""
    try:
        result = await server.clear_session_tool(session_id)
        return result
    except Exception as e:
        logger.error(f"[LOG_API_SERVER] Error clearing session: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/stats")
async def get_stats():
    """Get server statistics"""
    try:
        result = await server.get_stats_tool()
        return result
    except Exception as e:
        logger.error(f"[LOG_API_SERVER] Error getting stats: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code,
            "timestamp": datetime.now().isoformat()
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions"""
    logger.error(f"[LOG_API_SERVER] Unhandled exception: {exc}")
    logger.error(traceback.format_exc())
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc),
            "timestamp": datetime.now().isoformat()
        }
    )

if __name__ == "__main__":
    # Get port from environment or use default
    port = int(os.getenv("LOG_AGENT_PORT", "8080"))
    host = os.getenv("LOG_AGENT_HOST", "0.0.0.0")
    
    logger.info(f"[LOG_API_SERVER] Starting server on {host}:{port}")
    
    # Run the server
    uvicorn.run(
        "log_api_server:app",
        host=host,
        port=port,
        reload=False,
        log_level="info"
    ) 