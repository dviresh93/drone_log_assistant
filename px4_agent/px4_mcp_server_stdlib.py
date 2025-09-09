#!/usr/bin/env python3
"""
PX4 MCP Server using MCP stdlib
Proper MCP server implementation that can be used by any chat agent.
"""

import asyncio
import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

# MCP stdlib imports
try:
    from mcp.server import Server
    from mcp.server.models import InitializationOptions
    from mcp.server.stdio import stdio_server
    from mcp.types import (
        CallToolRequest,
        CallToolResult,
        ListToolsRequest,
        ListToolsResult,
        Tool,
        TextContent,
        ImageContent,
        EmbeddedResource,
        LoggingLevel,
        LoggingMessage,
        Message,
        MessageLevel,
        ShowMessageRequest,
        ShowMessageRequestParams,
        ShowMessageResult,
    )
except ImportError:
    print("MCP stdlib not found. Install with: pip install mcp")
    sys.exit(1)

# Import PX4 chatbot components
try:
    from px4_chatbot import EnhancedPX4ChatBot, PX4KnowledgeBase
    from px4_evaluator import PX4EvaluationPipeline
    from openai import OpenAI
except ImportError as e:
    print(f"Missing required packages: {e}")
    sys.exit(1)

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

class PX4MCPServer:
    """MCP Server that exposes PX4 chatbot functionality."""
    
    def __init__(self):
        """Initialize the PX4 MCP Server."""
        self.server = Server("px4-mcp-server")
        self.px4_chatbot = None
        self.knowledge_base = None
        self.evaluator = None
        
        # Setup logging
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        
        # Register tools
        self._register_tools()
        
    def _register_tools(self):
        """Register MCP tools."""
        
        @self.server.list_tools()
        async def handle_list_tools() -> ListToolsResult:
            """List available PX4 tools."""
            return ListToolsResult(
                tools=[
                    Tool(
                        name="px4_query",
                        description="Process a PX4-related query and get comprehensive response with context",
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "query": {
                                    "type": "string",
                                    "description": "The PX4-related question to process"
                                },
                                "include_evaluation": {
                                    "type": "boolean",
                                    "description": "Whether to include response evaluation",
                                    "default": False
                                },
                                "max_context_chunks": {
                                    "type": "integer",
                                    "description": "Maximum number of context chunks to return",
                                    "default": 8
                                }
                            },
                            "required": ["query"]
                        }
                    ),
                    Tool(
                        name="px4_code_search",
                        description="Search PX4 codebase for relevant code snippets",
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "query": {
                                    "type": "string",
                                    "description": "Search query for PX4 code"
                                },
                                "max_results": {
                                    "type": "integer",
                                    "description": "Maximum number of results",
                                    "default": 8
                                }
                            },
                            "required": ["query"]
                        }
                    ),
                    Tool(
                        name="px4_domain_knowledge",
                        description="Get PX4 domain knowledge for a specific topic",
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "topic": {
                                    "type": "string",
                                    "description": "The topic to get knowledge for"
                                }
                            },
                            "required": ["topic"]
                        }
                    ),
                    Tool(
                        name="px4_question_categorize",
                        description="Categorize a PX4-related question",
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "question": {
                                    "type": "string",
                                    "description": "The question to categorize"
                                }
                            },
                            "required": ["question"]
                        }
                    ),
                    Tool(
                        name="px4_flight_modes",
                        description="Get available flight modes for a vehicle type",
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "vehicle_type": {
                                    "type": "string",
                                    "description": "Type of vehicle (multicopter, fixed_wing, vtol)",
                                    "default": "multicopter"
                                }
                            }
                        }
                    ),
                    Tool(
                        name="px4_common_issues",
                        description="Get common PX4 issues by category",
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "category": {
                                    "type": "string",
                                    "description": "Issue category (calibration, flight_issues, etc.)",
                                    "default": "all"
                                }
                            }
                        }
                    ),
                    Tool(
                        name="px4_sensor_calibration",
                        description="Get information about PX4 sensor calibration procedures",
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "sensor_type": {
                                    "type": "string",
                                    "description": "Type of sensor (accelerometer, gyroscope, magnetometer, etc.)",
                                    "default": "all"
                                }
                            }
                        }
                    ),
                    Tool(
                        name="px4_flight_modes_info",
                        description="Get detailed information about PX4 flight modes",
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "mode_name": {
                                    "type": "string",
                                    "description": "Specific flight mode name",
                                    "default": "all"
                                },
                                "vehicle_type": {
                                    "type": "string",
                                    "description": "Vehicle type (multicopter, fixed_wing, vtol)",
                                    "default": "multicopter"
                                }
                            }
                        }
                    )
                ]
            )
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: Dict[str, Any]) -> CallToolResult:
            """Handle tool calls."""
            try:
                # Initialize components if not already done
                if self.px4_chatbot is None:
                    await self._initialize_components()
                
                if name == "px4_query":
                    return await self._handle_px4_query(arguments)
                elif name == "px4_code_search":
                    return await self._handle_code_search(arguments)
                elif name == "px4_domain_knowledge":
                    return await self._handle_domain_knowledge(arguments)
                elif name == "px4_question_categorize":
                    return await self._handle_question_categorize(arguments)
                elif name == "px4_flight_modes":
                    return await self._handle_flight_modes(arguments)
                elif name == "px4_common_issues":
                    return await self._handle_common_issues(arguments)
                elif name == "px4_sensor_calibration":
                    return await self._handle_sensor_calibration(arguments)
                elif name == "px4_flight_modes_info":
                    return await self._handle_flight_modes_info(arguments)
                else:
                    raise ValueError(f"Unknown tool: {name}")
                    
            except Exception as e:
                self.logger.error(f"Error handling tool call {name}: {e}")
                return CallToolResult(
                    content=[
                        TextContent(
                            type="text",
                            text=f"Error: {str(e)}"
                        )
                    ]
                )
    
    async def _initialize_components(self):
        """Initialize PX4 chatbot components."""
        try:
            # Initialize knowledge base
            self.knowledge_base = PX4KnowledgeBase()
            
            # Initialize chatbot
            self.px4_chatbot = EnhancedPX4ChatBot(
                px4_path="./PX4_firmware",
                db_path="./px4_embeddings",
                enable_evaluation=True,
                use_mcp=False  # We're the MCP server
            )
            
            # Initialize evaluator
            self.evaluator = PX4EvaluationPipeline()
            
            self.logger.info("PX4 MCP Server components initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize components: {e}")
            raise
    
    async def _handle_px4_query(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Handle PX4 query processing."""
        query = arguments["query"]
        include_evaluation = arguments.get("include_evaluation", False)
        max_context_chunks = arguments.get("max_context_chunks", 8)
        
        # Generate response
        response, context = self.px4_chatbot.generate_response(
            query, 
            show_evaluation=include_evaluation
        )
        
        # Build response content
        content = [TextContent(type="text", text=response)]
        
        # Add context information if available
        if context.get('code_results'):
            context_info = f"\n\n**Context Sources:**\n"
            for i, chunk in enumerate(context['code_results'][:max_context_chunks], 1):
                context_info += f"{i}. {chunk.get('path', 'Unknown')} (score: {chunk.get('score', 0):.3f})\n"
            content.append(TextContent(type="text", text=context_info))
        
        return CallToolResult(content=content)
    
    async def _handle_code_search(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Handle PX4 code search."""
        query = arguments["query"]
        max_results = arguments.get("max_results", 8)
        
        results = self.px4_chatbot.search_code_context(query, max_results)
        
        # Format results
        if results:
            formatted_results = "**PX4 Code Search Results:**\n\n"
            for i, result in enumerate(results, 1):
                formatted_results += f"**{i}. {result.get('path', 'Unknown')}**\n"
                formatted_results += f"Score: {result.get('score', 0):.3f}\n"
                formatted_results += f"```\n{result.get('content', '')[:500]}...\n```\n\n"
        else:
            formatted_results = "No relevant code found for the query."
        
        return CallToolResult(
            content=[TextContent(type="text", text=formatted_results)]
        )
    
    async def _handle_domain_knowledge(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Handle domain knowledge requests."""
        topic = arguments["topic"]
        
        knowledge = self.knowledge_base.get_context_for_topic(topic)
        
        if knowledge:
            content = f"**PX4 Domain Knowledge - {topic.title()}:**\n\n{knowledge}"
        else:
            content = f"No specific domain knowledge found for '{topic}'."
        
        return CallToolResult(
            content=[TextContent(type="text", text=content)]
        )
    
    async def _handle_question_categorize(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Handle question categorization."""
        question = arguments["question"]
        
        category = self.knowledge_base.identify_question_category(question)
        
        content = f"**Question Category:** {category}\n\n**Question:** {question}"
        
        return CallToolResult(
            content=[TextContent(type="text", text=content)]
        )
    
    async def _handle_flight_modes(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Handle flight modes request."""
        vehicle_type = arguments.get("vehicle_type", "multicopter")
        
        modes = self.knowledge_base.px4_concepts.get("flight_modes", {})
        available_modes = modes.get(vehicle_type, [])
        
        if available_modes:
            content = f"**Available Flight Modes for {vehicle_type.title()}:**\n\n"
            for i, mode in enumerate(available_modes, 1):
                content += f"{i}. {mode}\n"
        else:
            content = f"No flight modes found for vehicle type '{vehicle_type}'."
        
        return CallToolResult(
            content=[TextContent(type="text", text=content)]
        )
    
    async def _handle_common_issues(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Handle common issues request."""
        category = arguments.get("category", "all")
        
        if category == "all":
            all_issues = []
            for cat_issues in self.knowledge_base.common_issues.values():
                all_issues.extend(cat_issues)
            issues = all_issues
        else:
            issues = self.knowledge_base.common_issues.get(category, [])
        
        if issues:
            content = f"**Common PX4 Issues ({category.title()}):**\n\n"
            for i, issue in enumerate(issues, 1):
                content += f"{i}. {issue}\n"
        else:
            content = f"No common issues found for category '{category}'."
        
        return CallToolResult(
            content=[TextContent(type="text", text=content)]
        )
    
    async def _handle_sensor_calibration(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Handle sensor calibration information."""
        sensor_type = arguments.get("sensor_type", "all")
        
        sensors = self.knowledge_base.px4_concepts.get("sensors", {})
        
        if sensor_type == "all":
            content = "**PX4 Sensor Calibration Information:**\n\n"
            content += "**Mandatory Sensors:**\n"
            for sensor in sensors.get("mandatory", []):
                content += f"- {sensor}\n"
            content += "\n**Optional Sensors:**\n"
            for sensor in sensors.get("optional", []):
                content += f"- {sensor}\n"
            content += "\n**Calibration Procedures:**\n"
            for sensor in sensors.get("calibration", []):
                content += f"- {sensor}\n"
        else:
            content = f"**{sensor_type.title()} Calibration:**\n\n"
            if sensor_type in sensors.get("calibration", []):
                content += f"Calibration procedure for {sensor_type} is available in PX4."
            else:
                content += f"No specific calibration information found for {sensor_type}."
        
        return CallToolResult(
            content=[TextContent(type="text", text=content)]
        )
    
    async def _handle_flight_modes_info(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Handle detailed flight mode information."""
        mode_name = arguments.get("mode_name", "all")
        vehicle_type = arguments.get("vehicle_type", "multicopter")
        
        modes = self.knowledge_base.px4_concepts.get("flight_modes", {})
        available_modes = modes.get(vehicle_type, [])
        
        if mode_name == "all":
            content = f"**Flight Modes for {vehicle_type.title()}:**\n\n"
            for i, mode in enumerate(available_modes, 1):
                content += f"**{i}. {mode}**\n"
                content += f"   - Description: {mode} mode provides specific control characteristics\n"
                content += f"   - Use case: Appropriate for different flight scenarios\n\n"
        else:
            if mode_name in available_modes:
                content = f"**{mode_name} Mode Information:**\n\n"
                content += f"**Vehicle Type:** {vehicle_type.title()}\n"
                content += f"**Mode:** {mode_name}\n"
                content += f"**Description:** {mode_name} mode provides specific control characteristics for {vehicle_type} vehicles.\n"
                content += f"**Usage:** This mode is typically used for specific flight operations.\n"
            else:
                content = f"Flight mode '{mode_name}' not found for {vehicle_type} vehicles."
        
        return CallToolResult(
            content=[TextContent(type="text", text=content)]
        )

async def main():
    """Main server function."""
    # Create and run the server
    server = PX4MCPServer()
    
    # Run the server using stdio
    async with stdio_server() as (read_stream, write_stream):
        await server.server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="px4-mcp-server",
                server_version="1.0.0",
                capabilities=server.server.get_capabilities(
                    notification_options=None,
                    experimental_capabilities=None,
                ),
            ),
        )

if __name__ == "__main__":
    asyncio.run(main()) 