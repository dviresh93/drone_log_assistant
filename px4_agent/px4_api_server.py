#!/usr/bin/env python3
"""
PX4 API Server
HTTP API wrapper for the PX4 MCP server for easy integration with web-based chatbots.
"""

import asyncio
import json
import logging
import os
from typing import Dict, List, Optional, Any
from pathlib import Path

# FastAPI imports
try:
    from fastapi import FastAPI, HTTPException, BackgroundTasks
    from fastapi.middleware.cors import CORSMiddleware
    from pydantic import BaseModel, Field
    import uvicorn
except ImportError:
    print("FastAPI not found. Install with: pip install fastapi uvicorn")
    exit(1)

# PX4 functionality implementation
class PX4Expert:
    """PX4 expert system implementation."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        # Initialize the enhanced chatbot
        try:
            self.logger.info("Initializing Enhanced PX4 ChatBot...")
            self.logger.info(f"Working directory: {os.getcwd()}")
            self.logger.info(f"PX4 path: ./PX4_firmware exists: {os.path.exists('./PX4_firmware')}")
            self.logger.info(f"DB path: ./px4_embeddings exists: {os.path.exists('./px4_embeddings')}")
            
            from px4_chatbot import EnhancedPX4ChatBot
            self.chatbot = EnhancedPX4ChatBot(
                px4_path="./PX4_firmware",
                db_path="./px4_embeddings", 
                enable_evaluation=False,  # Disable for faster responses
                use_mcp=False  # Don't use MCP within MCP server
            )
            self.logger.info("Enhanced PX4 ChatBot initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize Enhanced PX4 ChatBot: {e}")
            import traceback
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            self.chatbot = None
    
    async def query_px4(self, query: str, include_evaluation: bool = False) -> str:
        """Process a PX4 query."""
        # Use the enhanced chatbot - no fallbacks to expose real issues
        if not self.chatbot:
            raise RuntimeError("Enhanced PX4 ChatBot failed to initialize - check logs for details")
        
        self.logger.info(f"Using Enhanced PX4 ChatBot for query: {query}")
        response, context = self.chatbot.generate_response(query, show_evaluation=include_evaluation)
        self.logger.info(f"Enhanced ChatBot response length: {len(response)}")
        
        # Log the response for debugging
        self.logger.debug(f"Enhanced ChatBot response: {response}")
        
        return response
                
    async def query_px4_with_confidence(self, query: str) -> dict:
        """Process a PX4 query with confidence assessment."""
        try:
            # Get the base response
            response_text = await self.query_px4(query, include_evaluation=False)
            
            # Assess confidence based on response characteristics
            confidence = self._assess_confidence(query, response_text)
            
            # Identify knowledge gaps and suggest experts
            knowledge_gaps, suggested_experts = self._identify_gaps_and_suggestions(query, response_text)
            
            # Create reasoning for the confidence assessment
            reasoning = self._generate_confidence_reasoning(query, response_text, confidence)
            
            return {
                "answer": response_text,
                "overall_confidence": confidence,
                "knowledge_gaps": knowledge_gaps,
                "suggested_experts": suggested_experts,
                "reasoning": reasoning,
                "expert_name": "px4_expert"
            }
            
        except Exception as e:
            self.logger.error(f"Error in query_px4_with_confidence: {e}")
            return {
                "answer": f"Error processing query: {str(e)}",
                "overall_confidence": 0.0,
                "knowledge_gaps": ["Query processing failed"],
                "suggested_experts": [],
                "reasoning": f"Error occurred: {str(e)}",
                "expert_name": "px4_expert"
            }
    
    def _assess_confidence(self, query: str, response: str) -> float:
        """Assess confidence based on query and response characteristics."""
        confidence = 0.7  # Base confidence
        
        # Boost confidence for technical PX4 queries
        technical_terms = ["nav_state", "parameter", "flight_mode", "autopilot", "firmware", "px4"]
        if any(term in query.lower() for term in technical_terms):
            confidence += 0.2
        
        # Boost confidence for longer, detailed responses
        if len(response) > 500:
            confidence += 0.1
        
        # Reduce confidence for short or generic responses
        if len(response) < 100:
            confidence -= 0.2
        
        # Reduce confidence if response contains uncertainty indicators
        uncertainty_indicators = ["i don't know", "not sure", "unclear", "uncertain", "might be"]
        if any(indicator in response.lower() for indicator in uncertainty_indicators):
            confidence -= 0.3
        
        return min(max(confidence, 0.0), 1.0)  # Clamp between 0.0 and 1.0
    
    def _identify_gaps_and_suggestions(self, query: str, response: str) -> tuple:
        """Identify knowledge gaps and suggest other experts."""
        knowledge_gaps = []
        suggested_experts = []
        
        # Check for flight-specific queries that might need log_expert
        flight_terms = ["flight", "log", "data", "timestamp", "what happened", "when"]
        if any(term in query.lower() for term in flight_terms):
            knowledge_gaps.append("Flight-specific data analysis might provide more context")
            suggested_experts.append("log_expert")
        
        # Check for hardware-specific queries
        hardware_terms = ["hardware", "sensor", "calibration", "physical", "component"]
        if any(term in query.lower() for term in hardware_terms):
            knowledge_gaps.append("Hardware-specific information might be limited")
            suggested_experts.append("hardware_expert")
        
        # Check for very specific or ambiguous queries
        if len(query.split()) < 3:
            knowledge_gaps.append("Query is very brief - more context might help")
        
        return knowledge_gaps, suggested_experts
    
    def _generate_confidence_reasoning(self, query: str, response: str, confidence: float) -> str:
        """Generate reasoning for the confidence assessment."""
        reasoning_parts = []
        
        if confidence >= 0.8:
            reasoning_parts.append("High confidence in PX4 technical knowledge")
        elif confidence >= 0.6:
            reasoning_parts.append("Moderate confidence with some limitations")
        else:
            reasoning_parts.append("Low confidence - query may need additional context")
        
        if len(response) > 500:
            reasoning_parts.append("Detailed response provided")
        elif len(response) < 100:
            reasoning_parts.append("Brief response - may need more detail")
        
        return "; ".join(reasoning_parts)
                
    


class SimpleToolResult:
    """Simple tool result wrapper."""
    def __init__(self, text: str):
        self.content = [{"text": text}]

class SimpleTool:
    """Simple tool wrapper."""
    def __init__(self, name: str, description: str = ""):
        self.name = name
        self.description = description
        self.inputSchema = {}

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Pydantic models for API
class QueryRequest(BaseModel):
    query: str = Field(..., description="The PX4-related question to process")
    include_evaluation: bool = Field(False, description="Whether to include response evaluation")
    max_context_chunks: int = Field(8, description="Maximum number of context chunks to return")

class QueryResponse(BaseModel):
    response: str
    success: bool
    processing_time: float
    query_category: Optional[str] = None
    confidence_score: Optional[float] = None
    context_chunks: Optional[List[Dict]] = None

class CodeSearchRequest(BaseModel):
    query: str = Field(..., description="Search query for PX4 code")
    max_results: int = Field(8, description="Maximum number of results")

class CodeSearchResponse(BaseModel):
    results: List[Dict]
    success: bool
    total_results: int

class FlightModesRequest(BaseModel):
    vehicle_type: str = Field("multicopter", description="Type of vehicle (multicopter, fixed_wing, vtol)")

class FlightModesResponse(BaseModel):
    modes: List[str]
    vehicle_type: str
    success: bool

class DomainKnowledgeRequest(BaseModel):
    topic: str = Field(..., description="The topic to get knowledge for")

class DomainKnowledgeResponse(BaseModel):
    knowledge: str
    topic: str
    success: bool

class QuestionCategorizeRequest(BaseModel):
    question: str = Field(..., description="The question to categorize")

class QuestionCategorizeResponse(BaseModel):
    category: str
    question: str
    success: bool

class CommonIssuesRequest(BaseModel):
    category: str = Field("all", description="Issue category (calibration, flight_issues, etc.)")

class CommonIssuesResponse(BaseModel):
    issues: List[str]
    category: str
    success: bool

class SensorCalibrationRequest(BaseModel):
    sensor_type: str = Field("all", description="Type of sensor (accelerometer, gyroscope, magnetometer, etc.)")

class SensorCalibrationResponse(BaseModel):
    calibration_info: str
    sensor_type: str
    success: bool

class FlightModeInfoRequest(BaseModel):
    mode_name: str = Field("all", description="Specific flight mode name")
    vehicle_type: str = Field("multicopter", description="Vehicle type (multicopter, fixed_wing, vtol)")

class FlightModeInfoResponse(BaseModel):
    info: str
    mode_name: str
    vehicle_type: str
    success: bool

class HealthResponse(BaseModel):
    status: str
    server_connected: bool
    available_tools: List[str]
    uptime: float

class PX4APIServer:
    """HTTP API server for PX4 MCP functionality."""
    
    def __init__(self):
        self.app = FastAPI(
            title="PX4 Assistant API",
            description="HTTP API for PX4 autopilot expertise and code search",
            version="1.0.0",
            docs_url="/docs",
            redoc_url="/redoc"
        )
        
        # Add CORS middleware
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],  # Configure appropriately for production
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        
        # Initialize PX4 expert
        self.px4_expert = PX4Expert()
        self.connected = True
        self.start_time = None
        
        # Setup logging
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        
        # Register routes
        self._register_routes()
    
    def _register_routes(self):
        """Register API routes."""
        
        @self.app.on_event("startup")
        async def startup_event():
            """Initialize PX4 expert on startup."""
            try:
                self.start_time = asyncio.get_event_loop().time()
                self.logger.info("✅ PX4 Expert initialized")
            except Exception as e:
                self.logger.error(f"❌ Failed to initialize PX4 Expert: {e}")
                self.connected = False
        
        @self.app.get("/", response_model=Dict[str, str])
        async def root():
            """Root endpoint."""
            return {
                "message": "PX4 Assistant API",
                "version": "1.0.0",
                "docs": "/docs",
                "health": "/health"
            }
        
        @self.app.get("/health", response_model=HealthResponse)
        async def health_check():
            """Health check endpoint."""
            available_tools = ["px4_query", "px4_code_search", "px4_flight_modes", "px4_domain_knowledge", "px4_question_categorize", "px4_common_issues"]
            
            uptime = 0
            if self.start_time:
                uptime = asyncio.get_event_loop().time() - self.start_time
            
            return HealthResponse(
                status="healthy" if self.connected else "unhealthy",
                server_connected=self.connected,
                available_tools=available_tools,
                uptime=uptime
            )
        
        @self.app.post("/px4/query", response_model=QueryResponse)
        async def query_px4(request: QueryRequest):
            """Process a PX4 query."""
            if not self.connected:
                raise HTTPException(status_code=503, detail="PX4 Expert not connected")
            
            try:
                start_time = asyncio.get_event_loop().time()
                
                # Call PX4 expert
                response_text = await self.px4_expert.query_px4(
                    request.query,
                    request.include_evaluation
                )
                
                processing_time = asyncio.get_event_loop().time() - start_time
                
                # Get query category
                query_category = await self.px4_expert.categorize_question(request.query)
                
                return QueryResponse(
                    response=response_text,
                    success=True,
                    processing_time=processing_time,
                    query_category=query_category,
                    confidence_score=0.8,
                    context_chunks=[]
                )
                
            except Exception as e:
                self.logger.error(f"Error processing query: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/px4/code-search", response_model=CodeSearchResponse)
        async def search_px4_code(request: CodeSearchRequest):
            """Search PX4 codebase."""
            if not self.connected:
                raise HTTPException(status_code=503, detail="PX4 MCP server not connected")
            
            try:
                result = await self.px4_client.call_tool("px4_code_search", {
                    "query": request.query,
                    "max_results": request.max_results
                })
                
                # Parse results from response
                results = []
                if result.content:
                    response_text = result.content[0].text
                    # Simple parsing - in a real implementation, you'd want structured results
                    results = [{"content": response_text, "query": request.query}]
                
                return CodeSearchResponse(
                    results=results,
                    success=True,
                    total_results=len(results)
                )
                
            except Exception as e:
                self.logger.error(f"Error searching code: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/px4/flight-modes", response_model=FlightModesResponse)
        async def get_flight_modes(request: FlightModesRequest):
            """Get available flight modes."""
            if not self.connected:
                raise HTTPException(status_code=503, detail="PX4 MCP server not connected")
            
            try:
                result = await self.px4_client.call_tool("px4_flight_modes", {
                    "vehicle_type": request.vehicle_type
                })
                
                response_text = ""
                if result.content:
                    response_text = result.content[0].text
                
                # Parse flight modes from response (simplified)
                modes = []
                if response_text:
                    # Extract modes from response text
                    lines = response_text.split('\n')
                    for line in lines:
                        if line.strip().startswith('-') or line.strip().startswith('•'):
                            mode = line.strip().lstrip('- ').lstrip('• ').strip()
                            if mode:
                                modes.append(mode)
                
                return FlightModesResponse(
                    modes=modes,
                    vehicle_type=request.vehicle_type,
                    success=True
                )
                
            except Exception as e:
                self.logger.error(f"Error getting flight modes: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/px4/domain-knowledge", response_model=DomainKnowledgeResponse)
        async def get_domain_knowledge(request: DomainKnowledgeRequest):
            """Get PX4 domain knowledge."""
            if not self.connected:
                raise HTTPException(status_code=503, detail="PX4 MCP server not connected")
            
            try:
                result = await self.px4_client.call_tool("px4_domain_knowledge", {
                    "topic": request.topic
                })
                
                knowledge = ""
                if result.content:
                    knowledge = result.content[0].text
                
                return DomainKnowledgeResponse(
                    knowledge=knowledge,
                    topic=request.topic,
                    success=True
                )
                
            except Exception as e:
                self.logger.error(f"Error getting domain knowledge: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/px4/categorize", response_model=QuestionCategorizeResponse)
        async def categorize_question(request: QuestionCategorizeRequest):
            """Categorize a PX4 question."""
            if not self.connected:
                raise HTTPException(status_code=503, detail="PX4 MCP server not connected")
            
            try:
                result = await self.px4_client.call_tool("px4_question_categorize", {
                    "question": request.question
                })
                
                category = "general"
                if result.content:
                    response_text = result.content[0].text
                    # Extract category from response
                    if "Category:" in response_text:
                        category = response_text.split("Category:")[1].split("\n")[0].strip()
                
                return QuestionCategorizeResponse(
                    category=category,
                    question=request.question,
                    success=True
                )
                
            except Exception as e:
                self.logger.error(f"Error categorizing question: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/px4/common-issues", response_model=CommonIssuesResponse)
        async def get_common_issues(request: CommonIssuesRequest):
            """Get common PX4 issues."""
            if not self.connected:
                raise HTTPException(status_code=503, detail="PX4 MCP server not connected")
            
            try:
                result = await self.px4_client.call_tool("px4_common_issues", {
                    "category": request.category
                })
                
                issues = []
                if result.content:
                    response_text = result.content[0].text
                    # Parse issues from response
                    lines = response_text.split('\n')
                    for line in lines:
                        if line.strip().startswith('-') or line.strip().startswith('•'):
                            issue = line.strip().lstrip('- ').lstrip('• ').strip()
                            if issue:
                                issues.append(issue)
                
                return CommonIssuesResponse(
                    issues=issues,
                    category=request.category,
                    success=True
                )
                
            except Exception as e:
                self.logger.error(f"Error getting common issues: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/px4/sensor-calibration", response_model=SensorCalibrationResponse)
        async def get_sensor_calibration(request: SensorCalibrationRequest):
            """Get sensor calibration information."""
            if not self.connected:
                raise HTTPException(status_code=503, detail="PX4 MCP server not connected")
            
            try:
                result = await self.px4_client.call_tool("px4_sensor_calibration", {
                    "sensor_type": request.sensor_type
                })
                
                calibration_info = ""
                if result.content:
                    calibration_info = result.content[0].text
                
                return SensorCalibrationResponse(
                    calibration_info=calibration_info,
                    sensor_type=request.sensor_type,
                    success=True
                )
                
            except Exception as e:
                self.logger.error(f"Error getting sensor calibration: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/px4/flight-mode-info", response_model=FlightModeInfoResponse)
        async def get_flight_mode_info(request: FlightModeInfoRequest):
            """Get detailed flight mode information."""
            if not self.connected:
                raise HTTPException(status_code=503, detail="PX4 MCP server not connected")
            
            try:
                result = await self.px4_client.call_tool("px4_flight_modes_info", {
                    "mode_name": request.mode_name,
                    "vehicle_type": request.vehicle_type
                })
                
                info = ""
                if result.content:
                    info = result.content[0].text
                
                return FlightModeInfoResponse(
                    info=info,
                    mode_name=request.mode_name,
                    vehicle_type=request.vehicle_type,
                    success=True
                )
                
            except Exception as e:
                self.logger.error(f"Error getting flight mode info: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/px4/tools")
        async def list_tools():
            """List available PX4 tools."""
            if not self.connected:
                raise HTTPException(status_code=503, detail="PX4 Expert not connected")
            
            try:
                tools = [
                    {"name": "px4_query", "description": "Query PX4 knowledge", "inputSchema": {}},
                    {"name": "px4_code_search", "description": "Search PX4 codebase", "inputSchema": {}},
                    {"name": "px4_flight_modes", "description": "Get flight modes", "inputSchema": {}},
                    {"name": "px4_domain_knowledge", "description": "Get PX4 domain knowledge", "inputSchema": {}},
                    {"name": "px4_question_categorize", "description": "Categorize questions", "inputSchema": {}},
                    {"name": "px4_common_issues", "description": "Get common issues", "inputSchema": {}}
                ]
                return {
                    "tools": tools,
                    "success": True
                }
                
            except Exception as e:
                self.logger.error(f"Error listing tools: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/tools")
        async def list_tools_mcp():
            """List available tools for MCP compatibility."""
            if not self.connected:
                raise HTTPException(status_code=503, detail="PX4 Expert not connected")
            
            try:
                tools = [
                    {"name": "px4_query", "description": "Query PX4 knowledge", "inputSchema": {}},
                    {"name": "px4_code_search", "description": "Search PX4 codebase", "inputSchema": {}},
                    {"name": "px4_flight_modes", "description": "Get flight modes", "inputSchema": {}},
                    {"name": "px4_domain_knowledge", "description": "Get PX4 domain knowledge", "inputSchema": {}},
                    {"name": "px4_question_categorize", "description": "Categorize questions", "inputSchema": {}},
                    {"name": "px4_common_issues", "description": "Get common issues", "inputSchema": {}}
                ]
                return tools
                
            except Exception as e:
                self.logger.error(f"Error listing tools: {e}")
                return []
        
        @self.app.post("/mcp")
        async def mcp_endpoint(request: Dict):
            """MCP protocol endpoint for tool discovery and calling."""
            if not self.connected:
                raise HTTPException(status_code=503, detail="PX4 Expert not connected")
            
            try:
                # Parse JSON-RPC request
                jsonrpc = request.get("jsonrpc", "2.0")
                request_id = request.get("id")
                method = request.get("method")
                params = request.get("params", {})
                
                if jsonrpc != "2.0":
                    return {
                        "jsonrpc": "2.0",
                        "id": request_id,
                        "error": {"code": -32600, "message": "Invalid Request"}
                    }
                
                if method == "tools/list":
                    # Return available tools
                    tools = [
                        {
                            "name": "px4_query",
                            "description": "Query the PX4 codebase to answer any PX4-related question with comprehensive explanations and code references",
                            "inputSchema": {
                                "type": "object",
                                "properties": {
                                    "query": {"type": "string", "description": "The PX4-related question to answer"}
                                },
                                "required": ["query"]
                            }
                        }
                    ]
                    
                    return {
                        "jsonrpc": "2.0",
                        "id": request_id,
                        "result": {"tools": tools}
                    }
                
                elif method == "tools/call":
                    # Handle tool call
                    tool_name = params.get("name")
                    arguments = params.get("arguments", {})
                    
                    if not tool_name:
                        return {
                            "jsonrpc": "2.0",
                            "id": request_id,
                            "error": {"code": -32602, "message": "Invalid params: tool name required"}
                        }
                    
                    # Call the PX4 query method
                    try:
                        if tool_name == "px4_query":
                            # Use the new confidence-based method
                            confidence_response = await self.px4_expert.query_px4_with_confidence(
                                arguments.get("query", "")
                            )
                            
                            # Return the confidence response as JSON
                            return {
                                "jsonrpc": "2.0",
                                "id": request_id,
                                "result": {
                                    "content": json.dumps(confidence_response)
                                }
                            }
                        else:
                            return {
                                "jsonrpc": "2.0",
                                "id": request_id,
                                "error": {"code": -32601, "message": f"Method not found: {tool_name}"}
                            }
                        
                    except Exception as e:
                        return {
                            "jsonrpc": "2.0",
                            "id": request_id,
                            "error": {"code": -32603, "message": f"Internal error: {str(e)}"}
                        }
                
                else:
                    return {
                        "jsonrpc": "2.0",
                        "id": request_id,
                        "error": {"code": -32601, "message": f"Method not found: {method}"}
                    }
                
            except Exception as e:
                self.logger.error(f"Error in MCP endpoint: {e}")
                return {
                    "jsonrpc": "2.0",
                    "id": request_id if 'request_id' in locals() else None,
                    "error": {"code": -32603, "message": f"Internal error: {str(e)}"}
                }
        
        @self.app.post("/tool")
        async def call_tool(request: Dict):
            """Generic tool calling endpoint for MCP compatibility."""
            if not self.connected:
                raise HTTPException(status_code=503, detail="PX4 Expert not connected")
            
            try:
                tool_name = request.get("tool")
                query = request.get("query", "")
                context = request.get("context", {})
                
                if not tool_name:
                    raise HTTPException(status_code=400, detail="Tool name is required")
                
                # Call the PX4 query method
                response_text = await self.px4_expert.query_px4(query, False)
                
                return {
                    "success": True,
                    "data": {
                        "response": response_text,
                        "tool": tool_name,
                        "metadata": {}
                    }
                }
                
            except Exception as e:
                self.logger.error(f"Error calling tool: {e}")
                return {
                    "success": False,
                    "error": str(e)
                }

def main():
    """Start the PX4 API server."""
    # Create server
    server = PX4APIServer()
    
    # Get port from environment or default to 8080
    port = int(os.getenv("MCP_SERVER_PORT", "8080"))
    
    # Run server
    uvicorn.run(
        server.app,
        host="0.0.0.0",
        port=port,
        log_level="info"
    )

if __name__ == "__main__":
    main() 