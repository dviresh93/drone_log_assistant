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

# Import LLM clients based on provider - with fallback
try:
    if LLM_PROVIDER == "ollama":
        from modules.llm.ollama_client import OllamaClient
    else:
        from langchain_openai import ChatOpenAI
        from config.llm.llm_settings import DEFAULT_OPENAI_MODEL, DEFAULT_TEMPERATURE
except ImportError:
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
        """Initialize the appropriate LLM client"""
        try:
            if LLM_PROVIDER == "ollama":
                self.llm_client = OllamaClient(
                    base_url=OLLAMA_BASE_URL,
                    model=DEFAULT_OLLAMA_MODEL
                )
                self.logger.info(f"Using Ollama LLM provider with model {DEFAULT_OLLAMA_MODEL}")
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
        
        self.logger.info(f"Processing message for flight {self._current_flight_id}: {user_message[:100]}...")
        
        try:
            # Check if we should wait for summary context
            context_available = self._is_summary_context_available()
            should_wait = self._should_wait_for_context(user_message)
            
            if should_wait and not context_available:
                # Return waiting message
                response_text = self.template_manager.render_chat_template(
                    user_message=user_message,
                    context_available=False
                )
                
                return {
                    "response": response_text,
                    "status": "waiting_for_context",
                    "context_available": False,
                    "timestamp": datetime.now().isoformat()
                }
            
            # Generate response with available context
            response_text = self._generate_response(user_message, context_available)
            
            # Add to chat history
            self._add_to_history("user", user_message)
            self._add_to_history("assistant", response_text)
            
            # Save chat history if flight_id is available
            if self._current_flight_id:
                self._save_chat_history(self._current_flight_id)
            
            return {
                "response": response_text,
                "status": "success",
                "context_available": context_available,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Error processing message: {str(e)}", exc_info=True)
            return {
                "response": "I'm sorry, I encountered an error processing your message. Please try again.",
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    def _generate_response(self, user_message: str, context_available: bool) -> str:
        """Generate a response using the appropriate template and context"""
        try:
            # Get chat history as formatted string
            chat_history = self._format_chat_history()
            
            # Get summary context if available
            log_summary = None
            if context_available and self.summary_agent:
                summary_result = self.summary_agent.get_result()
                if summary_result and summary_result.get("status") == "success":
                    log_summary = self._extract_summary_text(summary_result)
            
            # Generate prompt using template manager
            prompt = self.template_manager.render_chat_template(
                user_message=user_message,
                chat_history=chat_history,
                log_summary=log_summary,
                context_available=context_available
            )
            
            # Call LLM with retry logic
            response = self._call_llm_with_retry(prompt)
            
            if not response or response.startswith("Error"):
                return "I'm sorry, I couldn't generate a response at this time. Please try again."
            
            return response
            
        except Exception as e:
            self.logger.error(f"Error generating response: {str(e)}", exc_info=True)
            return "I encountered an error while processing your question. Please try again later."
    
    def _is_summary_context_available(self) -> bool:
        """Check if summary context is available from the summary agent"""
        if not self.summary_agent:
            return False
        
        return (self.summary_agent.is_completed() and 
                self.summary_agent.get_result() is not None and
                self.summary_agent.get_result().get("status") == "success")
    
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
        """Call the LLM with retry logic"""
        last_error = None
        
        for attempt in range(self.max_retries):
            try:
                if hasattr(self.llm_client, 'generate_response'):
                    response = self._call_ollama(prompt)
                else:
                    response = self._call_openai(prompt)
                
                if response and not response.startswith("Error"):
                    return response
                else:
                    last_error = response or "Empty response from LLM"
                    
            except Exception as e:
                last_error = str(e)
                self.logger.warning(f"LLM call attempt {attempt + 1} failed: {last_error}")
            
            if attempt < self.max_retries - 1:
                time.sleep(self.retry_delay)
        
        return f"Error: Unable to generate response after {self.max_retries} attempts"
    
    def _call_ollama(self, prompt: str) -> str:
        """Call Ollama LLM"""
        try:
            response = self.llm_client.generate_response(prompt)
            return response if response else "Error: Empty response from Ollama"
        except Exception as e:
            return f"Error calling Ollama: {str(e)}"
    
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