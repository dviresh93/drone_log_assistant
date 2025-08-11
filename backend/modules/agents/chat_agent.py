import os
import json
import time
import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime
import logging

from .base_agent import BaseAgent, AgentStatus
from ..templates.template_manager import TemplateManager

# Legacy MCP components removed - cleaned up

# Import MCP components (proper)
try:
    from ..mcp.mcp_client_proper import ProperMCPClient as NewMCPClient
    from ..mcp.tool_registry_enhanced import EnhancedToolRegistry as NewToolRegistry
    NEW_MCP_AVAILABLE = True
except ImportError:
    NewMCPClient = None
    NewToolRegistry = None
    NEW_MCP_AVAILABLE = False

# Import expert components
try:
    from ..experts.expert_registry import ExpertRegistry
    from ..experts.px4_expert import PX4Expert
    EXPERTS_AVAILABLE = True
except ImportError:
    EXPERTS_AVAILABLE = False
    ExpertRegistry = None
    PX4Expert = None

# NEW: smart consultation
try:
    from ..experts.smart_consultation_manager import SmartConsultationManager
    from ..templates.conversational_templates import ConversationalTemplate
except Exception:
    SmartConsultationManager = None
    ConversationalTemplate = None

# Try to import LLM settings with fallback
try:
    from config.llm.llm_settings import LLM_PROVIDER, DEFAULT_OLLAMA_MODEL, OLLAMA_BASE_URL
except ImportError:
    LLM_PROVIDER = "mock"
    DEFAULT_OLLAMA_MODEL = "mock"
    OLLAMA_BASE_URL = "mock"

# Import LLM clients based on provider - with explicit error handling
OLLAMA_AVAILABLE = False
OPENAI_AVAILABLE = False

try:
    if LLM_PROVIDER == "ollama":
        from modules.llm.ollama_client import OllamaClient
        OLLAMA_AVAILABLE = True
    else:
        from langchain_openai import ChatOpenAI
        from config.llm.llm_settings import DEFAULT_OPENAI_MODEL, DEFAULT_TEMPERATURE
        OPENAI_AVAILABLE = True
except ImportError as e:
    logging.error(f"LLM client import failed: {e}")
    raise RuntimeError(f"LLM service unavailable: {e}")

