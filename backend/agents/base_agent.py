import logging
import threading
import time
from abc import ABC, abstractmethod
from enum import Enum
from typing import Dict, Any, Optional, Callable
from datetime import datetime

class AgentStatus(Enum):
    """Agent status enumeration"""
    IDLE = "idle"
    RUNNING = "running" 
    COMPLETED = "completed"
    ERROR = "error"
    STOPPED = "stopped"

class BaseAgent(ABC):
    """
    Base class for all agents in the system.
    Provides common functionality for lifecycle management, logging, and state tracking.
    """
    
    def __init__(self, agent_id: str, name: str):
        """
        Initialize the base agent.
        
        Args:
            agent_id: Unique identifier for this agent instance
            name: Human-readable name for the agent
        """
        self.agent_id = agent_id
        self.name = name
        self.status = AgentStatus.IDLE
        self.logger = logging.getLogger(f"{__name__}.{self.name}")
        
        # Threading and state management
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._lock = threading.Lock()
        
        # Results and error tracking
        self._result: Optional[Any] = None
        self._error: Optional[Exception] = None
        self._start_time: Optional[datetime] = None
        self._end_time: Optional[datetime] = None
        
        # Callbacks for status changes
        self._status_callbacks: Dict[AgentStatus, list] = {status: [] for status in AgentStatus}
        
        self.logger.info(f"Agent {self.name} ({self.agent_id}) initialized")
    
    def start(self, **kwargs) -> bool:
        """
        Start the agent execution in a separate thread.
        
        Args:
            **kwargs: Arguments to pass to the agent's run method
            
        Returns:
            bool: True if started successfully, False otherwise
        """
        with self._lock:
            if self.status == AgentStatus.RUNNING:
                self.logger.warning(f"Agent {self.name} is already running")
                return False
            
            try:
                self._reset_state()
                self._thread = threading.Thread(
                    target=self._run_wrapper,
                    args=(kwargs,),
                    name=f"{self.name}-{self.agent_id}"
                )
                self._thread.daemon = True
                self._thread.start()
                
                self._set_status(AgentStatus.RUNNING)
                self._start_time = datetime.now()
                
                self.logger.info(f"Agent {self.name} started successfully")
                return True
                
            except Exception as e:
                self.logger.error(f"Failed to start agent {self.name}: {str(e)}", exc_info=True)
                self._error = e
                self._set_status(AgentStatus.ERROR)
                return False
    
    def stop(self, timeout: float = 30.0) -> bool:
        """
        Stop the agent execution gracefully.
        
        Args:
            timeout: Maximum time to wait for graceful shutdown
            
        Returns:
            bool: True if stopped successfully, False otherwise
        """
        with self._lock:
            if self.status not in [AgentStatus.RUNNING]:
                self.logger.info(f"Agent {self.name} is not running, nothing to stop")
                return True
            
            self.logger.info(f"Stopping agent {self.name}")
            self._stop_event.set()
            
            if self._thread and self._thread.is_alive():
                self._thread.join(timeout=timeout)
                
                if self._thread.is_alive():
                    self.logger.warning(f"Agent {self.name} did not stop gracefully within {timeout}s")
                    return False
            
            self._set_status(AgentStatus.STOPPED)
            self._end_time = datetime.now()
            self.logger.info(f"Agent {self.name} stopped successfully")
            return True
    
    def get_status(self) -> AgentStatus:
        """Get the current status of the agent"""
        return self.status
    
    def get_result(self) -> Optional[Any]:
        """Get the result of the agent execution"""
        return self._result
    
    def get_error(self) -> Optional[Exception]:
        """Get any error that occurred during execution"""
        return self._error
    
    def get_execution_time(self) -> Optional[float]:
        """Get the execution time in seconds"""
        if self._start_time and self._end_time:
            return (self._end_time - self._start_time).total_seconds()
        return None
    
    def is_running(self) -> bool:
        """Check if the agent is currently running"""
        return self.status == AgentStatus.RUNNING
    
    def is_completed(self) -> bool:
        """Check if the agent has completed successfully"""
        return self.status == AgentStatus.COMPLETED
    
    def has_error(self) -> bool:
        """Check if the agent encountered an error"""
        return self.status == AgentStatus.ERROR
    
    def add_status_callback(self, status: AgentStatus, callback: Callable[[str, AgentStatus], None]):
        """
        Add a callback to be called when the agent reaches a specific status.
        
        Args:
            status: The status to watch for
            callback: Function to call with (agent_id, status) when status is reached
        """
        self._status_callbacks[status].append(callback)
    
    def _run_wrapper(self, kwargs: Dict[str, Any]):
        """Internal wrapper for the run method with error handling"""
        try:
            self.logger.info(f"Agent {self.name} execution started")
            result = self.run(**kwargs)
            
            with self._lock:
                self._result = result
                self._set_status(AgentStatus.COMPLETED)
                self._end_time = datetime.now()
                
            execution_time = self.get_execution_time()
            self.logger.info(f"Agent {self.name} completed successfully in {execution_time:.2f}s")
            
        except Exception as e:
            self.logger.error(f"Agent {self.name} encountered an error: {str(e)}", exc_info=True)
            
            with self._lock:
                self._error = e
                self._set_status(AgentStatus.ERROR)
                self._end_time = datetime.now()
    
    def _set_status(self, new_status: AgentStatus):
        """Internal method to set status and trigger callbacks"""
        old_status = self.status
        self.status = new_status
        
        self.logger.debug(f"Agent {self.name} status changed: {old_status.value} -> {new_status.value}")
        
        # Trigger callbacks for this status
        for callback in self._status_callbacks[new_status]:
            try:
                callback(self.agent_id, new_status)
            except Exception as e:
                self.logger.error(f"Error in status callback: {str(e)}", exc_info=True)
    
    def _reset_state(self):
        """Reset the agent state for a new execution"""
        self._result = None
        self._error = None
        self._start_time = None
        self._end_time = None
        self._stop_event.clear()
    
    def should_stop(self) -> bool:
        """Check if the agent should stop execution"""
        return self._stop_event.is_set()
    
    @abstractmethod
    def run(self, **kwargs) -> Any:
        """
        Main execution method for the agent.
        This method should be implemented by subclasses.
        
        Args:
            **kwargs: Arguments passed from the start method
            
        Returns:
            Any: The result of the agent execution
        """
        pass
    
    def __str__(self) -> str:
        return f"{self.name}({self.agent_id})[{self.status.value}]"
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}: {self}>" 