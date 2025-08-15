"""
Confidence-Based Chat Agent

This module provides an updated ChatAgent that integrates the confidence-based
expert system using Multi-Expert Manager for intelligent expert routing and
parallel consultations.
"""

import os
import json
import time
import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime
import logging

from .base_agent import BaseAgent, AgentStatus
try:
    from modules.templates.template_manager import TemplateManager
except ImportError:
    try:
        from ..templates.template_manager import TemplateManager
    except ImportError:
        # Fallback for testing
        TemplateManager = None

# Import MCP tool discovery
try:
    from .mcp_tool_discovery import MCPToolDiscovery, DiscoveredTool
    MCP_DISCOVERY_AVAILABLE = True
except ImportError as e:
    logging.error(f"MCP tool discovery import failed: {e}")
    MCP_DISCOVERY_AVAILABLE = False
    MCPToolDiscovery = None
    DiscoveredTool = None

# Import confidence-based expert system (legacy)
try:
    from ..experts.multi_expert_manager import MultiExpertManager, MultiExpertResponse
    from ..experts.expert_registry import ExpertRegistry
    from ..experts.confidence_router import ConfidenceRouter
    CONFIDENCE_EXPERTS_AVAILABLE = True
except ImportError as e:
    logging.error(f"Confidence-based expert system import failed: {e}")
    CONFIDENCE_EXPERTS_AVAILABLE = False
    MultiExpertManager = None
    ExpertRegistry = None
    ConfidenceRouter = None

# Import LLM clients
try:
    from config.llm.llm_settings import LLM_PROVIDER, DEFAULT_OLLAMA_MODEL, OLLAMA_BASE_URL
except ImportError:
    LLM_PROVIDER = "mock"
    DEFAULT_OLLAMA_MODEL = "mock"
    OLLAMA_BASE_URL = "mock"

# Import LLM clients based on provider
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


