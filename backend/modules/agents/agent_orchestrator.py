import logging
import uuid
from typing import Dict, Any, Optional, List
from datetime import datetime

from .agent_manager import AgentManager
from .summary_agent import SummaryAgent
from .chat_agent import ChatAgent
from .base_agent import AgentStatus

class AgentOrchestrator:
    """
    Main orchestrator for the agent-based system.
    Manages the lifecycle of summary and chat agents, coordinates their execution,
    and provides a unified interface for the application.
    """
    
    def __init__(self, base_log_parser_module=None):
        """
        Initialize the Agent Orchestrator.
        
        Args:
            base_log_parser_module: Optional base log parser module for context
        """
        self.logger = logging.getLogger(__name__)
        self.base_log_parser_module = base_log_parser_module
        
        # Agent management
        self.agent_manager = AgentManager("main_orchestrator")
        self.summary_agent: Optional[SummaryAgent] = None
        self.chat_agent: Optional[ChatAgent] = None
        
        # Session management
        self._current_session_id: Optional[str] = None
        self._session_data: Dict[str, Any] = {}
        
        # State tracking
        self._is_initialized = False
        self._agents_started = False
        
        self.logger.info("AgentOrchestrator initialized")
    
    def initialize_agents(self, session_id: Optional[str] = None) -> bool:
        """
        Initialize the summary and chat agents.
        
        Args:
            session_id: Optional session identifier
            
        Returns:
            bool: True if initialization successful, False otherwise
        """
        try:
            if not session_id:
                session_id = str(uuid.uuid4())
            
            self._current_session_id = session_id
            self.logger.info(f"Initializing agents for session: {session_id}")
            
            # Create summary agent
            self.summary_agent = SummaryAgent(
                agent_id=f"summary_{session_id}",
                base_log_parser_module=self.base_log_parser_module
            )
            
            # Create chat agent with reference to summary agent and base module
            self.chat_agent = ChatAgent(
                agent_id=f"chat_{session_id}",
                summary_agent=self.summary_agent
            )
            
            # Inject base_log_parser_module and processed_results into chat agent
            if self.base_log_parser_module:
                self.chat_agent.base_log_parser_module = self.base_log_parser_module
                # If processed_results are available, inject them too
                if hasattr(self.base_log_parser_module, 'processed_results'):
                    self.chat_agent.processed_results = self.base_log_parser_module.processed_results
                elif hasattr(self, 'processed_results'):
                    # Fallback to orchestrator's processed_results if available
                    self.chat_agent.processed_results = self.processed_results
            
            # Register agents with the manager
            self.agent_manager.register_agent(self.summary_agent)
            self.agent_manager.register_agent(self.chat_agent)
            
            self._is_initialized = True
            self.logger.info("Agents initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Error initializing agents: {str(e)}", exc_info=True)
            return False
    
    def start_processing(self, log_file_path: Optional[str] = None, 
                        report_type: str = "detailed",
                        flight_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Start the agent processing pipeline.
        This will start both summary and chat agents in parallel.
        
        Args:
            log_file_path: Optional specific log file path
            report_type: Type of report to generate ("detailed", "concise", "quick")
            flight_id: Optional flight ID for chat context
            
        Returns:
            Dict containing the startup status and agent information
        """
        if not self._is_initialized:
            if not self.initialize_agents():
                return {
                    "status": "error",
                    "message": "Failed to initialize agents"
                }
        
        try:
            self.logger.info("Starting agent processing pipeline")
            
            # Start summary agent
            summary_started = self.agent_manager.start_agent(
                self.summary_agent.agent_id,
                report_type=report_type,
                log_file_path=log_file_path,
                force_regenerate=True
            )
            
            # Start chat agent
            chat_started = self.agent_manager.start_agent(
                self.chat_agent.agent_id,
                flight_id=flight_id or self._current_session_id
            )
            
            if summary_started and chat_started:
                self._agents_started = True
                self.logger.info("Both agents started successfully")
                
                return {
                    "status": "success",
                    "message": "Agents started successfully",
                    "session_id": self._current_session_id,
                    "summary_agent_id": self.summary_agent.agent_id,
                    "chat_agent_id": self.chat_agent.agent_id,
                    "agents_running": True
                }
            else:
                return {
                    "status": "partial_success",
                    "message": "Some agents failed to start",
                    "summary_started": summary_started,
                    "chat_started": chat_started
                }
                
        except Exception as e:
            self.logger.error(f"Error starting agents: {str(e)}", exc_info=True)
            return {
                "status": "error",
                "message": f"Error starting agents: {str(e)}"
            }
    
    def process_chat_message(self, user_message: str, 
                           flight_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Process a chat message through the chat agent.
        
        Args:
            user_message: The user's message
            flight_id: Optional flight ID
            
        Returns:
            Dict containing the chat response
        """
        self.logger.info(f"[ORCHESTRATOR_CHAT] Starting chat message processing for flight_id: {flight_id}")
        self.logger.info(f"[ORCHESTRATOR_CHAT] User message: {user_message[:100]}...")
        
        if not self.chat_agent:
            self.logger.error(f"[ORCHESTRATOR_CHAT] Chat agent is not initialized")
            return {
                "status": "error",
                "message": "Chat agent is not initialized",
                "response": "Chat service is not available. Please try again later."
            }
        
        # Log chat agent status
        agent_status = self.chat_agent.get_status()
        self.logger.info(f"[ORCHESTRATOR_CHAT] Chat agent status: {agent_status}")
        
        # Check if this is chat-only mode
        is_chat_only = self._is_chat_only_mode()
        self.logger.info(f"[ORCHESTRATOR_CHAT] Chat-only mode: {is_chat_only}")
        
        # For chat-only orchestrations, the agent doesn't need to be "running"
        # It just needs to be initialized and ready to process messages
        # Only check if agent is running when NOT in chat-only mode
        if not is_chat_only and not self.chat_agent.is_running():
            # In full orchestrations, also accept COMPLETED status as valid
            if agent_status != AgentStatus.COMPLETED:
                self.logger.warning(f"[ORCHESTRATOR_CHAT] Chat agent is not running (status: {agent_status}) and not in chat-only mode")
                return {
                    "status": "error",
                    "message": "Chat agent is not running",
                    "response": "Chat service is not available. Please try again later."
                }
            else:
                self.logger.info(f"[ORCHESTRATOR_CHAT] Chat agent is COMPLETED, allowing chat in full orchestration")
        
        # Additional check: if in chat-only mode, ensure the agent is at least initialized
        if is_chat_only:
            self.logger.info(f"[ORCHESTRATOR_CHAT] Chat-only mode detected, agent status: {agent_status}")
            # In chat-only mode, we accept IDLE, RUNNING, or COMPLETED status
            if agent_status == AgentStatus.ERROR:
                self.logger.error(f"[ORCHESTRATOR_CHAT] Chat agent is in error state in chat-only mode")
                return {
                    "status": "error",
                    "message": "Chat agent is in error state",
                    "response": "Chat service encountered an error. Please try again later."
                }
        
        try:
            self.logger.info(f"[ORCHESTRATOR_CHAT] Calling chat agent process_message")
            response = self.chat_agent.process_message(
                user_message, 
                flight_id or self._current_session_id
            )
            
            self.logger.info(f"[ORCHESTRATOR_CHAT] Chat agent returned response with status: {response.get('status')}")
            self.logger.info(f"[ORCHESTRATOR_CHAT] Response preview: {response.get('response', '')[:200]}...")
            
            return response
            
        except Exception as e:
            self.logger.error(f"[ORCHESTRATOR_CHAT] Error processing chat message: {str(e)}", exc_info=True)
            return {
                "status": "error",
                "message": f"Error processing message: {str(e)}",
                "response": "I encountered an error processing your message. Please try again."
            }
    
    def process_chat_message_stream(self, user_message: str, flight_id: Optional[str] = None):
        """
        Process a chat message through the chat agent with streaming response.
        
        Args:
            user_message: The user's message
            flight_id: Optional flight ID
            
        Yields:
            Dict containing streaming response chunks
        """
        self.logger.info(f"[ORCHESTRATOR_CHAT_STREAM] Starting streaming chat message processing for flight_id: {flight_id}")
        self.logger.info(f"[ORCHESTRATOR_CHAT_STREAM] User message: {user_message[:100]}...")
        
        if not self.chat_agent:
            self.logger.error(f"[ORCHESTRATOR_CHAT_STREAM] Chat agent is not initialized")
            yield {
                "error": True,
                "message": "Chat agent is not initialized",
                "chunk": "Chat service is not available. Please try again later."
            }
            return
        
        # Log chat agent status
        agent_status = self.chat_agent.get_status()
        self.logger.info(f"[ORCHESTRATOR_CHAT_STREAM] Chat agent status: {agent_status}")
        
        # Check if this is chat-only mode
        is_chat_only = self._is_chat_only_mode()
        self.logger.info(f"[ORCHESTRATOR_CHAT_STREAM] Chat-only mode: {is_chat_only}")
        
        # For chat-only orchestrations, the agent doesn't need to be "running"
        # It just needs to be initialized and ready to process messages
        # Only check if agent is running when NOT in chat-only mode
        if not is_chat_only and not self.chat_agent.is_running():
            # In full orchestrations, also accept COMPLETED status as valid
            if agent_status != AgentStatus.COMPLETED:
                self.logger.warning(f"[ORCHESTRATOR_CHAT_STREAM] Chat agent is not running (status: {agent_status}) and not in chat-only mode")
                yield {
                    "error": True,
                    "message": "Chat agent is not running",
                    "chunk": "Chat service is not available. Please try again later."
                }
                return
            else:
                self.logger.info(f"[ORCHESTRATOR_CHAT_STREAM] Chat agent is COMPLETED, allowing chat in full orchestration")
        
        # Additional check: if in chat-only mode, ensure the agent is at least initialized
        if is_chat_only:
            self.logger.info(f"[ORCHESTRATOR_CHAT_STREAM] Chat-only mode detected, agent status: {agent_status}")
            # In chat-only mode, we accept IDLE, RUNNING, or COMPLETED status
            if agent_status == AgentStatus.ERROR:
                self.logger.error(f"[ORCHESTRATOR_CHAT_STREAM] Chat agent is in error state in chat-only mode")
                yield {
                    "error": True,
                    "message": "Chat agent is in error state",
                    "chunk": "Chat service encountered an error. Please try again later."
                }
                return
        
        try:
            self.logger.info(f"[ORCHESTRATOR_CHAT_STREAM] Calling chat agent process_message_stream")
            
            chunk_count = 0
            # Stream the response through the chat agent
            for chunk_data in self.chat_agent.process_message_stream(
                user_message, 
                flight_id or self._current_session_id
            ):
                chunk_count += 1
                if chunk_count == 1:
                    self.logger.info(f"[ORCHESTRATOR_CHAT_STREAM] First chunk received: {chunk_data}")
                yield chunk_data
            
            self.logger.info(f"[ORCHESTRATOR_CHAT_STREAM] Streaming completed with {chunk_count} chunks")
            
        except Exception as e:
            self.logger.error(f"[ORCHESTRATOR_CHAT_STREAM] Error processing streaming chat message: {str(e)}", exc_info=True)
            yield {
                "error": True,
                "message": f"Error processing message: {str(e)}",
                "chunk": "I encountered an error processing your message. Please try again."
            }
    
    def _is_chat_only_mode(self) -> bool:
        """
        Check if this orchestrator is in chat-only mode (no file processing).
        
        Returns:
            bool: True if in chat-only mode
        """
        return self.base_log_parser_module is None
    
    def inject_processed_results(self, processed_results: Dict[str, Any]):
        """
        Inject processed results into the orchestrator and chat agent.
        
        Args:
            processed_results: Results from log processing
        """
        self.processed_results = processed_results
        
        # Update chat agent with processed results if it exists
        if self.chat_agent:
            self.chat_agent.processed_results = processed_results
            self.logger.info(f"Injected processed results into chat agent: {len(processed_results) if isinstance(processed_results, list) else 'dict'} items")
    
    def get_summary_result(self) -> Optional[Dict[str, Any]]:
        """
        Get the result from the summary agent.
        
        Returns:
            Dict containing the summary result or None if not available
        """
        if not self.summary_agent:
            return None
        
        return self.summary_agent.get_result()
    
    def get_summary_status(self) -> Dict[str, Any]:
        """
        Get the current status of the summary agent.
        
        Returns:
            Dict containing the summary agent status
        """
        if not self.summary_agent:
            return {"status": "not_initialized"}
        
        return self.summary_agent.get_summary_status()
    
    def get_chat_status(self) -> Dict[str, Any]:
        """
        Get the current status of the chat agent.
        
        Returns:
            Dict containing the chat agent status
        """
        if not self.chat_agent:
            return {"status": "not_initialized"}
        
        return self.chat_agent.get_chat_status()
    
    def get_overall_status(self) -> Dict[str, Any]:
        """
        Get the overall status of the orchestrator and all agents.
        
        Returns:
            Dict containing comprehensive status information
        """
        return {
            "orchestrator": {
                "session_id": self._current_session_id,
                "is_initialized": self._is_initialized,
                "agents_started": self._agents_started,
                "timestamp": datetime.now().isoformat()
            },
            "agent_manager": self.agent_manager.get_execution_summary(),
            "summary_agent": self.get_summary_status(),
            "chat_agent": self.get_chat_status()
        }
    
    def is_summary_ready(self) -> bool:
        """Check if the summary is ready and available"""
        if not self.summary_agent:
            return False
        
        return (self.summary_agent.is_completed() and 
                self.summary_agent.get_result() is not None and
                self.summary_agent.get_result().get("status") == "success")
    
    def is_chat_ready(self) -> bool:
        """Check if the chat agent is ready to process messages"""
        if not self.chat_agent:
            return False
        
        return self.chat_agent.is_running() or self.chat_agent.is_completed()
    
    def wait_for_summary(self, timeout: float = 60.0) -> bool:
        """
        Wait for the summary agent to complete.
        
        Args:
            timeout: Maximum time to wait in seconds
            
        Returns:
            bool: True if summary completed, False if timeout
        """
        if not self.summary_agent:
            return False
        
        import time
        start_time = time.time()
        
        while not self.is_summary_ready():
            if time.time() - start_time > timeout:
                self.logger.warning(f"Timeout waiting for summary completion after {timeout}s")
                return False
            
            time.sleep(0.5)
        
        return True
    
    def stop_agents(self) -> bool:
        """
        Stop all running agents gracefully.
        
        Returns:
            bool: True if all agents stopped successfully
        """
        try:
            self.logger.info("Stopping all agents")
            
            success = True
            
            if self.summary_agent and self.summary_agent.is_running():
                if not self.summary_agent.stop():
                    success = False
                    self.logger.error("Failed to stop summary agent")
            
            if self.chat_agent and self.chat_agent.is_running():
                if not self.chat_agent.stop():
                    success = False
                    self.logger.error("Failed to stop chat agent")
            
            self._agents_started = False
            
            if success:
                self.logger.info("All agents stopped successfully")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error stopping agents: {str(e)}", exc_info=True)
            return False
    
    def reset_session(self) -> bool:
        """
        Reset the current session and reinitialize agents.
        
        Returns:
            bool: True if reset successful
        """
        try:
            self.logger.info("Resetting session")
            
            # Stop existing agents
            self.stop_agents()
            
            # Reset state
            self._current_session_id = None
            self._session_data = {}
            self._is_initialized = False
            self._agents_started = False
            
            # Clear agent references
            self.summary_agent = None
            self.chat_agent = None
            
            # Create new agent manager
            self.agent_manager = AgentManager("main_orchestrator")
            
            self.logger.info("Session reset successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Error resetting session: {str(e)}", exc_info=True)
            return False
    
    def get_session_id(self) -> Optional[str]:
        """Get the current session ID"""
        return self._current_session_id
    
    def __str__(self) -> str:
        return f"AgentOrchestrator(session={self._current_session_id}, initialized={self._is_initialized})"
    
    def __repr__(self) -> str:
        return f"<AgentOrchestrator: {self}>" 