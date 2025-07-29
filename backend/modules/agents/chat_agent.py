import os
import json
import time
from typing import Dict, Any, Optional, List
from datetime import datetime

from .base_agent import BaseAgent, AgentStatus
from ..templates.template_manager import TemplateManager

# Try to import LLM settings with fallback
try:
    from config.llm.llm_settings import LLM_PROVIDER, DEFAULT_OLLAMA_MODEL, OLLAMA_BASE_URL
except ImportError:
    LLM_PROVIDER = "mock"
    DEFAULT_OLLAMA_MODEL = "mock"
    OLLAMA_BASE_URL = "mock"

# Fallback for testing without LLM dependencies
class MockLLMClient:
    def __init__(self, *args, **kwargs):
        pass
    def generate_response(self, prompt):
        return "Mock chat response for testing"
    def invoke(self, prompt):
        class MockResponse:
            content = "Mock chat response for testing"
        return MockResponse()

# Import LLM clients based on provider - with fallback
try:
    if LLM_PROVIDER == "ollama":
        from modules.llm.ollama_client import OllamaClient
    else:
        from langchain_openai import ChatOpenAI
        from config.llm.llm_settings import DEFAULT_OPENAI_MODEL, DEFAULT_TEMPERATURE
except ImportError:
    OllamaClient = MockLLMClient
    ChatOpenAI = MockLLMClient
    DEFAULT_OPENAI_MODEL = "mock"
    DEFAULT_TEMPERATURE = 0.7

