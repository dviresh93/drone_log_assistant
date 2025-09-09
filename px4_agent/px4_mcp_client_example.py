#!/usr/bin/env python3
"""
PX4 MCP Client Example
Shows how other chatbots can integrate with the PX4 MCP server.
"""

import asyncio
import json
import logging
from typing import Dict, List, Optional, Any
from pathlib import Path

# MCP stdlib imports for client
try:
    from mcp.client import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    from mcp.types import CallToolRequest, CallToolResult, ListToolsResult, Tool
except ImportError:
    print("MCP stdlib not found. Install with: pip install mcp")
    exit(1)

class PX4MCPClient:
    """Client for interacting with PX4 MCP Server."""
    
    def __init__(self, server_path: str = "./px4_mcp_server_stdlib.py"):
        """
        Initialize PX4 MCP client.
        
        Args:
            server_path: Path to the PX4 MCP server script
        """
        self.server_path = Path(server_path)
        self.session: Optional[ClientSession] = None
        self.logger = logging.getLogger(__name__)
        
    async def connect(self):
        """Connect to the PX4 MCP server."""
        try:
            # Create server parameters
            server_params = StdioServerParameters(
                command="python",
                args=[str(self.server_path)],
                env={"PYTHONPATH": "."}
            )
            
            # Connect to server
            async with stdio_client(server_params) as (read, write):
                self.session = ClientSession(read, write)
                
                # Initialize the session
                await self.session.initialize()
                
                self.logger.info("Connected to PX4 MCP server successfully")
                
        except Exception as e:
            self.logger.error(f"Failed to connect to PX4 MCP server: {e}")
            raise
    
    async def list_tools(self) -> List[Tool]:
        """Get available PX4 tools."""
        if not self.session:
            raise RuntimeError("Not connected to server")
        
        result = await self.session.list_tools()
        return result.tools
    
    async def call_tool(self, name: str, arguments: Dict[str, Any]) -> CallToolResult:
        """Call a PX4 tool."""
        if not self.session:
            raise RuntimeError("Not connected to server")
        
        request = CallToolRequest(name=name, arguments=arguments)
        result = await self.session.call_tool(request)
        return result
    
    async def query_px4(self, query: str, include_evaluation: bool = False) -> str:
        """Process a PX4 query."""
        result = await self.call_tool("px4_query", {
            "query": query,
            "include_evaluation": include_evaluation
        })
        
        # Extract text content
        if result.content:
            return result.content[0].text
        return "No response received"
    
    async def search_px4_code(self, query: str, max_results: int = 8) -> str:
        """Search PX4 codebase."""
        result = await self.call_tool("px4_code_search", {
            "query": query,
            "max_results": max_results
        })
        
        if result.content:
            return result.content[0].text
        return "No code search results"
    
    async def get_flight_modes(self, vehicle_type: str = "multicopter") -> str:
        """Get available flight modes."""
        result = await self.call_tool("px4_flight_modes", {
            "vehicle_type": vehicle_type
        })
        
        if result.content:
            return result.content[0].text
        return "No flight modes found"
    
    async def get_domain_knowledge(self, topic: str) -> str:
        """Get PX4 domain knowledge."""
        result = await self.call_tool("px4_domain_knowledge", {
            "topic": topic
        })
        
        if result.content:
            return result.content[0].text
        return "No domain knowledge found"
    
    async def categorize_question(self, question: str) -> str:
        """Categorize a PX4 question."""
        result = await self.call_tool("px4_question_categorize", {
            "question": question
        })
        
        if result.content:
            return result.content[0].text
        return "Could not categorize question"
    
    async def get_common_issues(self, category: str = "all") -> str:
        """Get common PX4 issues."""
        result = await self.call_tool("px4_common_issues", {
            "category": category
        })
        
        if result.content:
            return result.content[0].text
        return "No common issues found"
    
    async def get_sensor_calibration(self, sensor_type: str = "all") -> str:
        """Get sensor calibration information."""
        result = await self.call_tool("px4_sensor_calibration", {
            "sensor_type": sensor_type
        })
        
        if result.content:
            return result.content[0].text
        return "No sensor calibration info found"
    
    async def get_flight_mode_info(self, mode_name: str = "all", vehicle_type: str = "multicopter") -> str:
        """Get detailed flight mode information."""
        result = await self.call_tool("px4_flight_modes_info", {
            "mode_name": mode_name,
            "vehicle_type": vehicle_type
        })
        
        if result.content:
            return result.content[0].text
        return "No flight mode info found"

