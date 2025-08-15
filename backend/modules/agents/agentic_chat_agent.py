"""
Agentic Chat Agent

This module implements a fully agentic chat system that:
1. Discovers MCP tools dynamically
2. Uses LLM to select appropriate tools
3. Calls MCP tools directly
4. Synthesizes responses from multiple tools
"""

import asyncio
import json
import time
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
from dataclasses import dataclass

# Import MCP tool discovery
try:
    from .mcp_tool_discovery import MCPToolDiscovery, DiscoveredTool
    MCP_DISCOVERY_AVAILABLE = True
except ImportError as e:
    logging.error(f"MCP tool discovery import failed: {e}")
    MCP_DISCOVERY_AVAILABLE = False
    MCPToolDiscovery = None
    DiscoveredTool = None

# Import MCP client
try:
    from modules.mcp.mcp_client_proper import ProperMCPClient
    MCP_CLIENT_AVAILABLE = True
except ImportError as e:
    logging.error(f"MCP client import failed: {e}")
    MCP_CLIENT_AVAILABLE = False
    ProperMCPClient = None

# Import LLM client
try:
    from modules.llm.ollama_client import OllamaClient
    from config.llm.llm_settings import DEFAULT_OLLAMA_MODEL, OLLAMA_BASE_URL
    OLLAMA_AVAILABLE = True
except ImportError as e:
    logging.error(f"Ollama client import failed: {e}")
    OLLAMA_AVAILABLE = False
    OllamaClient = None


@dataclass
class ToolResponse:
    """Response from an MCP tool"""
    tool_name: str
    response: str
    confidence: float
    knowledge_gaps: List[str]
    suggested_tools: List[str]
    reasoning: str
    success: bool
    error: Optional[str] = None
    response_time: float = 0.0


@dataclass
class AgenticResponse:
    """Final synthesized response from the agentic system"""
    primary_response: str
    tool_contributions: List[ToolResponse]
    overall_confidence: float
    knowledge_gaps: List[str]
    synthesis_notes: str
    total_response_time: float
    tools_consulted: List[str]