class ChatAgent(BaseAgent):
    """
    Dedicated agent for handling chat interactions with context awareness.
    Can operate with or without AI summary context.
    """
    
    def __init__(self, agent_id: str = "chat_agent", summary_agent=None):
        """
        Initialize the Chat Agent.
        
        Args:
            agent_id: Unique identifier for this agent instance
            summary_agent: Reference to the summary agent for context
        """
        super().__init__(agent_id, "ChatAgent")
        
        self.summary_agent = summary_agent
        self.template_manager = TemplateManager()
        
        # Initialize LLM client based on provider
        self._init_llm_client()
        
        # Chat configuration
        self.max_retries = 3
        self.retry_delay = 1
        self.context_timeout = 30  # seconds to wait for summary context
        
        # Chat state
        self._chat_history: List[Dict[str, Any]] = []
        self._current_flight_id: Optional[str] = None
        
        self.logger.info("ChatAgent initialized successfully")
    
    def _init_llm_client(self):
        """Initialize the appropriate LLM client for chat"""
        try:
            if LLM_PROVIDER == "ollama":
                # Create dedicated chat instance
                self.llm_client = OllamaClient(
                    base_url=OLLAMA_BASE_URL,
                    instance_name="chat"  # Dedicated chat instance
                )
                self.logger.info(f"Chat agent using dedicated Ollama instance")
            else:
                # Default to OpenAI
                self.llm_client = ChatOpenAI(
                    model=DEFAULT_OPENAI_MODEL, 
                    temperature=DEFAULT_TEMPERATURE
                )
                self.logger.info(f"Using OpenAI LLM provider with model {DEFAULT_OPENAI_MODEL}")
        except Exception as e:
            self.logger.warning(f"LLM client initialization failed, using mock client: {str(e)}")
            self.llm_client = MockLLMClient()
    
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
    
    def process_message(self, user_message: str, flight_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Process a user message and generate a response.
        
        Args:
            user_message: The user's message
            flight_id: Optional flight ID (uses current if not provided)
            
        Returns:
            Dict containing the response and metadata
        """
        if flight_id:
            self._current_flight_id = flight_id
        
        self.logger.info(f"[ChatAgent] Processing message for flight {self._current_flight_id}: {user_message[:100]}...")
        self.logger.info(f"[ChatAgent] Chat agent status: {self.get_status()}")
        self.logger.info(f"[ChatAgent] Summary agent available: {self.summary_agent is not None}")
        if self.summary_agent:
            self.logger.info(f"[ChatAgent] Summary agent status: {self.summary_agent.get_status()}")
        
        # Log current agent attributes
        self.logger.info(f"[ChatAgent] Has base_log_parser_module: {hasattr(self, 'base_log_parser_module')}")
        self.logger.info(f"[ChatAgent] Has processed_results: {hasattr(self, 'processed_results')}")
        if hasattr(self, 'base_log_parser_module'):
            self.logger.info(f"[ChatAgent] base_log_parser_module is not None: {self.base_log_parser_module is not None}")
        if hasattr(self, 'processed_results'):
            self.logger.info(f"[ChatAgent] processed_results is not None: {self.processed_results is not None}")
        
        try:
            # Check if we should wait for summary context
            context_available = self._is_summary_context_available()
            should_wait = self._should_wait_for_context(user_message)
            
            self.logger.info(f"[ChatAgent] Context available: {context_available}")
            self.logger.info(f"[ChatAgent] Should wait for context: {should_wait}")
            
            if should_wait and not context_available:
                self.logger.info(f"[ChatAgent] Returning waiting message - context not available")
                # Return waiting message with success status so frontend displays it
                response_text = self.template_manager.render_chat_template(
                    user_message=user_message,
                    context_available=False
                )
                
                result = {
                    "response": response_text,
                    "status": "success",  # Changed from "waiting_for_context" to "success"
                    "context_available": False,
                    "timestamp": datetime.now().isoformat(),
                    "waiting_for_context": True  # Add this flag for debugging
                }
                self.logger.info(f"[ChatAgent] Returning waiting result: {result}")
                return result
            
            # Generate response with available context
            self.logger.info(f"[ChatAgent] Generating response with context_available={context_available}")
            response_text = self._generate_response(user_message, context_available)
            self.logger.info(f"[ChatAgent] Generated response: {response_text[:200]}...")
            
            # Add to chat history
            self._add_to_history("user", user_message)
            self._add_to_history("assistant", response_text)
            
            # Save chat history if flight_id is available
            if self._current_flight_id:
                self.logger.info(f"[ChatAgent] Saving chat history for flight {self._current_flight_id}")
                self._save_chat_history(self._current_flight_id)
            
            result = {
                "response": response_text,
                "status": "success",
                "context_available": context_available,
                "timestamp": datetime.now().isoformat()
            }
            
            self.logger.info(f"[ChatAgent] Returning success result with status: {result['status']}")
            return result
            
        except Exception as e:
            self.logger.error(f"[ChatAgent] Error processing message: {str(e)}", exc_info=True)
            error_result = {
                "response": "I'm sorry, I encountered an error processing your message. Please try again.",
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
            self.logger.error(f"[ChatAgent] Returning error result: {error_result}")
            return error_result
    
    def process_message_stream(self, user_message: str, flight_id: Optional[str] = None):
        """
        Process a user message and generate a streaming response.
        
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
                    "status": "success",  # Changed from "waiting_for_context" to "success"
                    "context_available": False,
                    "timestamp": datetime.now().isoformat(),
                    "complete": True,
                    "waiting_for_context": True  # Add this flag for debugging
                }
                return
            
            # Generate streaming response with available context
            self.logger.info(f"[ChatAgent] Generating streaming response with context_available={context_available}")
            
            # Add user message to history before generating response
            self._add_to_history("user", user_message)
            
            full_response = ""
            chunk_count = 0
            
            # Stream the response
            for chunk_text in self._generate_response_stream(user_message, context_available):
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
    
    def _generate_response(self, user_message: str, context_available: bool) -> str:
        """Generate a response using the appropriate template and context"""
        try:
            self.logger.info(f"[ChatAgent] _generate_response called with context_available={context_available}")
            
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
                self.logger.info(f"[ChatAgent] No processed results context available - context_available={context_available}, base_log_parser_module={hasattr(self, 'base_log_parser_module')}")
            
            # Generate prompt using template manager
            self.logger.info(f"[ChatAgent] Generating prompt with template manager")
            prompt = self.template_manager.render_chat_template(
                user_message=user_message,
                chat_history=chat_history,
                log_summary=log_summary,
                context_available=context_available
            )
            self.logger.info(f"[ChatAgent] Generated prompt length: {len(prompt) if prompt else 0} chars")
            
            # Call LLM with retry logic
            self.logger.info(f"[ChatAgent] Calling LLM with retry logic")
            response = self._call_llm_with_retry(prompt)
            self.logger.info(f"[ChatAgent] LLM response: {response[:200] if response else None}...")
            
            if not response or response.startswith("Error"):
                self.logger.warning(f"[ChatAgent] LLM returned error or empty response: {response}")
                return "I'm sorry, I couldn't generate a response at this time. Please try again."
            
            return response
            
        except Exception as e:
            self.logger.error(f"[ChatAgent] Error generating response: {str(e)}", exc_info=True)
            return "I encountered an error while processing your question. Please try again later."
    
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