# Example integration for different chatbot frameworks
class ChatbotIntegrationExample:
    """Example showing how to integrate PX4 MCP client with different chatbots."""
    
    def __init__(self):
        self.px4_client = PX4MCPClient()
        self.connected = False
    
    async def setup(self):
        """Setup connection to PX4 MCP server."""
        try:
            await self.px4_client.connect()
            self.connected = True
            print("✅ Connected to PX4 MCP server")
            
            # List available tools
            tools = await self.px4_client.list_tools()
            print(f"📋 Available PX4 tools: {len(tools)}")
            for tool in tools:
                print(f"   • {tool.name}: {tool.description}")
                
        except Exception as e:
            print(f"❌ Failed to connect to PX4 MCP server: {e}")
            self.connected = False
    
    async def process_user_message(self, message: str) -> str:
        """Process user message using PX4 MCP tools."""
        if not self.connected:
            return "PX4 MCP server not connected. Please setup the connection first."
        
        # Simple keyword-based routing
        message_lower = message.lower()
        
        if "flight mode" in message_lower or "flight modes" in message_lower:
            vehicle_type = "multicopter"  # Default
            if "fixed wing" in message_lower:
                vehicle_type = "fixed_wing"
            elif "vtol" in message_lower:
                vehicle_type = "vtol"
            
            return await self.px4_client.get_flight_modes(vehicle_type)
        
        elif "code" in message_lower or "search" in message_lower:
            # Extract search query
            query = message.replace("search", "").replace("code", "").strip()
            if query:
                return await self.px4_client.search_px4_code(query)
            else:
                return "Please provide a search query for PX4 code."
        
        elif "calibrat" in message_lower:
            sensor_type = "all"
            if "accelerometer" in message_lower:
                sensor_type = "accelerometer"
            elif "gyroscope" in message_lower:
                sensor_type = "gyroscope"
            elif "magnetometer" in message_lower:
                sensor_type = "magnetometer"
            
            return await self.px4_client.get_sensor_calibration(sensor_type)
        
        elif "issue" in message_lower or "problem" in message_lower:
            category = "all"
            if "calibration" in message_lower:
                category = "calibration"
            elif "flight" in message_lower:
                category = "flight_issues"
            
            return await self.px4_client.get_common_issues(category)
        
        elif "knowledge" in message_lower or "domain" in message_lower:
            # Extract topic
            topic = message.replace("knowledge", "").replace("domain", "").strip()
            if topic:
                return await self.px4_client.get_domain_knowledge(topic)
            else:
                return "Please specify a topic for domain knowledge."
        
        else:
            # Default: use general PX4 query
            return await self.px4_client.query_px4(message)

# Example for Claude Desktop integration
class ClaudeDesktopIntegration:
    """Example integration for Claude Desktop."""
    
    def __init__(self):
        self.px4_client = PX4MCPClient()
    
    async def setup(self):
        """Setup for Claude Desktop."""
        await self.px4_client.connect()
    
    async def get_px4_tools_description(self) -> str:
        """Get description of available PX4 tools for Claude."""
        tools = await self.px4_client.list_tools()
        
        description = "Available PX4 tools:\n\n"
        for tool in tools:
            description += f"**{tool.name}**: {tool.description}\n"
            if tool.inputSchema and "properties" in tool.inputSchema:
                description += "Parameters:\n"
                for param_name, param_info in tool.inputSchema["properties"].items():
                    description += f"  - {param_name}: {param_info.get('description', 'No description')}\n"
            description += "\n"
        
        return description
    
    async def call_px4_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """Call a specific PX4 tool."""
        result = await self.px4_client.call_tool(tool_name, arguments)
        
        if result.content:
            return result.content[0].text
        return "No response from PX4 tool"

