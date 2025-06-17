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
            
            # Create chat agent with reference to summary agent
            self.chat_agent = ChatAgent(
                agent_id=f"chat_{session_id}",
                summary_agent=self.summary_agent
            )
            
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
        if not self.chat_agent or not self.chat_agent.is_running():
            return {
                "status": "error",
                "message": "Chat agent is not running",
                "response": "Chat service is not available. Please try again later."
            }
        
        try:
            response = self.chat_agent.process_message(
                user_message, 
                flight_id or self._current_session_id
            )
            
            self.logger.info(f"Processed chat message, status: {response.get('status')}")
            return response
            
        except Exception as e:
            self.logger.error(f"Error processing chat message: {str(e)}", exc_info=True)
            return {
                "status": "error",
                "message": f"Error processing message: {str(e)}",
                "response": "I encountered an error processing your message. Please try again."
            }
    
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