class AgenticChatAgent:
    """
    Agentic chat agent that uses MCP tool discovery and direct tool calls.
    
    This replaces the expert wrapper system with a fully agentic approach.
    """
    
    def __init__(self):
        """Initialize the agentic chat agent."""
        self.logger = logging.getLogger(__name__)
        
        # Initialize MCP tool discovery
        self._init_mcp_discovery()
        
        # Initialize LLM client for tool selection and synthesis
        self._init_llm_client()
        
        # Configuration
        self.confidence_threshold = 0.75
        self.max_tools = 3
        self.tool_timeout = 30
        
        self.logger.info("[AGENTIC_CHAT_AGENT] Initialized agentic chat system")
    
    def _init_mcp_discovery(self):
        """Initialize MCP tool discovery."""
        try:
            if not MCP_DISCOVERY_AVAILABLE:
                self.logger.warning("[AGENTIC_CHAT_AGENT] MCP tool discovery not available")
                self.mcp_discovery = None
                return
            
            self.mcp_discovery = MCPToolDiscovery()
            self.logger.info("[AGENTIC_CHAT_AGENT] MCP tool discovery initialized")
            
        except Exception as e:
            self.logger.error(f"[AGENTIC_CHAT_AGENT] Failed to initialize MCP discovery: {e}")
            self.mcp_discovery = None
    
    def _init_llm_client(self):
        """Initialize LLM client for tool selection and synthesis."""
        try:
            if not OLLAMA_AVAILABLE:
                self.logger.warning("[AGENTIC_CHAT_AGENT] Ollama not available")
                self.llm_client = None
                return
            
            self.llm_client = OllamaClient(
                model=DEFAULT_OLLAMA_MODEL,
                base_url=OLLAMA_BASE_URL,
                instance_name="agentic"
            )
            self.logger.info(f"[AGENTIC_CHAT_AGENT] LLM client initialized with model: {DEFAULT_OLLAMA_MODEL}")
            
        except Exception as e:
            self.logger.error(f"[AGENTIC_CHAT_AGENT] Failed to initialize LLM client: {e}")
            self.llm_client = None
    
    async def process_message(self, user_message: str, context: Optional[Dict[str, Any]] = None) -> AgenticResponse:
        """
        Process a user message using the agentic system.
        
        Args:
            user_message: The user's message
            context: Additional context (flight data, etc.)
            
        Returns:
            Synthesized response from multiple tools
        """
        start_time = time.time()
        
        try:
            self.logger.info(f"[AGENTIC_CHAT_AGENT] Processing message: '{user_message[:50]}...'")
            
            # Step 1: Discover available tools
            if not self.mcp_discovery:
                return self._create_error_response("MCP tool discovery not available", start_time)
            
            tools = await self.mcp_discovery.refresh_discovery()
            if not tools:
                return self._create_error_response("No MCP tools available", start_time)
            
            self.logger.info(f"[AGENTIC_CHAT_AGENT] Discovered {len(tools)} tools")
            
            # Step 2: Select appropriate tools using LLM
            selected_tools = await self._select_tools(user_message, tools)
            if not selected_tools:
                return self._create_error_response("No suitable tools found for query", start_time)
            
            self.logger.info(f"[AGENTIC_CHAT_AGENT] Selected {len(selected_tools)} tools")
            
            # Step 3: Consult selected tools
            tool_responses = await self._consult_tools(selected_tools, user_message, context)
            
            # Step 4: Synthesize final response
            final_response = await self._synthesize_response(user_message, tool_responses, start_time)
            
            return final_response
            
        except Exception as e:
            self.logger.error(f"[AGENTIC_CHAT_AGENT] Error processing message: {e}")
            return self._create_error_response(f"Error processing message: {str(e)}", start_time)
    
    async def _select_tools(self, query: str, available_tools: Dict[str, DiscoveredTool]) -> List[DiscoveredTool]:
        """Use LLM to select appropriate tools for the query."""
        if not self.llm_client:
            # Fallback: select tools based on capabilities
            return self._select_tools_fallback(query, available_tools)
        
        try:
            # Build tool descriptions for LLM
            tool_descriptions = []
            for tool_id, tool in available_tools.items():
                desc = f"{tool_id}: {tool.description} (capabilities: {', '.join(tool.capabilities)})"
                tool_descriptions.append(desc)
            
            # Create selection prompt
            prompt = f"""You are a tool selector. You must respond with ONLY tool IDs, nothing else.

AVAILABLE TOOLS:
{chr(10).join(tool_descriptions)}

USER QUERY: {query}

RESPOND WITH ONLY TOOL IDS (e.g., "px4_query" or "px4_query,log_analysis" or "none")
DO NOT EXPLAIN OR ADD ANY OTHER TEXT.
DO NOT USE NEWLINES OR MULTIPLE LINES.
REQUIRED: SINGLE WORD OR COMMA-SEPARATED WORDS ONLY.
EXAMPLE GOOD: px4_query
EXAMPLE BAD: px4_query\nnone

TOOL SELECTION:"""
            
            # Get LLM response (disable caching for tool selection to ensure fresh responses)
            try:
                response = self.llm_client.generate(prompt, max_tokens=20, temperature=0.1, use_cache=False)
                response = response.strip().lower()
                self.logger.info(f"[AGENTIC_CHAT_AGENT] LLM response: '{response}'")
                
                # Parse selected tools
                if response == "none":
                    return []
                
                # Clean up response - handle multi-line responses properly
                self.logger.info(f"[AGENTIC_CHAT_AGENT] Raw LLM tool selection response: '{response}'")
                
                # Split on both newlines and commas, then take first valid tool
                # DON'T remove all spaces - only normalize whitespace between tokens
                response_clean = response.replace('\n', ',').strip()
                potential_tool_ids = [tid.strip() for tid in response_clean.split(",") if tid.strip()]
                
                # Log all potential tool IDs found
                self.logger.info(f"[AGENTIC_CHAT_AGENT] Potential tool IDs found: {potential_tool_ids}")
                
                selected_tools = []
                
                # Take only the first valid tool ID to avoid confusion
                for tool_id in potential_tool_ids:
                    if tool_id in available_tools:
                        selected_tools.append(available_tools[tool_id])
                        self.logger.info(f"[AGENTIC_CHAT_AGENT] Selected tool: {tool_id}")
                        break  # Only take the first valid tool
                    else:
                        self.logger.info(f"[AGENTIC_CHAT_AGENT] Skipping invalid tool ID: '{tool_id}'")
                
                if not selected_tools:
                    self.logger.warning(f"[AGENTIC_CHAT_AGENT] No valid tools selected from response: '{response}'")
                
                return selected_tools[:self.max_tools]  # Limit to max tools
                
            except Exception as e:
                self.logger.error(f"[AGENTIC_CHAT_AGENT] LLM generation failed: {e}")
                # Fallback to direct tool selection for PX4 queries
                if "px4" in query.lower() or "nav" in query.lower():
                    for tool_id, tool in available_tools.items():
                        if "px4" in tool_id.lower():
                            return [tool]
                return []
            
        except Exception as e:
            self.logger.error(f"[AGENTIC_CHAT_AGENT] Error in tool selection: {e}")
            return self._select_tools_fallback(query, available_tools)
    
    def _select_tools_fallback(self, query: str, available_tools: Dict[str, DiscoveredTool]) -> List[DiscoveredTool]:
        """Fallback tool selection based on capabilities."""
        query_lower = query.lower()
        selected_tools = []
        
        for tool_id, tool in available_tools.items():
            # Check if tool capabilities match query
            for capability in tool.capabilities:
                if capability.lower() in query_lower:
                    selected_tools.append(tool)
                    break
            
            if len(selected_tools) >= self.max_tools:
                break
        
        return selected_tools
    
    async def _consult_tools(self, tools: List[DiscoveredTool], query: str, context: Optional[Dict[str, Any]]) -> List[ToolResponse]:
        """Consult multiple tools in parallel."""
        if not MCP_CLIENT_AVAILABLE:
            return [self._create_fallback_tool_response(tool, "MCP client not available") for tool in tools]
        
        # Create consultation tasks
        consultation_tasks = [
            self._consult_single_tool(tool, query, context) for tool in tools
        ]
        
        # Execute consultations in parallel
        results = await asyncio.gather(*consultation_tasks, return_exceptions=True)
        
        # Process results
        tool_responses = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                tool_responses.append(self._create_fallback_tool_response(tools[i], str(result)))
            else:
                tool_responses.append(result)
        
        return tool_responses
    
    async def _consult_single_tool(self, tool: DiscoveredTool, query: str, context: Optional[Dict[str, Any]]) -> ToolResponse:
        """Consult a single MCP tool."""
        start_time = time.time()
        
        try:
            # Use proper MCP protocol for all tools
            return await self._consult_mcp_tool(tool, query, context, start_time)
                
        except Exception as e:
            response_time = time.time() - start_time
            return ToolResponse(
                tool_name=tool.name,
                response="",
                confidence=0.0,
                knowledge_gaps=["Tool consultation failed"],
                suggested_tools=[],
                reasoning=f"Error consulting {tool.name}",
                success=False,
                error=str(e),
                response_time=response_time
            )
    
    async def _consult_mcp_tool(self, tool: DiscoveredTool, query: str, context: Optional[Dict[str, Any]], start_time: float) -> ToolResponse:
        """Consult a standard MCP tool."""
        try:
            # Create MCP client for this tool
            async with ProperMCPClient(tool.server_url) as client:
                # Prepare arguments
                arguments = {"query": query}
                if context:
                    arguments["context"] = context
                
                # Call tool
                result = await client.call_tool_with_validation(tool.name, arguments)
                
                response_time = time.time() - start_time
                
                self.logger.info(f"[AGENTIC_CHAT_AGENT] MCP tool {tool.name} result: is_error={result.is_error}, content_length={len(result.content) if result.content else 0}")
                
                if result.is_error:
                    self.logger.error(f"[AGENTIC_CHAT_AGENT] MCP tool {tool.name} error: {result.error_message}")
                    return ToolResponse(
                        tool_name=tool.name,
                        response="",
                        confidence=0.0,
                        knowledge_gaps=["Tool call failed"],
                        suggested_tools=[],
                        reasoning=f"Error calling {tool.name}",
                        success=False,
                        error=result.error_message,
                        response_time=response_time
                    )
                
                # Log the full response content for debugging
                self.logger.info(f"[AGENTIC_CHAT_AGENT] MCP tool {tool.name} full response content: {result.content}")
                self.logger.info(f"[AGENTIC_CHAT_AGENT] MCP tool {tool.name} raw response length: {len(result.content)} chars")
                
                # Parse MCP response format first (list with text objects)
                try:
                    response_data = json.loads(result.content)
                    
                    # Check if it's a confidence response (JSON string containing confidence data)
                    if isinstance(response_data, str):
                        try:
                            confidence_data = json.loads(response_data)
                            if isinstance(confidence_data, dict) and "overall_confidence" in confidence_data:
                                # This is a confidence response from px4-agent
                                confidence = confidence_data.get("overall_confidence", 0.7)
                                knowledge_gaps = confidence_data.get("knowledge_gaps", [])
                                suggested_tools = confidence_data.get("suggested_experts", [])
                                reasoning = confidence_data.get("reasoning", "")
                                response_text = confidence_data.get("answer", response_data)
                                self.logger.info(f"[AGENTIC_CHAT_AGENT] MCP tool {tool.name} parsed confidence response: confidence={confidence}")
                                self.logger.info(f"[AGENTIC_CHAT_AGENT] PX4-AGENT ANSWER: {response_text[:200]}...")
                            else:
                                # Fallback to treating as plain text
                                confidence = 0.7
                                knowledge_gaps = []
                                suggested_tools = []
                                reasoning = "Response parsed as plain text"
                                response_text = response_data
                                self.logger.info(f"[AGENTIC_CHAT_AGENT] MCP tool {tool.name} using plain text response")
                        except json.JSONDecodeError:
                            # Fallback to treating as plain text
                            confidence = 0.7
                            knowledge_gaps = []
                            suggested_tools = []
                            reasoning = "Response parsed as plain text"
                            response_text = response_data
                            self.logger.info(f"[AGENTIC_CHAT_AGENT] MCP tool {tool.name} using plain text response")
                    
                    # Check if it's MCP format (list with text objects)
                    elif isinstance(response_data, list) and len(response_data) > 0:
                        # Extract text content from MCP format
                        text_content = ""
                        for item in response_data:
                            if isinstance(item, dict) and item.get('type') == 'text':
                                text_content += item.get('text', '')
                        
                        if text_content:
                            # MCP format detected - use default values for metadata
                            confidence = 0.8  # Default high confidence for PX4 agent
                            knowledge_gaps = []
                            suggested_tools = []
                            reasoning = "Successfully parsed MCP response format"
                            response_text = text_content
                            self.logger.info(f"[AGENTIC_CHAT_AGENT] MCP tool {tool.name} parsed MCP format response: confidence={confidence}")
                        else:
                            raise ValueError("No text content found in MCP response")
                    else:
                        # Try to parse as custom JSON format - CHECK FOR ANSWER FIELD FIRST
                        if "answer" in response_data:
                            # px4-agent format with answer field
                            confidence = response_data.get("overall_confidence", response_data.get("confidence", 0.8))
                            knowledge_gaps = response_data.get("knowledge_gaps", [])
                            suggested_tools = response_data.get("suggested_experts", response_data.get("suggested_tools", []))
                            reasoning = response_data.get("reasoning", "")
                            response_text = response_data.get("answer")
                            
                            # Critical null check - fail fast if answer is missing
                            if response_text is None:
                                raise ValueError(f"px4-agent response missing 'answer' field: {response_data}")
                            
                            self.logger.info(f"[AGENTIC_CHAT_AGENT] MCP tool {tool.name} parsed px4-agent format: confidence={confidence}")
                            self.logger.info(f"[AGENTIC_CHAT_AGENT] PX4-AGENT ANSWER: {response_text[:200]}...")
                        else:
                            # Generic JSON format
                            confidence = response_data.get("confidence", 0.7)
                            knowledge_gaps = response_data.get("knowledge_gaps", [])
                            suggested_tools = response_data.get("suggested_tools", [])
                            reasoning = response_data.get("reasoning", "")
                            response_text = response_data.get("response", result.content)
                            self.logger.info(f"[AGENTIC_CHAT_AGENT] MCP tool {tool.name} parsed generic JSON response: confidence={confidence}")
                        
                except (json.JSONDecodeError, KeyError, ValueError) as e:
                    # Fallback: treat as plain text
                    confidence = 0.7
                    knowledge_gaps = []
                    suggested_tools = []
                    reasoning = "Tool response parsed as plain text"
                    response_text = result.content
                    self.logger.info(f"[AGENTIC_CHAT_AGENT] MCP tool {tool.name} using plain text response: {e}")
                
                self.logger.info(f"[AGENTIC_CHAT_AGENT] MCP tool {tool.name} success: response_length={len(response_text)}")
                self.logger.info(f"[AGENTIC_CHAT_AGENT] MCP tool {tool.name} final response text: {response_text[:500]}...")  # First 500 chars
                
                return ToolResponse(
                    tool_name=tool.name,
                    response=response_text,
                    confidence=confidence,
                    knowledge_gaps=knowledge_gaps,
                    suggested_tools=suggested_tools,
                    reasoning=reasoning,
                    success=True,
                    response_time=response_time
                )
                
        except Exception as e:
            response_time = time.time() - start_time
            return ToolResponse(
                tool_name=tool.name,
                response="",
                confidence=0.0,
                knowledge_gaps=["MCP tool consultation failed"],
                suggested_tools=[],
                reasoning=f"Error consulting MCP tool {tool.name}",
                success=False,
                error=str(e),
                response_time=response_time
            )
    
    async def _consult_custom_api_tool(self, tool: DiscoveredTool, query: str, context: Optional[Dict[str, Any]], start_time: float) -> ToolResponse:
        """Consult a custom API tool (like px4-agent)."""
        try:
            import aiohttp
            
            async with aiohttp.ClientSession() as session:
                # Prepare payload for custom API
                payload = {
                    "tool": tool.name,
                    "query": query
                }
                if context:
                    payload["context"] = context
                
                # Call custom API
                async with session.post(f"{tool.server_url}/tool", json=payload) as response:
                    response_time = time.time() - start_time
                    
                    if response.status == 200:
                        result_data = await response.json()
                        
                        if result_data.get("success", False):
                            response_text = result_data.get("data", {}).get("response", "")
                            
                            # For custom APIs, we'll use a default confidence
                            # In the future, the API could return confidence metrics
                            confidence = 0.8  # Default high confidence for PX4 agent
                            knowledge_gaps = []
                            suggested_tools = []
                            reasoning = f"Successfully called {tool.name} via custom API"
                            
                            return ToolResponse(
                                tool_name=tool.name,
                                response=response_text,
                                confidence=confidence,
                                knowledge_gaps=knowledge_gaps,
                                suggested_tools=suggested_tools,
                                reasoning=reasoning,
                                success=True,
                                response_time=response_time
                            )
                        else:
                            return ToolResponse(
                                tool_name=tool.name,
                                response="",
                                confidence=0.0,
                                knowledge_gaps=["Custom API call failed"],
                                suggested_tools=[],
                                reasoning=f"Custom API returned error: {result_data.get('error', 'Unknown error')}",
                                success=False,
                                error=result_data.get("error", "Unknown error"),
                                response_time=response_time
                            )
                    else:
                        return ToolResponse(
                            tool_name=tool.name,
                            response="",
                            confidence=0.0,
                            knowledge_gaps=["Custom API HTTP error"],
                            suggested_tools=[],
                            reasoning=f"Custom API returned HTTP {response.status}",
                            success=False,
                            error=f"HTTP {response.status}",
                            response_time=response_time
                        )
                        
        except Exception as e:
            response_time = time.time() - start_time
            return ToolResponse(
                tool_name=tool.name,
                response="",
                confidence=0.0,
                knowledge_gaps=["Custom API consultation failed"],
                suggested_tools=[],
                reasoning=f"Error consulting custom API tool {tool.name}",
                success=False,
                error=str(e),
                response_time=response_time
            )
    
    def _create_fallback_tool_response(self, tool: DiscoveredTool, error: str) -> ToolResponse:
        """Create a fallback response when tool consultation fails."""
        return ToolResponse(
            tool_name=tool.name,
            response=f"Tool {tool.name} is not available: {error}",
            confidence=0.0,
            knowledge_gaps=[f"{tool.name} unavailable"],
            suggested_tools=[],
            reasoning=f"Fallback response for {tool.name}",
            success=False,
            error=error
        )
    
    async def _synthesize_response(self, query: str, tool_responses: List[ToolResponse], start_time: float) -> AgenticResponse:
        """Synthesize final response from multiple tool responses."""
        total_time = time.time() - start_time
        
        # Generate unique response trace ID
        response_id = f"resp_{int(time.time() * 1000)}_{hash(query) % 10000}"
        
        self.logger.info(f"[RESPONSE_TRACE:{response_id}] Starting synthesis from {len(tool_responses)} tool responses")
        self.logger.info(f"[RESPONSE_TRACE:{response_id}] Query: {query[:100]}...")
        
        # Filter successful responses
        successful_responses = [r for r in tool_responses if r.success]
        
        self.logger.info(f"[AGENTIC_CHAT_AGENT] Found {len(successful_responses)} successful responses out of {len(tool_responses)} total")
        
        for i, response in enumerate(tool_responses):
            self.logger.info(f"[AGENTIC_CHAT_AGENT] Tool response {i}: {response.tool_name}, success={response.success}, response_length={len(response.response)}")
        
        if not successful_responses:
            self.logger.warning(f"[AGENTIC_CHAT_AGENT] No successful tool responses found")
            return AgenticResponse(
                primary_response="I'm sorry, but I'm unable to provide a comprehensive answer. All available tools are currently unavailable.",
                tool_contributions=tool_responses,
                overall_confidence=0.0,
                knowledge_gaps=["All tools unavailable"],
                synthesis_notes="No successful tool responses",
                total_response_time=total_time,
                tools_consulted=[r.tool_name for r in tool_responses]
            )
        
        # Calculate overall confidence
        if successful_responses:
            overall_confidence = sum(r.confidence for r in successful_responses) / len(successful_responses)
        else:
            overall_confidence = 0.0
        
        # Collect knowledge gaps and suggested tools
        all_knowledge_gaps = []
        all_suggested_tools = []
        for response in successful_responses:
            all_knowledge_gaps.extend(response.knowledge_gaps)
            all_suggested_tools.extend(response.suggested_tools)
        
        # Synthesize primary response
        if self.llm_client and len(successful_responses) > 1:
            # Use LLM to synthesize multiple responses
            self.logger.info(f"[RESPONSE_TRACE:{response_id}] Using LLM synthesis (multiple responses: {len(successful_responses)})")
            primary_response = await self._synthesize_with_llm(query, successful_responses)
            self.logger.info(f"[RESPONSE_TRACE:{response_id}] LLM synthesized response: {primary_response[:200]}...")
        else:
            # Use the best response
            best_response = max(successful_responses, key=lambda r: r.confidence)
            primary_response = best_response.response
            self.logger.info(f"[RESPONSE_TRACE:{response_id}] Using single best response (confidence: {best_response.confidence})")
            self.logger.info(f"[RESPONSE_TRACE:{response_id}] Best response tool: {best_response.tool_name}")
            self.logger.info(f"[RESPONSE_TRACE:{response_id}] Best response text: {primary_response[:200]}...")
        
        final_response = AgenticResponse(
            primary_response=primary_response,
            tool_contributions=tool_responses,
            overall_confidence=overall_confidence,
            knowledge_gaps=list(set(all_knowledge_gaps)),  # Remove duplicates
            synthesis_notes=f"Synthesized from {len(successful_responses)} tool responses",
            total_response_time=total_time,
            tools_consulted=[r.tool_name for r in tool_responses]
        )
        
        self.logger.info(f"[RESPONSE_TRACE:{response_id}] Final response created:")
        self.logger.info(f"[RESPONSE_TRACE:{response_id}]   - Length: {len(primary_response)} chars")
        self.logger.info(f"[RESPONSE_TRACE:{response_id}]   - Confidence: {overall_confidence}")
        self.logger.info(f"[RESPONSE_TRACE:{response_id}]   - Tools: {[r.tool_name for r in tool_responses]}")
        self.logger.info(f"[RESPONSE_TRACE:{response_id}] FINAL RESPONSE: {primary_response[:300]}...")
        
        return final_response
    
    async def _synthesize_with_llm(self, query: str, responses: List[ToolResponse]) -> str:
        """Use LLM to synthesize multiple tool responses."""
        try:
            # Build synthesis prompt
            responses_text = "\n\n".join([
                f"Tool: {r.tool_name}\nConfidence: {r.confidence}\nResponse: {r.response}\nKnowledge Gaps: {r.knowledge_gaps}"
                for r in responses
            ])
            
            prompt = f"""You are an expert response synthesizer. Combine the following tool responses into a comprehensive answer.

USER QUERY: {query}

TOOL RESPONSES:
{responses_text}

INSTRUCTIONS:
1. Combine all relevant information from the tools
2. Address any knowledge gaps mentioned by the tools
3. Provide a unified, coherent response
4. Maintain technical accuracy
5. If tools disagree, note the disagreement

SYNTHESIZED RESPONSE:"""
            
            result = await self.llm_client.generate(prompt, max_tokens=500)
            return result.strip()
            
        except Exception as e:
            self.logger.error(f"[AGENTIC_CHAT_AGENT] Error in LLM synthesis: {e}")
            # Fallback to best response
            best_response = max(responses, key=lambda r: r.confidence)
            return best_response.response
    
    def _create_error_response(self, error_message: str, start_time: float) -> AgenticResponse:
        """Create an error response."""
        total_time = time.time() - start_time
        
        return AgenticResponse(
            primary_response=f"I'm sorry, but I encountered an error: {error_message}",
            tool_contributions=[],
            overall_confidence=0.0,
            knowledge_gaps=[error_message],
            synthesis_notes="Error response",
            total_response_time=total_time,
            tools_consulted=[]
        ) 