# Example for OpenAI GPT integration
class OpenAIIntegration:
    """Example integration for OpenAI GPT-based chatbots."""
    
    def __init__(self, openai_client):
        self.openai_client = openai_client
        self.px4_client = PX4MCPClient()
        self.px4_tools_description = ""
    
    async def setup(self):
        """Setup PX4 tools for OpenAI integration."""
        await self.px4_client.connect()
        self.px4_tools_description = await self._get_tools_description()
    
    async def _get_tools_description(self) -> str:
        """Get tools description for OpenAI function calling."""
        tools = await self.px4_client.list_tools()
        
        description = "You have access to PX4 autopilot tools:\n\n"
        for tool in tools:
            description += f"- {tool.name}: {tool.description}\n"
        
        return description
    
    async def process_with_px4_tools(self, user_message: str) -> str:
        """Process user message using OpenAI + PX4 tools."""
        # Add PX4 context to the message
        enhanced_message = f"{self.px4_tools_description}\n\nUser: {user_message}\n\nPlease use PX4 tools if relevant to answer the question."
        
        # Use OpenAI to determine which PX4 tool to call
        response = await self.openai_client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "You are a helpful assistant with access to PX4 autopilot tools. Use the tools when relevant to answer questions about PX4."},
                {"role": "user", "content": enhanced_message}
            ],
            tools=[
                {
                    "type": "function",
                    "function": {
                        "name": "px4_query",
                        "description": "Process PX4-related queries",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "query": {"type": "string", "description": "The PX4 question"}
                            },
                            "required": ["query"]
                        }
                    }
                },
                {
                    "type": "function", 
                    "function": {
                        "name": "px4_flight_modes",
                        "description": "Get available flight modes",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "vehicle_type": {"type": "string", "description": "Vehicle type", "default": "multicopter"}
                            }
                        }
                    }
                }
            ]
        )
        
        # Handle tool calls if any
        if response.choices[0].message.tool_calls:
            for tool_call in response.choices[0].message.tool_calls:
                tool_name = tool_call.function.name
                arguments = json.loads(tool_call.function.arguments)
                
                # Call the PX4 tool
                result = await self.px4_client.call_tool(tool_name, arguments)
                
                # Return the result
                if result.content:
                    return result.content[0].text
        
        # Return OpenAI's response if no tools were called
        return response.choices[0].message.content

# Example usage
async def main():
    """Example usage of PX4 MCP client integration."""
    print("🚀 PX4 MCP Client Integration Examples")
    print("=" * 50)
    
    # Example 1: Simple integration
    print("\n1. Simple Chatbot Integration:")
    chatbot = ChatbotIntegrationExample()
    await chatbot.setup()
    
    test_questions = [
        "What flight modes are available for multicopters?",
        "How do I calibrate the accelerometer?",
        "What are common calibration issues?",
        "Search for attitude control code"
    ]
    
    for question in test_questions:
        print(f"\nQ: {question}")
        response = await chatbot.process_user_message(question)
        print(f"A: {response[:200]}...")
    
    # Example 2: Claude Desktop integration
    print("\n2. Claude Desktop Integration:")
    claude_integration = ClaudeDesktopIntegration()
    await claude_integration.setup()
    
    tools_desc = await claude_integration.get_px4_tools_description()
    print(f"Available tools:\n{tools_desc[:300]}...")
    
    # Example 3: OpenAI integration
    print("\n3. OpenAI Integration:")
    # This would require an actual OpenAI client
    print("OpenAI integration requires OpenAI client setup")
    
    print("\n✅ Integration examples completed!")

if __name__ == "__main__":
    asyncio.run(main()) 