class ConfidenceChatAgent(BaseAgent):
    """
    Confidence-based chat agent for handling chat interactions with intelligent expert routing.
    
    This agent:
    1. Uses confidence-based expert routing instead of rule-based selection
    2. Supports parallel expert consultations via Multi-Expert Manager
    3. Provides transparent confidence scores and knowledge gaps
    4. Maintains backward compatibility with existing chat interface
    """
    
    def __init__(self, agent_id: str = "confidence_chat_agent", summary_agent=None):
        super().__init__(agent_id, "ConfidenceChatAgent")
        
        self.summary_agent = summary_agent
        self.template_manager = TemplateManager()
        
        # Initialize LLM client based on provider
        self._init_llm_client()
        
        # Initialize MCP tool discovery
        self._init_mcp_tool_discovery()
        
        # Initialize confidence-based expert system (legacy)
        self._init_confidence_expert_system()
        
        # Chat configuration
        self.max_retries = 3
        self.retry_delay = 1
        self.context_timeout = 30  # seconds to wait for summary context
        
        # Caching system
        self._context_cache = {}
        self._cache_timestamp = None
        self._cache_ttl = 1800  # 30 minutes for context cache
        
        # Chat history
        self._chat_history = []
        self._current_flight_id = None
        
        self.logger.info(f"[CONFIDENCE_CHAT_AGENT] Initialized with confidence-based expert system")
    
    def _init_llm_client(self):
        """Initialize LLM client based on provider configuration."""
        try:
            if LLM_PROVIDER == "ollama" and OLLAMA_AVAILABLE:
                self.llm_client = OllamaClient(
                    model=DEFAULT_OLLAMA_MODEL,
                    base_url=OLLAMA_BASE_URL,
                    instance_name="chat"
                )
                self.logger.info(f"[CONFIDENCE_CHAT_AGENT] Initialized Ollama client with model: {DEFAULT_OLLAMA_MODEL}")
            elif OPENAI_AVAILABLE:
                self.llm_client = ChatOpenAI(
                    model=DEFAULT_OPENAI_MODEL,
                    temperature=DEFAULT_TEMPERATURE
                )
                self.logger.info(f"[CONFIDENCE_CHAT_AGENT] Initialized OpenAI client with model: {DEFAULT_OPENAI_MODEL}")
            else:
                self.logger.warning("[CONFIDENCE_CHAT_AGENT] No LLM client available, using mock")
                self.llm_client = None
        except Exception as e:
            self.logger.error(f"[CONFIDENCE_CHAT_AGENT] Failed to initialize LLM client: {e}")
            self.llm_client = None
    
    def _init_confidence_expert_system(self):
        """Initialize confidence-based expert system."""
        try:
            if not CONFIDENCE_EXPERTS_AVAILABLE:
                self.logger.warning("[CONFIDENCE_CHAT_AGENT] Confidence-based expert system not available")
                self.expert_registry = None
                self.multi_expert_manager = None
                return
            
            # Initialize expert registry with base module and LLM client if available
            base_module = getattr(self, 'base_log_parser_module', None)
            self.expert_registry = ExpertRegistry(
                base_module=base_module,
                llm_client=self.llm_client
            )
            
            # Initialize confidence router
            confidence_router = ConfidenceRouter()
            
            # Initialize multi-expert manager
            self.multi_expert_manager = MultiExpertManager(
                expert_registry=self.expert_registry,
                confidence_router=confidence_router
            )
            
            self.logger.info(f"[CONFIDENCE_CHAT_AGENT] Initialized confidence-based expert system")
            self.logger.info(f"[CONFIDENCE_CHAT_AGENT] Available experts: {self.expert_registry.get_expert_names()}")
            
        except Exception as e:
            self.logger.error(f"[CONFIDENCE_CHAT_AGENT] Failed to initialize confidence expert system: {e}")
            self.expert_registry = None
            self.multi_expert_manager = None
    
    def _init_mcp_tool_discovery(self):
        """Initialize MCP tool discovery system."""
        try:
            if not MCP_DISCOVERY_AVAILABLE:
                self.logger.warning("[CONFIDENCE_CHAT_AGENT] MCP tool discovery not available")
                self.mcp_discovery = None
                return
            
            # Initialize MCP tool discovery
            self.mcp_discovery = MCPToolDiscovery()
            
            self.logger.info(f"[CONFIDENCE_CHAT_AGENT] Initialized MCP tool discovery")
            
        except Exception as e:
            self.logger.error(f"[CONFIDENCE_CHAT_AGENT] Failed to initialize MCP tool discovery: {e}")
            self.mcp_discovery = None
    
    async def process_message_stream(self, user_message: str, flight_id: Optional[str] = None):
        """
        Process a user message and stream the response with confidence-based expert routing.
        
        Args:
            user_message: The user's message
            flight_id: Optional flight ID for context
            
        Yields:
            Response chunks with confidence information
        """
        try:
            self._current_flight_id = flight_id
            self.logger.info(f"[CONFIDENCE_CHAT_AGENT] Processing message: '{user_message[:50]}...'")
            
            # Add user message to history
            self._add_to_history("user", user_message)
            
            # Check if confidence-based expert system is available
            if not self.multi_expert_manager:
                yield {
                    "chunk": "I'm sorry, the confidence-based expert system is currently unavailable. Please try again later.",
                    "status": "error",
                    "error": "Confidence expert system not available",
                    "timestamp": datetime.now().isoformat(),
                    "complete": True
                }
                return
            
            # Prepare context
            context = self._prepare_context(flight_id)
            
            # Process query with confidence-based expert system
            multi_expert_response = await self.multi_expert_manager.process_query(user_message, context)
            
            # Stream the response with confidence information
            async for chunk in self._stream_confidence_response(multi_expert_response, user_message):
                yield chunk
                
        except Exception as e:
            self.logger.error(f"[CONFIDENCE_CHAT_AGENT] Error processing message: {str(e)}", exc_info=True)
            yield {
                "chunk": "I'm sorry, I encountered an error processing your message. Please try again.",
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat(),
                "complete": True
            }
    
    def _prepare_context(self, flight_id: Optional[str] = None) -> Dict[str, Any]:
        """Prepare context for expert consultation."""
        context = {
            "flight_id": flight_id,
            "timestamp": datetime.now().isoformat(),
            "agent_id": self.agent_id
        }
        
        # Add flight data if available
        if hasattr(self, 'base_log_parser_module') and self.base_log_parser_module:
            context["flight_data_available"] = True
            context["flight_filename"] = getattr(self.base_log_parser_module, 'ulog_filename', None)
        else:
            context["flight_data_available"] = False
        
        # Add processed results if available
        if hasattr(self, 'processed_results') and self.processed_results:
            context["processed_results_available"] = True
        else:
            context["processed_results_available"] = False
        
        # Add summary context if available
        if hasattr(self, 'summary_context') and self.summary_context:
            context["summary_available"] = True
        else:
            context["summary_available"] = False
        
        return context
    
    async def _stream_confidence_response(self, multi_expert_response: MultiExpertResponse, user_message: str):
        """Stream response with confidence information."""
        try:
            # Start with confidence header
            confidence_header = f"🤖 **Confidence: {multi_expert_response.overall_confidence:.1%}**\n\n"
            yield {
                "chunk": confidence_header,
                "status": "streaming",
                "confidence": multi_expert_response.overall_confidence,
                "timestamp": datetime.now().isoformat(),
                "complete": False
            }
            
            # Stream the primary response
            primary_response = multi_expert_response.primary_response
            chunk_size = 100
            chunk_count = 0
            
            for i in range(0, len(primary_response), chunk_size):
                chunk = primary_response[i:i + chunk_size]
                chunk_count += 1
                
                yield {
                    "chunk": chunk,
                    "status": "streaming",
                    "confidence": multi_expert_response.overall_confidence,
                    "timestamp": datetime.now().isoformat(),
                    "complete": False,
                    "chunk_number": chunk_count
                }
                
                # Small delay for streaming effect
                await asyncio.sleep(0.01)
            
            # Add synthesis notes if available
            if multi_expert_response.synthesis_notes:
                synthesis_chunk = f"\n\n📊 **Expert Analysis:** {multi_expert_response.synthesis_notes}"
                yield {
                    "chunk": synthesis_chunk,
                    "status": "streaming",
                    "confidence": multi_expert_response.overall_confidence,
                    "timestamp": datetime.now().isoformat(),
                    "complete": False
                }
            
            # Add knowledge gaps if any
            if multi_expert_response.knowledge_gaps:
                gaps_chunk = f"\n\n⚠️ **Knowledge Gaps:** {', '.join(multi_expert_response.knowledge_gaps)}"
                yield {
                    "chunk": gaps_chunk,
                    "status": "streaming",
                    "confidence": multi_expert_response.overall_confidence,
                    "timestamp": datetime.now().isoformat(),
                    "complete": False
                }
            
            # Add expert consultation details
            if len(multi_expert_response.expert_contributions) > 1:
                experts_chunk = f"\n\n👥 **Experts Consulted:** {', '.join(multi_expert_response.experts_consulted)}"
                yield {
                    "chunk": experts_chunk,
                    "status": "streaming",
                    "confidence": multi_expert_response.overall_confidence,
                    "timestamp": datetime.now().isoformat(),
                    "complete": False
                }
            
            # Add consultation time
            time_chunk = f"\n\n⏱️ **Response Time:** {multi_expert_response.total_consultation_time:.2f}s"
            yield {
                "chunk": time_chunk,
                "status": "streaming",
                "confidence": multi_expert_response.overall_confidence,
                "timestamp": datetime.now().isoformat(),
                "complete": False
            }
            
            # Send completion signal
            yield {
                "chunk": "",
                "status": "complete",
                "confidence": multi_expert_response.overall_confidence,
                "timestamp": datetime.now().isoformat(),
                "complete": True,
                "total_chunks": chunk_count,
                "full_response": primary_response,
                "expert_contributions": len(multi_expert_response.expert_contributions),
                "experts_consulted": multi_expert_response.experts_consulted
            }
            
            # Add to chat history
            self._add_to_history("assistant", primary_response)
            
            # Save chat history if flight_id is available
            if self._current_flight_id:
                self._save_chat_history(self._current_flight_id)
                
        except Exception as e:
            self.logger.error(f"[CONFIDENCE_CHAT_AGENT] Error streaming response: {str(e)}", exc_info=True)
            yield {
                "chunk": "I'm sorry, I encountered an error while streaming the response.",
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat(),
                "complete": True
            }
    
    def _add_to_history(self, role: str, content: str):
        """Add message to chat history."""
        self._chat_history.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
    
    def _save_chat_history(self, flight_id: str):
        """Save chat history for the flight."""
        try:
            # Create logs directory if it doesn't exist
            logs_dir = os.path.join("logs", "chat_history")
            os.makedirs(logs_dir, exist_ok=True)
            
            # Save to file
            filename = f"chat_history_{flight_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            filepath = os.path.join(logs_dir, filename)
            
            with open(filepath, 'w') as f:
                json.dump({
                    "flight_id": flight_id,
                    "agent_id": self.agent_id,
                    "history": self._chat_history,
                    "timestamp": datetime.now().isoformat()
                }, f, indent=2)
            
            self.logger.info(f"[CONFIDENCE_CHAT_AGENT] Saved chat history to {filepath}")
            
        except Exception as e:
            self.logger.error(f"[CONFIDENCE_CHAT_AGENT] Failed to save chat history: {e}")
    
    def get_agent_status(self) -> Dict[str, Any]:
        """Get agent status information."""
        status = {
            "agent_id": self.agent_id,
            "agent_type": "ConfidenceChatAgent",
            "status": self.status.value,
            "confidence_expert_system_available": CONFIDENCE_EXPERTS_AVAILABLE,
            "llm_client_available": self.llm_client is not None,
            "chat_history_length": len(self._chat_history),
            "current_flight_id": self._current_flight_id
        }
        
        if self.multi_expert_manager:
            status["multi_expert_manager_status"] = self.multi_expert_manager.get_manager_status()
        
        return status
    
    def get_chat_history(self) -> List[Dict[str, Any]]:
        """Get chat history."""
        return self._chat_history.copy()
    
    def clear_chat_history(self):
        """Clear chat history."""
        self._chat_history = []
        self.logger.info("[CONFIDENCE_CHAT_AGENT] Chat history cleared")
    
    async def cleanup(self):
        """
        Clean up resources when the chat agent is no longer needed.
        """
        try:
            # Clean up any expert resources if needed
            if hasattr(self, 'multi_expert_manager') and self.multi_expert_manager:
                # Clean up multi-expert manager if it has cleanup method
                if hasattr(self.multi_expert_manager, 'cleanup'):
                    await self.multi_expert_manager.cleanup()
        except Exception as e:
            self.logger.warning(f"[CONFIDENCE_CHAT_AGENT] Error during multi-expert manager cleanup: {e}")
        
        try:
            # Clean up any expert resources
            if hasattr(self, 'expert_registry') and self.expert_registry:
                # Clean up expert registry if it has cleanup method
                if hasattr(self.expert_registry, 'cleanup'):
                    await self.expert_registry.cleanup()
        except Exception as e:
            self.logger.warning(f"[CONFIDENCE_CHAT_AGENT] Error during expert registry cleanup: {e}")
        
        self.logger.info("[CONFIDENCE_CHAT_AGENT] Cleanup completed")
    
    async def run(self, **kwargs) -> Any:
        """
        Main execution method for the agent (required by BaseAgent).
        
        This method is called for background execution. For chat agents,
        the main work is done through process_message_stream.
        
        Args:
            **kwargs: Optional execution parameters
            
        Returns:
            Status information
        """
        self.logger.info("[CONFIDENCE_CHAT_AGENT] Agent run method called")
        
        # For chat agents, just return status
        return {
            "status": "ready",
            "agent_id": self.agent_id,
            "expert_system_available": self.multi_expert_manager is not None,
            "message": "ConfidenceChatAgent ready for message processing"
        } 