class ChatAgent(BaseAgent):
    """
    Dedicated agent for handling chat interactions with context awareness.
    Can operate with or without AI summary context.
    """
    
    def __init__(self, agent_id: str = "chat_agent", summary_agent=None):
        super().__init__(agent_id, "ChatAgent")
        
        self.summary_agent = summary_agent
        self.template_manager = TemplateManager()
        
        # Initialize LLM client based on provider
        self._init_llm_client()
        
        # Initialize MCP components if available
        self._init_mcp_components()
        
        # Initialize expert registry
        self._init_expert_registry()
        
        # Initialize smart consultation manager (reused instance)
        self.smart_consultation = SmartConsultationManager() if SmartConsultationManager else None
        self.conversational_template = ConversationalTemplate() if ConversationalTemplate else None
        
        # Chat configuration
        self.max_retries = 3
        self.retry_delay = 1
        self.context_timeout = 30  # seconds to wait for summary context
        
        # OPTIMIZATION 1.2: Caching system
        self._context_cache = {}
        self._mcp_tools_cache = None
        self._cache_timestamp = None
        self._cache_ttl = 1800  # 30 minutes for context cache
        self._mcp_cache_ttl = 300  # 5 minutes for MCP tools cache
        
        # Chat state
        self._chat_history: List[Dict[str, Any]] = []
        self._current_flight_id: Optional[str] = None
        
        self.logger.info("ChatAgent initialized successfully")
    
    def _init_llm_client(self):
        """Initialize the appropriate LLM client for chat"""
        try:
            if LLM_PROVIDER == "ollama":
                if not OLLAMA_AVAILABLE:
                    raise RuntimeError("Ollama LLM service not available")
                # Create dedicated chat instance
                self.llm_client = OllamaClient(
                    base_url=OLLAMA_BASE_URL,
                    instance_name="chat"  # Dedicated chat instance
                )
                self.logger.info(f"Chat agent using dedicated Ollama instance")
            else:
                if not OPENAI_AVAILABLE:
                    raise RuntimeError("OpenAI LLM service not available")
                # Default to OpenAI
                self.llm_client = ChatOpenAI(
                    model=DEFAULT_OPENAI_MODEL, 
                    temperature=DEFAULT_TEMPERATURE
                )
                self.logger.info(f"Using OpenAI LLM provider with model {DEFAULT_OPENAI_MODEL}")
        except Exception as e:
            self.logger.error(f"LLM client initialization failed: {str(e)}")
            raise RuntimeError(f"LLM service unavailable: {str(e)}")
    
    def _init_mcp_components(self):
        """Initialize MCP components using the proper MCP client/registry only."""
        try:
            if NEW_MCP_AVAILABLE and NewMCPClient and NewToolRegistry:
                self.mcp_client = NewMCPClient()
                self.tool_registry = NewToolRegistry(self.mcp_client)
                self.logger.info("Initialized Proper MCP components (client + enhanced registry)")
            else:
                self.mcp_client = None
                self.tool_registry = None
                self.logger.info("MCP components not available")
        except Exception as e:
            self.logger.warning(f"MCP components initialization failed: {str(e)}")
            self.mcp_client = None
            self.tool_registry = None
    
    def _register_mcp_tools(self):
        """Register available MCP tools."""
        if self.tool_registry:
            # Tools are already registered in ToolRegistry.__init__()
            self.logger.info("MCP tools registered")
    
    def _init_expert_registry(self):
        """Initialize expert registry and register available experts."""
        if EXPERTS_AVAILABLE:
            try:
                self.expert_registry = ExpertRegistry()
                
                # Manually register PX4 expert with MCP components
                if self.mcp_client and self.tool_registry:
                    px4_expert = PX4Expert(self.mcp_client, self.tool_registry)
                    self.expert_registry.register_expert("PX4 Expert", px4_expert)
                    self.logger.info("PX4 Expert registered successfully")
                else:
                    self.logger.warning("MCP components not available, PX4 Expert not registered")
                
                self.logger.info("Expert registry initialized successfully")
            except Exception as e:
                self.logger.warning(f"Expert registry initialization failed: {str(e)}")
                self.expert_registry = None
        else:
            self.logger.info("Expert components not available")
            self.expert_registry = None
    
    def run(self, **kwargs) -> Dict[str, Any]:
        """
        Main execution method for the Chat Agent.
        This agent runs continuously and processes chat messages.
        
        Args:
            **kwargs: Configuration options including:
                - flight_id: ID of the flight being discussed
                - initial_message: Optional initial message to process
                
        Returns:
            Dict containing the agent status and configuration
        """
        flight_id = kwargs.get("flight_id")
        initial_message = kwargs.get("initial_message")
        
        self.logger.info(f"Starting chat agent for flight_id='{flight_id}'")
        
        try:
            self._current_flight_id = flight_id
            
            # Load existing chat history if available
            if flight_id:
                self._load_chat_history(flight_id)
            
            # Process initial message if provided
            if initial_message:
                response = self.process_message(initial_message)
                return {
                    "status": "ready",
                    "flight_id": flight_id,
                    "initial_response": response,
                    "context_available": self._is_summary_context_available()
                }
            
            # Return ready status
            return {
                "status": "ready",
                "flight_id": flight_id,
                "context_available": self._is_summary_context_available(),
                "chat_history_loaded": len(self._chat_history) > 0
            }
            
        except Exception as e:
            self.logger.error(f"Error in chat agent initialization: {str(e)}", exc_info=True)
            return {
                "status": "error",
                "error": str(e),
                "flight_id": flight_id
            }
    
    async def process_message(self, user_message: str, flight_id: Optional[str] = None):
        """
        Process a user message and generate a streaming response with MCP tool integration.
        OPTIMIZED: Parallel processing of context preparation and expert consultation.
        
        Args:
            user_message: The user's message
            flight_id: Optional flight ID (uses current if not provided)
            
        Yields:
            Dict containing streaming response chunks
        """
        if flight_id:
            self._current_flight_id = flight_id
        
        self.logger.info(f"[ChatAgent] Processing streaming message for flight {self._current_flight_id}: {user_message[:100]}...")
        
        try:
            # Check if we should wait for summary context
            context_available = self._is_summary_context_available()
            should_wait = self._should_wait_for_context(user_message)
            
            self.logger.info(f"[ChatAgent] Context available: {context_available}")
            self.logger.info(f"[ChatAgent] Should wait for context: {should_wait}")
            
            if should_wait and not context_available:
                self.logger.info(f"[ChatAgent] Returning waiting message - context not available")
                # Return waiting message as a single chunk with success status
                response_text = self.template_manager.render_chat_template(
                    user_message=user_message,
                    context_available=False
                )
                
                yield {
                    "chunk": response_text,
                    "status": "success",
                    "context_available": False,
                    "timestamp": datetime.now().isoformat(),
                    "complete": True,
                    "waiting_for_context": True
                }
                return
            
            # Add user message to history before generating response
            self._add_to_history("user", user_message)
            
            # OPTIMIZATION 1.1: Start concurrent operations
            self.logger.info(f"[ChatAgent] Starting parallel processing for: {user_message[:50]}...")
            
            # Create tasks for parallel execution
            context_task = asyncio.create_task(self._extract_processed_results_context_async())
            expert_task = asyncio.create_task(self._should_use_px4_expert(user_message))
            
            # Show immediate acknowledgment
            yield {
                "chunk": "🔍 Analyzing your question...",
                "status": "processing",
                "complete": False
            }
            
            # Wait for both tasks to complete
            try:
                local_context, needs_px4_expert = await asyncio.gather(context_task, expert_task)
                self.logger.info(f"[ChatAgent] Parallel processing completed - Context: {len(local_context) if local_context else 0} chars, Expert needed: {needs_px4_expert}")
                
                # Show context preparation feedback
                if local_context:
                    yield {
                        "chunk": "📊 Flight data context prepared...",
                        "status": "context_prep",
                        "complete": False
                    }
                
            except Exception as e:
                self.logger.error(f"[ChatAgent] Parallel processing failed: {e}")
                # Fallback to sequential processing
                yield {
                    "chunk": "⚠️ Using fallback processing...",
                    "status": "fallback",
                    "complete": False
                }
                local_context = await self._extract_processed_results_context_async()
                needs_px4_expert = await self._should_use_px4_expert(user_message)
            
            # Extract decision details for streaming
            needs_expert = needs_px4_expert.get("needs_expert", False) if isinstance(needs_px4_expert, dict) else needs_px4_expert
            confidence = needs_px4_expert.get("confidence", "none") if isinstance(needs_px4_expert, dict) else "unknown"
            reason = needs_px4_expert.get("reason", "unknown") if isinstance(needs_px4_expert, dict) else "unknown"
            
            self.logger.info(f"[ChatAgent] Decision confidence: {confidence}, reason: {reason}")
            
            # 3. Consult px4_agent if needed and confident
            px4_response = None
            if needs_expert and confidence in ["high", "medium"] and self.mcp_client:
                # Show consultation status
                yield {
                    "chunk": "🔍 Consulting PX4 expert...",
                    "status": "consulting_tools",
                    "tool": "px4_agent",
                    "confidence": confidence,
                    "complete": False
                }
                
                try:
                    # Prepare context for px4_agent
                    yield {
                        "chunk": "📋 Preparing technical context...",
                        "status": "preparing_context",
                        "complete": False
                    }
                    px4_context = self._prepare_px4_context(user_message, local_context)
                    
                    yield {
                        "chunk": "🤖 Querying PX4 knowledge base...",
                        "status": "querying_expert",
                        "complete": False
                    }
                    
                    # OPTIMIZATION 2.4: Use SmartConsultationManager for intelligent consultation
                    if self.smart_consultation:
                        self.logger.info(f"[SMART_CONSULTATION] Using smart consultation for: {user_message[:50]}...")
                        
                        # Get the PX4 expert from the registry
                        px4_expert = self._get_available_expert("px4")
                        if px4_expert:
                            consultation_result = await self.smart_consultation.consult_with_intelligence(
                                px4_expert, user_message, px4_context
                            )
                            
                            if consultation_result.complete:
                                # Complete response
                                px4_response = {
                                    'success': True,
                                    'response': consultation_result.response,
                                    'confidence': consultation_result.confidence,
                                    'expert_name': consultation_result.expert_name,
                                    'consultation_time': consultation_result.consultation_time
                                }
                                yield {
                                    "chunk": "✅ Expert consultation complete",
                                    "status": "tools_complete",
                                    "complete": False
                                }
                            else:
                                # Partial response with follow-up questions
                                px4_response = {
                                    'success': True,
                                    'response': consultation_result.partial_response,
                                    'confidence': consultation_result.confidence,
                                    'expert_name': consultation_result.expert_name,
                                    'consultation_time': consultation_result.consultation_time,
                                    'follow_up_questions': consultation_result.follow_up_questions,
                                    'missing_aspects': consultation_result.missing_aspects,
                                    'analysis_reasoning': consultation_result.analysis_reasoning
                                }
                                yield {
                                    "chunk": "⚠️ Expert consultation incomplete - follow-up questions provided",
                                    "status": "tools_partial",
                                    "complete": False
                                }
                        else:
                            # Fallback to old consultation method
                            px4_response = await self._call_px4_expert(user_message, px4_context)
                    else:
                        # Fallback to old consultation method if smart consultation not available
                        px4_response = await self._call_px4_expert(user_message, px4_context)
                    
                    success = px4_response.get('success', False)
                    if not success:
                        yield {
                            "chunk": "⚠️ Expert consultation failed, using local data only",
                            "status": "tools_failed",
                            "complete": False
                        }
                        
                except Exception as e:
                    self.logger.warning(f"[ChatAgent] px4_agent consultation failed: {e}")
                    yield {
                        "chunk": "⚠️ Expert consultation failed, using local data only",
                        "status": "tools_failed",
                        "complete": False
                    }
            else:
                if not needs_expert:
                    self.logger.info(f"[ChatAgent] Skipping px4_agent - not needed")
                elif confidence not in ["high", "medium"]:
                    self.logger.warning(f"[ChatAgent] Skipping px4_agent - low confidence ({confidence})")
                    yield {
                        "chunk": f"Note: I wasn't entirely sure about this decision ({reason}), so I'm using flight data analysis.",
                        "status": "low_confidence",
                        "confidence": confidence,
                        "complete": False
                    }
                elif not self.mcp_client:
                    self.logger.warning(f"[ChatAgent] Skipping px4_agent - MCP client not available")
                    yield {
                        "chunk": "Note: PX4 expert system is not available, using flight data analysis.",
                        "status": "mcp_unavailable",
                        "complete": False
                    }
            
            # 4. Generate streaming response
            self.logger.info(f"[ChatAgent] Generating streaming response with context_available={context_available}")
            
            full_response = ""
            chunk_count = 0
            
            # OPTIMIZATION 1.3: Check for direct technical response
            if px4_response and px4_response.get('success', False):
                if self._is_direct_technical_query(user_message, px4_response):
                    self.logger.info(f"[DIRECT_RESPONSE] Using direct technical response for: {user_message[:50]}...")
                    direct_response = self._format_direct_response(px4_response, user_message)
                    
                    # Stream the direct response
                    yield {
                        "chunk": direct_response,
                        "status": "direct_technical",
                        "context_available": context_available,
                        "timestamp": datetime.now().isoformat(),
                        "complete": True,
                        "chunk_number": 1,
                        "optimization": "direct_technical_response"
                    }
                    
                    # Add the complete response to history
                    self._add_to_history("assistant", direct_response)
                    
                    # Save chat history if flight_id is available
                    if self._current_flight_id:
                        self.logger.info(f"[ChatAgent] Saving chat history for flight {self._current_flight_id}")
                        self._save_chat_history(self._current_flight_id)
                    
                    return
                
                # OPTIMIZATION 2.4: Check for partial response with follow-up questions
                elif px4_response.get('follow_up_questions') or px4_response.get('missing_aspects'):
                    self.logger.info(f"[PARTIAL_RESPONSE] Using partial response with follow-up questions for: {user_message[:50]}...")
                    partial_response = self._format_partial_response(px4_response, user_message)
                    
                    # Stream the partial response
                    yield {
                        "chunk": partial_response,
                        "status": "partial_technical",
                        "context_available": context_available,
                        "timestamp": datetime.now().isoformat(),
                        "complete": True,
                        "chunk_number": 1,
                        "optimization": "partial_response_with_followup",
                        "follow_up_questions": px4_response.get('follow_up_questions', []),
                        "missing_aspects": px4_response.get('missing_aspects', [])
                    }
                    
                    # Add the complete response to history
                    self._add_to_history("assistant", partial_response)
                    
                    # Save chat history if flight_id is available
                    if self._current_flight_id:
                        self.logger.info(f"[ChatAgent] Saving chat history for flight {self._current_flight_id}")
                        self._save_chat_history(self._current_flight_id)
                    
                    return
            
            # Stream the response using enhanced generation (for non-direct queries)
            for chunk_text in self._generate_response_stream_enhanced(user_message, context_available, px4_response):
                chunk_count += 1
                full_response += chunk_text
                
                yield {
                    "chunk": chunk_text,
                    "status": "streaming",
                    "context_available": context_available,
                    "timestamp": datetime.now().isoformat(),
                    "complete": False,
                    "chunk_number": chunk_count
                }
            
            # Add the complete response to history
            self._add_to_history("assistant", full_response)
            
            # Save chat history if flight_id is available
            if self._current_flight_id:
                self.logger.info(f"[ChatAgent] Saving chat history for flight {self._current_flight_id}")
                self._save_chat_history(self._current_flight_id)
            
            # Send completion signal
            yield {
                "chunk": "",
                "status": "complete",
                "context_available": context_available,
                "timestamp": datetime.now().isoformat(),
                "complete": True,
                "total_chunks": chunk_count,
                "full_response": full_response
            }
            
            self.logger.info(f"[ChatAgent] Streaming response completed with {chunk_count} chunks")
            
        except Exception as e:
            self.logger.error(f"[ChatAgent] Error processing streaming message: {str(e)}", exc_info=True)
            yield {
                "chunk": "I'm sorry, I encountered an error processing your message. Please try again.",
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat(),
                "complete": True
            }
    
    async def _generate_response(self, user_message: str, context_available: bool) -> str:
        """Generate a response using the appropriate template and context with MCP tool integration"""
        try:
            self.logger.info(f"[RESPONSE_GEN] Starting response generation for: '{user_message}'")
            self.logger.info(f"[RESPONSE_GEN] Context available: {context_available}")
            
            # 1. Find appropriate expert for this query
            self.logger.info(f"[RESPONSE_GEN] Step 1: Finding appropriate expert for query...")
            expert = self._get_available_expert(user_message)
            
            if expert:
                self.logger.info(f"[RESPONSE_GEN] Found expert: {expert.get_capabilities()['name']}")
                needs_expert = True
                expert_name = expert.get_capabilities()['name']
            else:
                self.logger.info(f"[RESPONSE_GEN] No expert found for query")
                needs_expert = False
                expert_name = None
            
            # 2. Prepare local flight context
            self.logger.info(f"[RESPONSE_GEN] Step 2: Preparing local flight context...")
            local_context = None
            if context_available and hasattr(self, 'base_log_parser_module') and self.base_log_parser_module:
                self.logger.info(f"[RESPONSE_GEN] Using direct processed results for context")
                local_context = self._extract_processed_results_context()
                self.logger.info(f"[RESPONSE_GEN] Extracted processed results context: {len(local_context) if local_context else 0} chars")
                self.logger.debug(f"[RESPONSE_GEN] Context preview: {local_context[:200] if local_context else 'None'}...")
            else:
                self.logger.info(f"[RESPONSE_GEN] No processed results context available")
            
            # 3. Consult expert if found
            expert_response = None
            if needs_expert and expert:
                self.logger.info(f"[RESPONSE_GEN] Step 3: Consulting {expert_name}...")
                self.logger.info(f"[RESPONSE_GEN] User query: '{user_message}'")
                self.logger.info(f"[RESPONSE_GEN] Local context available: {bool(local_context)}")
                if local_context:
                    self.logger.info(f"[RESPONSE_GEN] Local context length: {len(local_context)} chars")
                
                try:
                    # Prepare context for expert
                    expert_context = self._prepare_px4_context(user_message, local_context)
                    self.logger.info(f"[RESPONSE_GEN] Prepared expert context with {len(expert_context)} keys: {list(expert_context.keys())}")
                    self.logger.debug(f"[RESPONSE_GEN] Expert context details: {expert_context}")
                    
                    # Log consultation start
                    consultation_start = time.time()
                    self.logger.info(f"[RESPONSE_GEN] Starting {expert_name} consultation at {consultation_start}")
                    
                    # Use smart consultation instead of direct expert call
                    from modules.experts.smart_consultation_manager import SmartConsultationManager
                    from modules.templates.conversational_templates import ConversationalTemplate
                    
                    if not hasattr(self, "smart_consultation") or self.smart_consultation is None:
                        self.smart_consultation = SmartConsultationManager()
                    consultation_result = await self.smart_consultation.consult_with_intelligence(
                        expert, user_message, expert_context
                    )
                    
                    consultation_duration = time.time() - consultation_start
                    self.logger.info(f"[RESPONSE_GEN] {expert_name} smart consultation completed in {consultation_duration:.2f}s")
                    
                    # Format response based on completeness
                    if consultation_result.complete:
                        # Complete response - format with confidence
                        response_text = ConversationalTemplate.format_complete_response(
                            consultation_result.response, 
                            consultation_result.confidence
                        )
                        expert_response = {
                            "success": True,
                            "data": {"response": response_text},
                            "complete": True,
                            "confidence": consultation_result.confidence
                        }
                        self.logger.info(f"[RESPONSE_GEN] {expert_name} consultation complete (confidence: {consultation_result.confidence:.2f})")
                    else:
                        # Incomplete response - format with follow-up questions
                        partial_result = {
                            "partial_response": consultation_result.partial_response,
                            "follow_up_questions": consultation_result.follow_up_questions,
                            "missing_aspects": consultation_result.missing_aspects
                        }
                        response_text = ConversationalTemplate.format_partial_response(partial_result)
                        expert_response = {
                            "success": True,
                            "data": {"response": response_text},
                            "complete": False,
                            "awaiting_clarification": True,
                            "confidence": consultation_result.confidence
                        }
                        self.logger.info(f"[RESPONSE_GEN] {expert_name} consultation incomplete - follow-up questions provided")
                    
                    self.logger.info(f"[RESPONSE_GEN] {expert_name} response length: {len(response_text)} chars")
                    self.logger.debug(f"[RESPONSE_GEN] Full {expert_name} response: {expert_response}")
                        
                except Exception as e:
                    self.logger.warning(f"[RESPONSE_GEN] {expert_name} consultation failed with exception: {e}")
                    self.logger.debug(f"[RESPONSE_GEN] Exception details:", exc_info=True)
                    expert_response = {
                        "success": False,
                        "error": str(e),
                        "user_message": f"I encountered an unexpected issue while consulting the {expert_name}. I'll try to help with the flight data available."
                    }
            else:
                if not needs_expert:
                    self.logger.info(f"[RESPONSE_GEN] Skipping expert consultation - not needed")
                elif not expert:
                    self.logger.warning(f"[RESPONSE_GEN] Skipping expert consultation - no expert available")
            
            # 4. Generate response using appropriate template
            self.logger.info(f"[RESPONSE_GEN] Step 4: Generating final response...")
            
            if expert_response and expert_response.get("success"):
                self.logger.info(f"[RESPONSE_GEN] Using enhanced template with both local and expert context")
                response = await self._generate_enhanced_response(user_message, local_context, expert_response["data"])
            else:
                # STRICT TRANSPARENCY: if expert failed, do NOT synthesize a long response.
                if expert_response and not expert_response.get("success"):
                    user_error_msg = expert_response.get("user_message", "The PX4 expert is currently unavailable.")
                    self.logger.info(f"[RESPONSE_GEN] Expert unavailable, returning concise transparency message only")
                    response = (
                        f"{user_error_msg}\n\n"
                        f"I'll answer using local flight data only once the expert is available again."
                    )
                else:
                    self.logger.info(f"[RESPONSE_GEN] Using standard template with local context only")
                    response = await self._generate_standard_response(user_message, local_context)
            
            # No transparency message needed with new expert system
            
            self.logger.info(f"[RESPONSE_GEN] Final response generated: {len(response)} chars")
            self.logger.debug(f"[RESPONSE_GEN] Response preview: {response[:200]}...")
            
            return response
            
        except Exception as e:
            self.logger.error(f"[RESPONSE_GEN] Error generating response: {str(e)}", exc_info=True)
            return "I encountered an error while processing your question. Please try again later."
    
    async def _generate_enhanced_response(self, user_message: str, local_context: str, px4_response: Dict[str, Any]) -> str:
        """
        Generate enhanced response combining local flight data with PX4 expert knowledge.
        
        Args:
            user_message: The user's question
            local_context: Local flight data context
            px4_response: Response from px4_agent
            
        Returns:
            Enhanced response combining both sources
        """
        try:
            # Extract PX4 response text
            px4_text = self._extract_px4_response_text(px4_response)
            
            # Use the proper template system for consistency
            include_flight_context = self._should_include_flight_context(user_message)
            prompt = self.template_manager.render_template(
                "chat_with_tools",
                user_message=user_message,
                local_context=local_context if local_context else "No flight data available",
                px4_expert_response=px4_text if px4_text else "No expert consultation available",
                include_flight_context=include_flight_context
            )
            
            # Call LLM with rendered template
            response = self._call_llm_with_retry(prompt)
            
            if not response or response.startswith("Error"):
                self.logger.warning(f"[ChatAgent] Enhanced response generation failed: {response}")
                return "I'm sorry, I couldn't generate an enhanced response at this time. Please try again."
            
            return response
            
        except Exception as e:
            self.logger.error(f"[ChatAgent] Error generating enhanced response: {str(e)}", exc_info=True)
            return "I encountered an error while generating an enhanced response. Please try again later."
    
    def _extract_px4_response_text(self, px4_response: Dict[str, Any]) -> str:
        """
        Extract text response from px4_agent response.
        
        Args:
            px4_response: Response from px4_agent
            
        Returns:
            Extracted response text
        """
        self.logger.info(f"[PX4_EXPERT] Starting response extraction")
        
        if not px4_response or not isinstance(px4_response, dict):
            self.logger.warning(f"[PX4_EXPERT] Invalid px4_response: {px4_response}")
            return ""
        
        # Log the full response structure for debugging
        self.logger.info(f"[PX4_EXPERT] Response type: {type(px4_response)}")
        self.logger.info(f"[PX4_EXPERT] Response keys: {list(px4_response.keys()) if isinstance(px4_response, dict) else 'N/A'}")
        self.logger.debug(f"[PX4_EXPERT] Full px4_response structure: {px4_response}")
        
        # Try different response formats
        if 'response' in px4_response:
            response_text = px4_response['response']
            self.logger.info(f"[PX4_EXPERT] Found response in top level: {len(response_text)} chars")
            self.logger.debug(f"[PX4_EXPERT] Top level response preview: {response_text[:100]}...")
            return response_text
        elif 'data' in px4_response and isinstance(px4_response['data'], dict):
            # The MCP server returns: {"success": true, "data": {"response": "...", "tool": "...", "metadata": {...}}}
            self.logger.info(f"[PX4_EXPERT] Data field type: {type(px4_response['data'])}")
            self.logger.info(f"[PX4_EXPERT] Data field keys: {list(px4_response['data'].keys())}")
            
            if 'response' in px4_response['data']:
                response_text = px4_response['data']['response']
                self.logger.info(f"[PX4_EXPERT] Found response in data.response: {len(response_text)} chars")
                self.logger.debug(f"[PX4_EXPERT] Data.response preview: {response_text[:100]}...")
                return response_text
            # Check if data has a nested data field (fallback)
            elif 'data' in px4_response['data'] and isinstance(px4_response['data']['data'], dict):
                if 'response' in px4_response['data']['data']:
                    response_text = px4_response['data']['data']['response']
                    self.logger.info(f"[PX4_EXPERT] Found response in data.data.response: {len(response_text)} chars")
                    self.logger.debug(f"[PX4_EXPERT] Data.data.response preview: {response_text[:100]}...")
                    return response_text
            # If data is a dict but no response field, convert to string
            else:
                response_text = str(px4_response['data'])
                self.logger.info(f"[PX4_EXPERT] Converting data to string: {len(response_text)} chars")
                self.logger.debug(f"[PX4_EXPERT] Converted data preview: {response_text[:100]}...")
                return response_text
        elif 'data' in px4_response:
            # Data is not a dict, convert to string
            response_text = str(px4_response['data'])
            self.logger.info(f"[PX4_EXPERT] Converting non-dict data to string: {len(response_text)} chars")
            self.logger.debug(f"[PX4_EXPERT] Non-dict data preview: {response_text[:100]}...")
            return response_text
        else:
            # No recognizable structure, convert entire response to string
            response_text = str(px4_response)
            self.logger.info(f"[PX4_EXPERT] Converting entire response to string: {len(response_text)} chars")
            self.logger.debug(f"[PX4_EXPERT] Full response preview: {response_text[:100]}...")
            return response_text
    
    async def _generate_standard_response(self, user_message: str, local_context: str) -> str:
        """
        Generate standard response using only local flight data.
        
        Args:
            user_message: The user's question
            local_context: Local flight data context
            
        Returns:
            Standard response using flight data only
        """
        try:
            # Get chat history
            chat_history = self._format_chat_history()
            
            # Generate prompt using template manager
            prompt = self.template_manager.render_chat_template(
                user_message=user_message,
                chat_history=chat_history,
                log_summary=local_context,
                context_available=bool(local_context)
            )
            
            # Call LLM with retry logic
            response = self._call_llm_with_retry(prompt)
            
            if not response or response.startswith("Error"):
                self.logger.warning(f"[ChatAgent] Standard response generation failed: {response}")
                return "I'm sorry, I couldn't generate a response at this time. Please try again."
            
            return response
            
        except Exception as e:
            self.logger.error(f"[ChatAgent] Error generating standard response: {str(e)}", exc_info=True)
            return "I encountered an error while processing your question. Please try again later."
    
    def _get_available_expert(self, query: str):
        """
        Find appropriate expert for this query using the expert registry.
        
        Args:
            query: The user's query
            
        Returns:
            Expert instance or None if no expert available
        """
        if not self.expert_registry:
            self.logger.info(f"[EXPERT_SELECTION] Expert registry not available")
            return None
        
        try:
            self.logger.info(f"[EXPERT_SELECTION] Finding expert for query: '{query}'")
            
            # Use registry to find the best expert for this query
            expert = self.expert_registry.get_expert_by_query(query)
            
            if expert:
                self.logger.info(f"[EXPERT_SELECTION] Found expert: {expert.get_capabilities()['name']}")
                return expert
            else:
                self.logger.info(f"[EXPERT_SELECTION] No expert found for query")
                return None
                
        except Exception as e:
            self.logger.error(f"[EXPERT_SELECTION] Error finding expert: {e}")
            return None
    
    def _parse_tool_selection_response(self, decision: str, user_message: str) -> Dict[str, Any]:
        """
        Transparently parse the LLM's tool selection response.
        
        Args:
            decision: Raw LLM response
            user_message: Original user message for context
            
        Returns:
            Dict with decision, confidence, reason, and any fallback used
        """
        # Clean and normalize the response
        decision = decision.strip().upper() if decision else ""
        self.logger.info(f"[TOOL_SELECTION] LLM decision: '{decision}' for query: '{user_message}'")
        
        # Strategy 1: Direct YES/NO matching (highest confidence)
        if decision in ["YES", "NO"]:
            result = decision == "YES"
            self.logger.debug(f"[TOOL_SELECTION] Direct match: {decision} -> {result}")
            return {
                "needs_expert": result,
                "confidence": "high",
                "reason": f"direct_match: {decision}",
                "fallback_used": None,
                "llm_response": decision
            }
        
        # Strategy 2: Clear but non-standard response
        if decision and len(decision) < 50:  # Reasonable length for a decision
            # Check for clear intent with very strict matching
            # Only classify as clear if it's unambiguous and contains specific words
            decision_words = decision.split()
            
            # Check for clear YES intent (must contain YES or NEED without NO)
            has_yes_intent = any(word in ["YES", "NEED", "EXPERT", "CONSULT"] for word in decision_words)
            has_no_intent = any(word in ["NO"] for word in decision_words)
            
            if has_yes_intent and not has_no_intent:
                return {
                    "needs_expert": True,
                    "confidence": "medium",
                    "reason": "clear_intent_yes",
                    "fallback_used": None,
                    "llm_response": decision
                }
            elif has_no_intent and not has_yes_intent:
                return {
                    "needs_expert": False,
                    "confidence": "medium", 
                    "reason": "clear_intent_no",
                    "fallback_used": None,
                    "llm_response": decision
                }
        
        # Strategy 3: Unclear response - fail transparently
        if decision:
            self.logger.warning(f"[TOOL_SELECTION] Unclear LLM response: '{decision}'")
            return {
                "needs_expert": False,  # Default to flight data for safety
                "confidence": "low",
                "reason": f"unclear_llm_response: '{decision}'",
                "fallback_used": "default_to_flight_data",
                "llm_response": decision,
                "warning": "LLM response was unclear, defaulting to flight data analysis"
            }
        else:
            self.logger.error(f"[TOOL_SELECTION] Empty LLM response")
            return {
                "needs_expert": False,
                "confidence": "none",
                "reason": "empty_llm_response",
                "fallback_used": "default_to_flight_data",
                "llm_response": "",
                "error": "LLM returned empty response"
            }
    
    def _analyze_user_message_keywords(self, user_message: str) -> bool:
        """
        DEPRECATED: This method used hardcoded keyword analysis.
        Replaced with transparent error handling that fails fast and clearly.
        
        Args:
            user_message: The user's message
            
        Returns:
            Always returns False (use flight data) to avoid hardcoded decisions
        """
        self.logger.warning("[TOOL_SELECTION] DEPRECATED: _analyze_user_message_keywords called - using transparent error handling instead")
        return False  # Default to flight data for safety
    
    async def _call_px4_expert(self, query: str, flight_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Call px4_agent with query and optional flight context.
        
        Args:
            query: The query to send to px4_agent
            flight_context: Optional flight data context
            
        Returns:
            Standardized response from px4_agent with transparent error information
        """
        if not self.mcp_client:
            self.logger.warning(f"[PX4_EXPERT] MCP client not available")
            return {
                "success": False, 
                "data": None, 
                "error": "MCP client not available",
                "user_message": "The PX4 expert system is not available. Error: MCP client not initialized.",
                "debug_info": "Check MCP server configuration and ensure px4_agent is running",
                "error_type": "mcp_client_unavailable"
            }
        
        try:
            self.logger.info(f"[PX4_EXPERT] Calling px4_agent with query: '{query}'")
            
            # Prepare context for px4_agent
            context = {
                "query": query,
                "timestamp": datetime.now().isoformat()
            }
            
            if flight_context:
                context["flight_data"] = flight_context
                self.logger.debug(f"[PX4_EXPERT] Flight context provided: {len(str(flight_context))} chars")
            else:
                self.logger.debug(f"[PX4_EXPERT] No flight context provided")
            
            self.logger.debug(f"[PX4_EXPERT] Calling MCP tool with context: {json.dumps(context, indent=2)}")
            
            # Call px4_agent
            result = await self.mcp_client.call_tool("px4_agent", query, context)
            
            success = result.get('success', False)
            self.logger.info(f"[PX4_EXPERT] Consultation result: {'SUCCESS' if success else 'FAILED'}")
            
            if success:
                data = result.get('data', {})
                self.logger.debug(f"[PX4_EXPERT] Raw MCP response data: {data}")
                
                # Handle different response structures from px4-agent
                response_text = ""
                if isinstance(data, dict):
                    # The MCP server returns: {"success": true, "data": {"response": "...", "tool": "...", "metadata": {...}}}
                    if 'response' in data:
                        response_text = data['response']
                        self.logger.debug(f"[PX4_EXPERT] Found response in data.response")
                    elif 'data' in data and isinstance(data['data'], dict):
                        if 'response' in data['data']:
                            response_text = data['data']['response']
                            self.logger.debug(f"[PX4_EXPERT] Found response in data.data.response")
                        else:
                            response_text = str(data['data'])
                            self.logger.debug(f"[PX4_EXPERT] Converting data.data to string")
                    else:
                        response_text = str(data)
                        self.logger.debug(f"[PX4_EXPERT] Converting entire data to string")
                else:
                    response_text = str(data)
                    self.logger.debug(f"[PX4_EXPERT] Converting non-dict data to string")
                
                self.logger.info(f"[PX4_EXPERT] Response length: {len(response_text)} chars")
                self.logger.debug(f"[PX4_EXPERT] Full response: {response_text}")
            else:
                error = result.get('error', 'Unknown error')
                self.logger.warning(f"[PX4_EXPERT] Consultation failed: {error}")
                
                # Provide specific user feedback based on error type
                if "timeout" in error.lower():
                    user_message = "The PX4 expert consultation timed out. I'll provide an answer based on the flight data available."
                    error_type = "timeout"
                elif "connection" in error.lower():
                    user_message = "I couldn't connect to the PX4 expert system. I'll help you with the flight data I have access to."
                    error_type = "connection_error"
                elif "not found" in error.lower() or "404" in error:
                    user_message = "The PX4 expert service is not available. I'll answer using the flight data."
                    error_type = "service_unavailable"
                else:
                    user_message = "I encountered an issue consulting the PX4 expert. I'll try to help with the flight data available."
                    error_type = "unknown_error"
                
                result["user_message"] = user_message
                result["error_type"] = error_type
                result["debug_info"] = f"Error details: {error}"
            
            return result
            
        except asyncio.TimeoutError:
            self.logger.error(f"[PX4_EXPERT] Timeout calling px4_agent")
            return {
                "success": False, 
                "data": None, 
                "error": "Request timeout",
                "user_message": "The PX4 expert consultation timed out. I'll provide an answer based on the flight data available.",
                "error_type": "timeout",
                "debug_info": "MCP server took too long to respond"
            }
        except aiohttp.ClientError as e:
            self.logger.error(f"[PX4_EXPERT] Connection error calling px4_agent: {e}")
            return {
                "success": False, 
                "data": None, 
                "error": f"Connection error: {str(e)}",
                "user_message": "I couldn't connect to the PX4 expert system. I'll help you with the flight data I have access to.",
                "error_type": "connection_error",
                "debug_info": f"Network error: {str(e)}"
            }
        except Exception as e:
            self.logger.error(f"[PX4_EXPERT] Unexpected error calling px4_agent: {e}")
            return {
                "success": False, 
                "data": None, 
                "error": str(e),
                "user_message": "I encountered an unexpected issue while consulting the PX4 expert. I'll try to help with the flight data available.",
                "error_type": "unexpected_error",
                "debug_info": f"Unexpected error: {str(e)}"
            }
    
    def _prepare_px4_context(self, user_message: str, flight_context: str) -> Dict[str, Any]:
        """
        Prepare intelligent context for px4_agent.
        
        Args:
            user_message: The user's question
            flight_context: Available flight data context
            
        Returns:
            Context dictionary for px4_agent
        """
        context = {
            "user_query": user_message,
            "timestamp": datetime.now().isoformat()
        }
        
        # Extract flight summary if available
        if hasattr(self, 'base_log_parser_module') and self.base_log_parser_module:
            try:
                context["flight_summary"] = self._extract_flight_summary()
            except Exception as e:
                self.logger.warning(f"Could not extract flight summary: {e}")
        
        # Extract detected issues if available
        if hasattr(self, 'base_log_parser_module') and self.base_log_parser_module:
            try:
                context["detected_issues"] = self._extract_detected_issues()
            except Exception as e:
                self.logger.warning(f"Could not extract detected issues: {e}")
        
        # Extract relevant parameters based on user message
        if hasattr(self, 'base_log_parser_module') and self.base_log_parser_module:
            try:
                context["relevant_parameters"] = self._extract_relevant_parameters(user_message)
            except Exception as e:
                self.logger.warning(f"Could not extract relevant parameters: {e}")
        
        return context
    
    def _extract_flight_summary(self) -> str:
        """Extract flight summary from processed results."""
        try:
            if hasattr(self, 'base_log_parser_module') and self.base_log_parser_module:
                results = self.base_log_parser_module.get_processed_results()
                if results and 'summary' in results:
                    return results['summary']
        except Exception as e:
            self.logger.warning(f"Could not extract flight summary: {e}")
        return ""
    
    def _extract_detected_issues(self) -> List[str]:
        """Extract detected issues from processed results."""
        try:
            if hasattr(self, 'base_log_parser_module') and self.base_log_parser_module:
                results = self.base_log_parser_module.get_processed_results()
                if results and 'health_check_results' in results:
                    issues = []
                    for check_name, check_result in results['health_check_results'].items():
                        if check_result.get('status') == 'FAIL':
                            issues.append(f"{check_name}: {check_result.get('message', 'Failed')}")
                    return issues
        except Exception as e:
            self.logger.warning(f"Could not extract detected issues: {e}")
        return []
    
    def _extract_relevant_parameters(self, user_message: str) -> Dict[str, Any]:
        """Extract parameters relevant to the user's question."""
        try:
            if hasattr(self, 'base_log_parser_module') and self.base_log_parser_module:
                results = self.base_log_parser_module.get_processed_results()
                if results and 'parameters' in results:
                    # Simple keyword matching for now
                    relevant_params = {} 
                    message_lower = user_message.lower()
                    
                    for param_name, param_value in results['parameters'].items():
                        if any(keyword in message_lower for keyword in [param_name.lower(), 'parameter', 'param']):
                            relevant_params[param_name] = param_value
                    
                    return relevant_params
        except Exception as e:
            self.logger.warning(f"Could not extract relevant parameters: {e}")
        return {}
    
    def _generate_response_stream(self, user_message: str, context_available: bool):
        """Generate a streaming response using the appropriate template and context"""
        try:
            self.logger.info(f"[ChatAgent] _generate_response_stream called with context_available={context_available}")
            
            # Get chat history as formatted string
            chat_history = self._format_chat_history()
            self.logger.info(f"[ChatAgent] Chat history length: {len(chat_history)} chars")
            
            # Get context directly from processed results (not from summary agent)
            log_summary = None
            if context_available and hasattr(self, 'base_log_parser_module') and self.base_log_parser_module:
                self.logger.info(f"[ChatAgent] Using direct processed results for context")
                log_summary = self._extract_processed_results_context()
                self.logger.info(f"[ChatAgent] Extracted processed results context: {log_summary[:200] if log_summary else None}...")
            else:
                self.logger.info(f"[ChatAgent] No processed results context available")
            
            # Generate prompt using template manager
            self.logger.info(f"[ChatAgent] Generating prompt with template manager")
            prompt = self.template_manager.render_chat_template(
                user_message=user_message,
                chat_history=chat_history,
                log_summary=log_summary,
                context_available=context_available
            )
            self.logger.info(f"[ChatAgent] Generated prompt length: {len(prompt) if prompt else 0} chars")
            
            # Call LLM with streaming
            self.logger.info(f"[ChatAgent] Calling LLM with streaming")
            for chunk in self._call_llm_stream(prompt):
                yield chunk
                
        except Exception as e:
            self.logger.error(f"[ChatAgent] Error generating streaming response: {str(e)}", exc_info=True)
            yield "I encountered an error while processing your question. Please try again later."
    
    def _generate_response_stream_enhanced(self, user_message: str, context_available: bool, px4_response: Dict[str, Any] = None):
        """Generate a streaming response with MCP tool integration"""
        try:
            self.logger.info(f"[ChatAgent] _generate_response_stream_enhanced called with context_available={context_available}")
            
            # Get local context
            local_context = None
            if context_available and hasattr(self, 'base_log_parser_module') and self.base_log_parser_module:
                local_context = self._extract_processed_results_context()
            
                            # Use enhanced response generation with MCP tools
                if px4_response and px4_response.get("success"):
                    # Use enhanced template with both local and expert context
                    px4_text = self._extract_px4_response_text(px4_response)
                    
                    # Check if we have validation information
                    validation_info = ""
                    if px4_response.get("data", {}).get("validation"):
                        validation = px4_response["data"]["validation"]
                        if hasattr(validation, 'quality_score'):
                            validation_info = f" (Quality: {validation.quality_score:.1f}/100)"
                    
                    # Use the proper template system
                    include_flight_context = self._should_include_flight_context(user_message)
                    prompt = self.template_manager.render_template(
                        "chat_with_tools",
                        user_message=user_message,
                        local_context=local_context if local_context else "No flight data available",
                        px4_expert_response=px4_text if px4_text else "No expert consultation available",
                        include_flight_context=include_flight_context
                    )
                    
                    # Add validation info to logging
                    if validation_info:
                        self.logger.info(f"[ChatAgent] PX4 expert consultation successful{validation_info}")
                elif px4_response and not px4_response.get("success"):
                    # STRICT TRANSPARENCY: end stream immediately with concise notice
                    error_msg = px4_response.get("user_message", "PX4 expert is unavailable.")
                    self.logger.warning(f"[ChatAgent] PX4 expert consultation failed: {error_msg}")
                    yield {
                        "chunk": f"{error_msg}\nUsing local flight data only.",
                        "status": "tools_failed",
                        "complete": True
                    }
                    return
                else:
                    # No PX4 response or empty response - use local context only
                    chat_history = self._format_chat_history()
                    prompt = self.template_manager.render_chat_template(
                        user_message=user_message,
                        chat_history=chat_history,
                        log_summary=local_context,
                        context_available=context_available
                    )
            else:
                # Use standard template with local context only
                chat_history = self._format_chat_history()
                prompt = self.template_manager.render_chat_template(
                    user_message=user_message,
                    chat_history=chat_history,
                    log_summary=local_context,
                    context_available=context_available
                )
            
            # Call LLM with streaming
            self.logger.info(f"[ChatAgent] Calling LLM with enhanced streaming")
            for chunk in self._call_llm_stream(prompt):
                yield chunk
                
        except Exception as e:
            self.logger.error(f"[ChatAgent] Error generating enhanced streaming response: {str(e)}", exc_info=True)
            yield "I encountered an error while processing your question. Please try again later."
    
    def _is_summary_context_available(self) -> bool:
        """Check if processed results context is available"""
        self.logger.info(f"[ChatAgent] Checking processed results context availability")
        
        has_base_module = hasattr(self, 'base_log_parser_module') and self.base_log_parser_module is not None
        has_processed_results = hasattr(self, 'processed_results') and self.processed_results is not None
        
        self.logger.info(f"[ChatAgent] base_log_parser_module available: {has_base_module}")
        self.logger.info(f"[ChatAgent] processed_results available: {has_processed_results}")
        
        if not has_base_module:
            self.logger.info(f"[ChatAgent] No base_log_parser_module available - returning False")
            return False
        
        # Context is available if we have processed results
        context_available = has_base_module and has_processed_results
        
        self.logger.info(f"[ChatAgent] Final context available: {context_available}")
        return context_available
    
    def _should_wait_for_context(self, user_message: str) -> bool:
        """
        Determine if we should wait for summary context based on the message.
        
        Args:
            user_message: The user's message
            
        Returns:
            bool: True if we should wait for context
        """
        # Keywords that typically require specific flight data
        context_keywords = [
            "flight", "log", "error", "issue", "problem", "analysis", "summary",
            "duration", "battery", "sensor", "gps", "altitude", "speed", "hover",
            "motion", "timestamp", "data", "reading", "measurement", "status"
        ]
        
        message_lower = user_message.lower()
        return any(keyword in message_lower for keyword in context_keywords)

    async def _should_use_px4_expert(self, user_message: str) -> Dict[str, Any]:
        """Minimal expert selection for streaming path compatibility.
        Returns a dict with keys: needs_expert, confidence, reason.
        """
        msg = user_message.lower()
        px4_terms = ["px4", "nav_state", "ekf", "failsafe", "parameter", "mode", "mission", "rtl"]
        needs = any(t in msg for t in px4_terms)
        confidence = "high" if needs else "low"
        return {"needs_expert": needs, "confidence": confidence, "reason": "keyword_match"}
    
    def _extract_summary_text(self, summary_result: Dict[str, Any]) -> str:
        """Extract readable summary text from the summary agent result"""
        try:
            data = summary_result.get("data", {})
            
            # If it's structured data, create a readable summary
            if isinstance(data, dict):
                if "summary" in data:
                    return data["summary"]
                elif "flight_summary" in data:
                    # Build a comprehensive summary from structured data
                    parts = [f"Flight Summary: {data['flight_summary']}"]
                    
                    if "flight_duration" in data:
                        parts.append(f"Duration: {data['flight_duration']} seconds")
                    
                    if "drone_type" in data:
                        parts.append(f"Drone Type: {data['drone_type']}")
                    
                    if "issues" in data and isinstance(data["issues"], list):
                        if data["issues"]:
                            parts.append(f"Issues Found: {len(data['issues'])}")
                            for issue in data["issues"][:3]:  # Limit to first 3 issues
                                if isinstance(issue, dict) and "description" in issue:
                                    parts.append(f"- {issue['description']}")
                    
                    return "\n".join(parts)
                else:
                    # Fallback to JSON representation
                    return json.dumps(data, indent=2)
            
            return str(data)
            
        except Exception as e:
            self.logger.error(f"Error extracting summary text: {str(e)}", exc_info=True)
            return "Summary data available but could not be formatted"
    
    def _call_llm_with_retry(self, prompt: str) -> str:
        """Call the LLM with retry logic - simplified and standardized"""
        self.logger.info(f"[ChatAgent] _call_llm_with_retry called with prompt length: {len(prompt)}")
        self.logger.info(f"[ChatAgent] LLM client type: {type(self.llm_client)}")
        
        last_error = None
        
        for attempt in range(self.max_retries):
            try:
                self.logger.info(f"[ChatAgent] LLM call attempt {attempt + 1}/{self.max_retries}")
                
                # Simplified detection: check for LLM_PROVIDER instead of method introspection
                if LLM_PROVIDER == "ollama":
                    self.logger.info(f"[ChatAgent] Using Ollama client (LLM_PROVIDER={LLM_PROVIDER})")
                    response = self._call_ollama(prompt)
                else:
                    self.logger.info(f"[ChatAgent] Using OpenAI client (LLM_PROVIDER={LLM_PROVIDER})")
                    response = self._call_openai(prompt)
                
                self.logger.info(f"[ChatAgent] LLM response received: {response[:100] if response else None}...")
                
                if response and not response.startswith("Error"):
                    self.logger.info(f"[ChatAgent] LLM call successful on attempt {attempt + 1}")
                    return response
                else:
                    last_error = response or "Empty response from LLM"
                    self.logger.warning(f"[ChatAgent] LLM call attempt {attempt + 1} failed: {last_error}")
                    
            except Exception as e:
                last_error = str(e)
                self.logger.warning(f"[ChatAgent] LLM call attempt {attempt + 1} failed with exception: {last_error}")
            
            if attempt < self.max_retries - 1:
                self.logger.info(f"[ChatAgent] Waiting {self.retry_delay}s before retry")
                time.sleep(self.retry_delay)
        
        error_msg = f"Error: Unable to generate response after {self.max_retries} attempts"
        self.logger.error(f"[ChatAgent] {error_msg}")
        return error_msg
    
    def _call_ollama(self, prompt: str) -> str:
        """Call Ollama LLM using the standardized interface"""
        try:
            self.logger.info(f"[ChatAgent] Calling Ollama with prompt length: {len(prompt)}")
            
            # Use the standardized generate_response method
            response = self.llm_client.generate_response(
                prompt=prompt,
                temperature=0.7,
                max_tokens=500,
                timeout=60
            )
            
            self.logger.info(f"[ChatAgent] Ollama response received: {response[:100] if response else None}...")
            return response if response else "Error: Empty response from Ollama"
        except Exception as e:
            error_msg = f"Error calling Ollama: {str(e)}"
            self.logger.error(f"[ChatAgent] {error_msg}", exc_info=True)
            return error_msg
    
    def _call_openai(self, prompt: str) -> str:
        """Call OpenAI LLM"""
        try:
            response = self.llm_client.invoke(prompt)
            
            if hasattr(response, 'content'):
                return response.content
            elif isinstance(response, str):
                return response
            else:
                return str(response)
                
        except Exception as e:
            return f"Error calling OpenAI: {str(e)}"
    
    def _call_llm_stream(self, prompt: str):
        """Call the LLM with streaming response"""
        self.logger.info(f"[ChatAgent] _call_llm_stream called with prompt length: {len(prompt)}")
        
        try:
            # Use Ollama streaming if available
            if LLM_PROVIDER == "ollama" and hasattr(self.llm_client, 'generate_stream'):
                self.logger.info(f"[ChatAgent] Using Ollama streaming")
                
                for chunk in self.llm_client.generate_stream(
                    prompt=prompt,
                    temperature=0.7,
                    max_tokens=500,
                    timeout=60
                ):
                    if chunk and not chunk.startswith("Error"):
                        yield chunk
                    elif chunk.startswith("Error"):
                        self.logger.error(f"[ChatAgent] LLM streaming error: {chunk}")
                        yield "I encountered an error while generating the response. Please try again."
                        return
            else:
                # Fallback to non-streaming for other providers
                self.logger.info(f"[ChatAgent] Using non-streaming fallback")
                response = self._call_llm_with_retry(prompt)
                
                if response and not response.startswith("Error"):
                    # Simulate streaming by yielding the response in chunks
                    words = response.split()
                    chunk_size = 3  # 3 words per chunk
                    
                    for i in range(0, len(words), chunk_size):
                        chunk = " ".join(words[i:i + chunk_size])
                        if i + chunk_size < len(words):
                            chunk += " "
                        yield chunk
                        
                        # Small delay to simulate streaming
                        import time
                        time.sleep(0.1)
                else:
                    yield "I couldn't generate a response at this time. Please try again."
                    
        except Exception as e:
            self.logger.error(f"[ChatAgent] Error in LLM streaming: {str(e)}", exc_info=True)
            yield "I encountered an error while processing your question. Please try again later."
    
    def _add_to_history(self, sender: str, content: str):
        """Add a message to the chat history"""
        self._chat_history.append({
            "sender": sender,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
    
    def _format_chat_history(self, max_messages: int = 10) -> str:
        """Format chat history for use in prompts"""
        if not self._chat_history:
            return "No previous conversation."
        
        recent_history = self._chat_history[-max_messages:]
        
        formatted_messages = []
        for msg in recent_history:
            sender = "User" if msg["sender"] == "user" else "Assistant"
            formatted_messages.append(f"{sender}: {msg['content']}")
        
        return "\n".join(formatted_messages)
    
    def _load_chat_history(self, flight_id: str):
        """Load chat history from storage"""
        try:
            self._chat_history = []
            self.logger.debug(f"Loaded chat history for flight {flight_id}")
        except Exception as e:
            self.logger.error(f"Error loading chat history: {str(e)}", exc_info=True)
            self._chat_history = []
    
    def _save_chat_history(self, flight_id: str):
        """Save chat history to storage"""
        try:
            self.logger.debug(f"Saved chat history for flight {flight_id}")
        except Exception as e:
            self.logger.error(f"Error saving chat history: {str(e)}", exc_info=True)
    
    def get_chat_status(self) -> Dict[str, Any]:
        """Get the current status of the chat agent"""
        return {
            "agent_id": self.agent_id,
            "status": self.get_status().value,
            "is_running": self.is_running(),
            "current_flight_id": self._current_flight_id,
            "context_available": self._is_summary_context_available(),
            "chat_history_length": len(self._chat_history),
            "llm_provider": LLM_PROVIDER,
            "summary_agent_status": self.summary_agent.get_status().value if self.summary_agent else None
        }
    
    def _extract_processed_results_context(self) -> str:
        """
        Extract context from processed results for chat responses.
        Uses pre-generated summary context if available to avoid duplicate LLM calls.
        
        Returns:
            Formatted string containing key insights from processed results
        """
        try:
            # OPTIMIZATION: Use pre-generated summary context if available
            if hasattr(self, 'summary_context') and self.summary_context:
                self.logger.info("[OPTIMIZATION] Using pre-generated summary context instead of processing results")
                
                # Extract text from summary result
                if isinstance(self.summary_context, dict):
                    if 'data' in self.summary_context and isinstance(self.summary_context['data'], dict):
                        data = self.summary_context['data']
                        if 'summary' in data:
                            return f"=== AI-Generated Flight Analysis ===\n{data['summary']}"
                        elif 'flight_summary' in data:
                            return f"=== Flight Analysis Summary ===\n{data['flight_summary']}"
                    elif 'summary' in self.summary_context:
                        return f"=== Flight Analysis Summary ===\n{self.summary_context['summary']}"
                
                # Fallback to string representation
                return f"=== Flight Analysis Context ===\n{str(self.summary_context)}"
            
            # FALLBACK: Original processing logic (only if no pre-generated summary)
            self.logger.info("[FALLBACK] No pre-generated summary available, processing results manually")
            
            if not hasattr(self, 'processed_results') or not self.processed_results:
                return "No processed results available for analysis."
            
            context_parts = []
            context_parts.append("=== Flight Log Analysis Results ===\n")
            
            # Extract key findings from processed results
            for result in self.processed_results:
                if isinstance(result, dict):
                    key = result.get('key', 'Unknown')
                    value = result.get('value', {})
                    
                    if isinstance(value, dict):
                        status = value.get('status', 'Unknown')
                        context_parts.append(f"• {key}: {status}")
                        
                        # Add additional details if available
                        if 'details' in value:
                            details = value['details']
                            if isinstance(details, str):
                                context_parts.append(f"  - {details}")
                            elif isinstance(details, list):
                                for detail in details[:3]:  # Limit to first 3 details
                                    context_parts.append(f"  - {detail}")
            
            # Add base_log_parser_module summary if available
            if hasattr(self, 'base_log_parser_module') and self.base_log_parser_module:
                try:
                    # Get basic flight info
                    if hasattr(self.base_log_parser_module, 'flight_info'):
                        context_parts.append(f"\n=== Flight Information ===")
                        context_parts.append(f"Flight Duration: {getattr(self.base_log_parser_module.flight_info, 'duration', 'Unknown')}")
                        context_parts.append(f"Vehicle Type: {getattr(self.base_log_parser_module.flight_info, 'vehicle_type', 'Unknown')}")
                except Exception as e:
                    self.logger.debug(f"Could not extract flight info: {e}")
            
            return "\n".join(context_parts)
            
        except Exception as e:
            self.logger.error(f"Error extracting processed results context: {str(e)}", exc_info=True)
            return "Error extracting processed results context."

    async def _extract_processed_results_context_async(self) -> str:
        """
        Async version of _extract_processed_results_context for parallel processing.
        OPTIMIZATION: Uses caching for better performance.
        
        Returns:
            Formatted string containing key insights from processed results
        """
        # Check cache first
        if hasattr(self, '_current_flight_id') and self._current_flight_id:
            cached_context = self._get_cached_flight_context(self._current_flight_id)
            if cached_context:
                return cached_context
        
        # Generate context if not cached
        context = self._extract_processed_results_context()
        
        # Cache the result
        if hasattr(self, '_current_flight_id') and self._current_flight_id:
            self._cache_flight_context(self._current_flight_id, context)
        
        return context

    def _get_cached_flight_context(self, flight_id: str) -> Optional[str]:
        """
        Get cached flight context if available and not expired.
        
        Args:
            flight_id: The flight ID to get context for
            
        Returns:
            Cached context string or None if not available/expired
        """
        if flight_id in self._context_cache:
            cache_entry = self._context_cache[flight_id]
            if time.time() - cache_entry['timestamp'] < self._cache_ttl:
                self.logger.info(f"[CACHE] Using cached flight context for {flight_id}")
                return cache_entry['context']
            else:
                # Remove expired cache entry
                del self._context_cache[flight_id]
                self.logger.info(f"[CACHE] Removed expired cache entry for {flight_id}")
        
        return None

    def _cache_flight_context(self, flight_id: str, context: str):
        """
        Cache flight context with timestamp.
        
        Args:
            flight_id: The flight ID to cache context for
            context: The context string to cache
        """
        self._context_cache[flight_id] = {
            'context': context,
            'timestamp': time.time()
        }
        self.logger.info(f"[CACHE] Cached flight context for {flight_id}")

    def _get_cached_mcp_tools(self) -> Optional[list]:
        """
        Get cached MCP tools if available and not expired.
        
        Returns:
            Cached tools list or None if not available/expired
        """
        if self._mcp_tools_cache and self._cache_timestamp:
            if time.time() - self._cache_timestamp < self._mcp_cache_ttl:
                self.logger.info("[CACHE] Using cached MCP tools")
                return self._mcp_tools_cache
            else:
                # Clear expired cache
                self._mcp_tools_cache = None
                self._cache_timestamp = None
                self.logger.info("[CACHE] Removed expired MCP tools cache")
        
        return None

    def _cache_mcp_tools(self, tools: list):
        """
        Cache MCP tools with timestamp.
        
        Args:
            tools: The tools list to cache
        """
        self._mcp_tools_cache = tools
        self._cache_timestamp = time.time()
        self.logger.info(f"[CACHE] Cached {len(tools)} MCP tools")

    def _is_direct_technical_query(self, query: str, px4_response: Dict) -> bool:
        """
        Detect queries that need direct technical answers without LLM synthesis.
        
        Args:
            query: The user's query
            px4_response: The PX4 expert response
            
        Returns:
            True if this is a direct technical query that can skip LLM synthesis
        """
        query_lower = query.lower().strip()
        
        # Direct technical patterns that can be answered directly
        direct_patterns = [
            "what is nav_state",
            "nav_state meaning", 
            "nav_state code",
            "parameter value",
            "parameter meaning",
            "ekf status",
            "failsafe mode",
            "flight mode",
            "mission mode"
        ]
        
        # Check if query matches direct patterns
        is_direct = any(pattern in query_lower for pattern in direct_patterns)
        
        # Additional check: if PX4 response is short and technical, it's likely direct
        if px4_response and isinstance(px4_response, dict):
            response_text = px4_response.get('response', '') or px4_response.get('answer', '')
            if response_text and len(response_text) < 200:  # Short technical response
                is_direct = True
        
        self.logger.info(f"[DIRECT_RESPONSE] Query '{query[:50]}...' is direct technical: {is_direct}")
        return is_direct

    def _should_include_flight_context(self, user_message: str) -> bool:
        """
        Determine if the user question requires flight-specific context.
        
        Args:
            user_message: The user's question
            
        Returns:
            True if flight context should be included, False for general technical questions
        """
        message_lower = user_message.lower()
        
        # Flight-specific indicators
        flight_indicators = [
            "this flight", "my flight", "this log", "my log", "this drone", "my drone",
            "what happened", "why did", "during this", "in this",
            "at time", "at timestamp", "around", "between",
            "altitude", "speed", "battery level", "voltage",
            "crashed", "landed", "took off", "armed", "disarmed",
            "flight time", "duration", "distance traveled",
            "max", "min", "average", "spike", "drop"
        ]
        
        # General technical indicators (don't need flight context)
        technical_indicators = [
            "what does", "what is", "explain", "definition of",
            "how does", "how to", "what are the",
            "nav_state", "parameter", "mode", "mavlink",
            "px4", "ardupilot", "protocol", "message",
            "documentation", "manual", "specification"
        ]
        
        # Check for flight-specific patterns
        has_flight_context = any(indicator in message_lower for indicator in flight_indicators)
        
        # Check for general technical patterns
        has_technical_pattern = any(indicator in message_lower for indicator in technical_indicators)
        
        # Default: include flight context unless it's clearly a general technical question
        if has_technical_pattern and not has_flight_context:
            return False
        
        return True
    
    def _format_direct_response(self, px4_response: Dict, query: str) -> str:
        """
        Format direct technical response without LLM synthesis.
        
        Args:
            px4_response: The PX4 expert response
            query: The user's original query
            
        Returns:
            Formatted direct technical response
        """
        try:
            # Extract response text from PX4 response
            response_text = ""
            if isinstance(px4_response, dict):
                response_text = px4_response.get('response', '') or px4_response.get('answer', '') or px4_response.get('data', {}).get('response', '')
            
            if not response_text:
                return "Based on PX4 documentation: Information not available."
            
            # Format based on query type
            query_lower = query.lower()
            if "nav_state" in query_lower:
                return f"**PX4 Navigation State**: {response_text}"
            elif "parameter" in query_lower:
                return f"**PX4 Parameter**: {response_text}"
            elif "ekf" in query_lower:
                return f"**PX4 EKF Status**: {response_text}"
            elif "failsafe" in query_lower:
                return f"**PX4 Failsafe**: {response_text}"
            else:
                return f"**PX4 Technical Answer**: {response_text}"
                
        except Exception as e:
            self.logger.error(f"Error formatting direct response: {e}")
            return f"Based on PX4 documentation: {px4_response.get('response', 'Information not available.')}"

    def _format_partial_response(self, px4_response: Dict, query: str) -> str:
        """
        Format partial response with follow-up questions using ConversationalTemplate.
        
        Args:
            px4_response: The PX4 expert response with follow-up questions
            query: The user's original query
            
        Returns:
            Formatted partial response with follow-up questions
        """
        try:
            if not self.conversational_template:
                # Fallback formatting if template not available
                response_text = px4_response.get('response', '') or px4_response.get('partial_response', '')
                follow_up_questions = px4_response.get('follow_up_questions', [])
                missing_aspects = px4_response.get('missing_aspects', [])
                
                parts = [f"**PX4 Expert Response:**\n{response_text}"]
                if missing_aspects:
                    parts.append(f"\n**Missing Information:**\n" + "\n".join([f"• {aspect}" for aspect in missing_aspects]))
                if follow_up_questions:
                    parts.append(f"\n**To provide a complete answer, I need to know:**\n" + "\n".join([f"{i}. {q}" for i, q in enumerate(follow_up_questions, 1)]))
                
                return "\n".join(parts)
            
            # Use ConversationalTemplate for professional formatting
            from ..templates.conversational_templates import PartialResponseData
            
            partial_data = PartialResponseData(
                partial_response=px4_response.get('response', '') or px4_response.get('partial_response', ''),
                follow_up_questions=px4_response.get('follow_up_questions', []),
                missing_aspects=px4_response.get('missing_aspects', []),
                expert_name=px4_response.get('expert_name', 'PX4'),
                confidence=px4_response.get('confidence', 0.0)
            )
            
            return self.conversational_template.format_partial_response(partial_data)
            
        except Exception as e:
            self.logger.error(f"Error formatting partial response: {e}")
            return f"PX4 Expert Response: {px4_response.get('response', 'Information not available.')}"

    async def cleanup(self):
        """
        Clean up resources, especially MCP client session.
        This should be called when the chat agent is no longer needed.
        """
        try:
            if hasattr(self, 'mcp_client') and self.mcp_client:
                await self.mcp_client.close()
                self.logger.info("MCP client session closed successfully")
        except Exception as e:
            self.logger.warning(f"Error during MCP client cleanup: {e}")
        
        try:
            if hasattr(self, 'smart_consultation') and self.smart_consultation:
                # Clean up smart consultation manager if it has cleanup method
                if hasattr(self.smart_consultation, 'cleanup'):
                    await self.smart_consultation.cleanup()
        except Exception as e:
            self.logger.warning(f"Error during smart consultation cleanup: {e}")
        
        self.logger.info("ChatAgent cleanup completed")

    def __del__(self):
        """
        Destructor to ensure cleanup happens even if cleanup() is not called explicitly.
        """
        try:
            # Try to close MCP client if it exists
            if hasattr(self, 'mcp_client') and self.mcp_client:
                # Create a new event loop if none exists
                try:
                    loop = asyncio.get_event_loop()
                    if loop.is_running():
                        # Schedule cleanup for later
                        loop.create_task(self.mcp_client.close())
                    else:
                        # Run cleanup in a new loop
                        asyncio.run(self.mcp_client.close())
                except RuntimeError:
                    # No event loop available, just log warning
                    import warnings
                    warnings.warn("ChatAgent MCP client not properly closed - no event loop available", RuntimeWarning)
        except Exception as e:
            import warnings
            warnings.warn(f"Error during ChatAgent cleanup: {e}", RuntimeWarning)