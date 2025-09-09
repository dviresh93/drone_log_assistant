"""
Log Expert MCP Server

Main MCP server that integrates all components for dynamic flight data analysis.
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

# Add backend to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from schema_introspector import BaseModuleSchemaIntrospector
from semantic_store import FlightDataSemanticStore
from query_processor import HybridQueryProcessor

# Import BaseLogParserModule for type hints
try:
    from modules.base_module_class import BaseLogParserModule
except ImportError:
    BaseLogParserModule = Any  # Fallback for type hints

class SemanticLogMCPServer:
    """Log Expert MCP server with hybrid semantic approach"""
    
    def __init__(self):
        # Initialize logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
        
        # Initialize components
        self.logger.info("[LOG_MCP_SERVER] Initializing components...")
        
        self.schema_introspector = BaseModuleSchemaIntrospector()
        self.semantic_store = FlightDataSemanticStore(self.schema_introspector)
        self.query_processor = HybridQueryProcessor(
            self.schema_introspector, 
            self.semantic_store
        )
        
        # Session management
        self.sessions = {}
        
        self.logger.info("[LOG_MCP_SERVER] Initialization complete")
    
    async def handle_session_data(self, session_id: str, module: BaseLogParserModule) -> bool:
        """
        Called when new flight data is processed
        
        Args:
            session_id: Unique session identifier
            module: BaseLogParserModule instance with flight data
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Store module in query processor
            self.query_processor.store_module_for_session(session_id, module)
            
            # Embed module attributes for semantic search
            success = self.semantic_store.embed_module_attributes(module, session_id)
            
            if success:
                self.sessions[session_id] = {
                    "created_at": datetime.now(),
                    "module_embedded": True
                }
                self.logger.info(f"[LOG_MCP_SERVER] Embedded data for session {session_id}")
            else:
                self.logger.error(f"[LOG_MCP_SERVER] Failed to embed data for session {session_id}")
            
            return success
            
        except Exception as e:
            self.logger.error(f"[LOG_MCP_SERVER] Failed to handle session data: {e}")
            return False
    
    async def log_query_tool(self, query: str, session_id: str) -> Dict[str, Any]:
        """
        Main MCP tool for log queries
        
        Args:
            query: User's natural language query
            session_id: Session ID for flight data
            
        Returns:
            {
                "success": True,
                "data": {
                    "answer": "Response text",
                    "overall_confidence": 0.85,
                    "reasoning": "Explanation",
                    "data_sources": ["hover_ts"],
                    "method_used": "semantic_search",
                    "knowledge_gaps": [],
                    "suggested_experts": []
                }
            }
        """
        try:
            self.logger.info(f"[LOG_MCP_SERVER] Processing query: '{query}' for session {session_id}")
            
            # Process the query
            result = await self.query_processor.process_query(query, session_id)
            
            return {
                "success": True,
                "data": result
            }
            
        except Exception as e:
            self.logger.error(f"[LOG_MCP_SERVER] Query processing failed: {e}")
            self.logger.error(traceback.format_exc())
            
            return {
                "success": False,
                "error": str(e),
                "data": {
                    "answer": f"Error processing query: {str(e)}",
                    "overall_confidence": 0.0,
                    "reasoning": "Query processing failed",
                    "method_used": "error",
                    "data_sources": [],
                    "knowledge_gaps": [str(e)],
                    "suggested_experts": ["PX4 Expert"]
                }
            }
    
    async def get_session_info_tool(self, session_id: str) -> Dict[str, Any]:
        """
        Get information about a session
        
        Args:
            session_id: Session ID
            
        Returns:
            Session information
        """
        try:
            if session_id not in self.sessions:
                return {
                    "success": False,
                    "error": f"Session {session_id} not found"
                }
            
            session_data = self.semantic_store.get_session_data(session_id)
            stats = self.semantic_store.get_stats()
            
            return {
                "success": True,
                "data": {
                    "session_id": session_id,
                    "created_at": self.sessions[session_id]["created_at"].isoformat(),
                    "attributes_count": len(session_data),
                    "has_data": len(session_data) > 0,
                    "available_attributes": list(session_data.keys()),
                    "store_stats": stats
                }
            }
            
        except Exception as e:
            self.logger.error(f"[LOG_MCP_SERVER] Error getting session info: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def list_sessions_tool(self) -> Dict[str, Any]:
        """
        List all available sessions
        
        Returns:
            List of session information
        """
        try:
            sessions_info = []
            
            for session_id, session_data in self.sessions.items():
                session_attrs = self.semantic_store.get_session_data(session_id)
                sessions_info.append({
                    "session_id": session_id,
                    "created_at": session_data["created_at"].isoformat(),
                    "attributes_count": len(session_attrs),
                    "has_data": len(session_attrs) > 0
                })
            
            return {
                "success": True,
                "data": {
                    "sessions": sessions_info,
                    "total_sessions": len(sessions_info)
                }
            }
            
        except Exception as e:
            self.logger.error(f"[LOG_MCP_SERVER] Error listing sessions: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def clear_session_tool(self, session_id: str) -> Dict[str, Any]:
        """
        Clear a session and its data
        
        Args:
            session_id: Session ID to clear
            
        Returns:
            Success status
        """
        try:
            # Remove from semantic store
            self.semantic_store.remove_session(session_id)
            
            # Remove from sessions
            if session_id in self.sessions:
                del self.sessions[session_id]
            
            # Remove from query processor
            if hasattr(self.query_processor, 'session_modules'):
                if session_id in self.query_processor.session_modules:
                    del self.query_processor.session_modules[session_id]
            
            self.logger.info(f"[LOG_MCP_SERVER] Cleared session {session_id}")
            
            return {
                "success": True,
                "data": {
                    "message": f"Session {session_id} cleared successfully"
                }
            }
            
        except Exception as e:
            self.logger.error(f"[LOG_MCP_SERVER] Error clearing session: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_stats_tool(self) -> Dict[str, Any]:
        """
        Get server statistics
        
        Returns:
            Server statistics
        """
        try:
            semantic_stats = self.semantic_store.get_stats()
            
            return {
                "success": True,
                "data": {
                    "semantic_store": semantic_stats,
                    "sessions_count": len(self.sessions),
                    "server_started": True,
                    "components_loaded": {
                        "schema_introspector": self.schema_introspector is not None,
                        "semantic_store": self.semantic_store is not None,
                        "query_processor": self.query_processor is not None
                    }
                }
            }
            
        except Exception as e:
            self.logger.error(f"[LOG_MCP_SERVER] Error getting stats: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    # MCP Protocol Implementation
    async def handle_mcp_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle incoming MCP requests
        
        Args:
            request: MCP request dictionary
            
        Returns:
            MCP response
        """
        try:
            tool_name = request.get("name")
            arguments = request.get("arguments", {})
            
            self.logger.info(f"[LOG_MCP_SERVER] Handling MCP request: {tool_name}")
            
            if tool_name == "log_query":
                result = await self.log_query_tool(
                    arguments.get("query", ""),
                    arguments.get("session_id", "")
                )
            elif tool_name == "get_session_info":
                result = await self.get_session_info_tool(
                    arguments.get("session_id", "")
                )
            elif tool_name == "list_sessions":
                result = await self.list_sessions_tool()
            elif tool_name == "clear_session":
                result = await self.clear_session_tool(
                    arguments.get("session_id", "")
                )
            elif tool_name == "get_stats":
                result = await self.get_stats_tool()
            else:
                result = {
                    "success": False,
                    "error": f"Unknown tool: {tool_name}"
                }
            
            return {
                "content": [{"type": "text", "text": json.dumps(result)}]
            }
            
        except Exception as e:
            self.logger.error(f"[LOG_MCP_SERVER] Error handling MCP request: {e}")
            return {
                "content": [{"type": "text", "text": json.dumps({
                    "success": False,
                    "error": f"Internal server error: {str(e)}"
                })}]
            }

# MCP Tool Definitions
MCP_TOOLS = {
    "log_query": {
        "description": "Query flight data using semantic search and dynamic attribute discovery",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Natural language query about flight data"},
                "session_id": {"type": "string", "description": "Session ID for flight data"}
            },
            "required": ["query", "session_id"]
        }
    },
    "get_session_info": {
        "description": "Get information about a specific session",
        "inputSchema": {
            "type": "object",
            "properties": {
                "session_id": {"type": "string", "description": "Session ID to get info for"}
            },
            "required": ["session_id"]
        }
    },
    "list_sessions": {
        "description": "List all available sessions",
        "inputSchema": {
            "type": "object",
            "properties": {}
        }
    },
    "clear_session": {
        "description": "Clear a session and its data",
        "inputSchema": {
            "type": "object",
            "properties": {
                "session_id": {"type": "string", "description": "Session ID to clear"}
            },
            "required": ["session_id"]
        }
    },
    "get_stats": {
        "description": "Get server statistics and health information",
        "inputSchema": {
            "type": "object",
            "properties": {}
        }
    }
}

# Server instance
server = SemanticLogMCPServer()

# For testing and direct usage
if __name__ == "__main__":
    import asyncio
    
    async def test_server():
        """Test the server functionality"""
        # Test query
        result = await server.log_query_tool(
            "when was the drone hovering?",
            "test_session"
        )
        print("Test result:", json.dumps(result, indent=2))
    
    # Run test
    asyncio.run(test_server()) 