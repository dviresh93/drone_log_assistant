import logging
import threading
import time
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime
from enum import Enum

from .base_agent import BaseAgent, AgentStatus

class AgentManagerStatus(Enum):
    """Agent manager status enumeration"""
    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"
    ERROR = "error"
    STOPPED = "stopped"

class AgentManager:
    """
    Manages multiple agents and their lifecycle.
    Provides coordination, state tracking, and result aggregation.
    """
    
    def __init__(self, manager_id: str = "default"):
        """
        Initialize the agent manager.
        
        Args:
            manager_id: Unique identifier for this manager instance
        """
        self.manager_id = manager_id
        self.logger = logging.getLogger(f"{__name__}.{manager_id}")
        
        # Agent management
        self._agents: Dict[str, BaseAgent] = {}
        self._agent_results: Dict[str, Any] = {}
        self._agent_errors: Dict[str, Exception] = {}
        
        # State management
        self.status = AgentManagerStatus.IDLE
        self._lock = threading.Lock()
        self._start_time: Optional[datetime] = None
        self._end_time: Optional[datetime] = None
        
        # Event callbacks
        self._completion_callbacks: List[Callable] = []
        self._error_callbacks: List[Callable] = []
        
        self.logger.info(f"AgentManager {manager_id} initialized")
    
    def register_agent(self, agent: BaseAgent) -> bool:
        """
        Register an agent with the manager.
        
        Args:
            agent: The agent to register
            
        Returns:
            bool: True if registered successfully, False otherwise
        """
        with self._lock:
            if agent.agent_id in self._agents:
                self.logger.warning(f"Agent {agent.agent_id} is already registered")
                return False
            
            self._agents[agent.agent_id] = agent
            
            # Add status callbacks to track agent completion
            agent.add_status_callback(AgentStatus.COMPLETED, self._on_agent_completed)
            agent.add_status_callback(AgentStatus.ERROR, self._on_agent_error)
            
            self.logger.info(f"Registered agent: {agent}")
            return True
    
    def unregister_agent(self, agent_id: str) -> bool:
        """
        Unregister an agent from the manager.
        
        Args:
            agent_id: ID of the agent to unregister
            
        Returns:
            bool: True if unregistered successfully, False otherwise
        """
        with self._lock:
            if agent_id not in self._agents:
                self.logger.warning(f"Agent {agent_id} is not registered")
                return False
            
            agent = self._agents[agent_id]
            if agent.is_running():
                self.logger.info(f"Stopping running agent {agent_id} before unregistering")
                agent.stop()
            
            del self._agents[agent_id]
            self._agent_results.pop(agent_id, None)
            self._agent_errors.pop(agent_id, None)
            
            self.logger.info(f"Unregistered agent: {agent_id}")
            return True
    
    def start_agent(self, agent_id: str, **kwargs) -> bool:
        """
        Start a specific agent.
        
        Args:
            agent_id: ID of the agent to start
            **kwargs: Arguments to pass to the agent
            
        Returns:
            bool: True if started successfully, False otherwise
        """
        with self._lock:
            if agent_id not in self._agents:
                self.logger.error(f"Agent {agent_id} is not registered")
                return False
            
            agent = self._agents[agent_id]
            success = agent.start(**kwargs)
            
            if success:
                self.logger.info(f"Started agent: {agent_id}")
                if self.status == AgentManagerStatus.IDLE:
                    self.status = AgentManagerStatus.RUNNING
                    self._start_time = datetime.now()
            
            return success
    
    def start_all_agents(self, agent_kwargs: Optional[Dict[str, Dict]] = None) -> bool:
        """
        Start all registered agents.
        
        Args:
            agent_kwargs: Optional dictionary mapping agent_id to kwargs for that agent
            
        Returns:
            bool: True if all agents started successfully, False otherwise
        """
        agent_kwargs = agent_kwargs or {}
        success = True
        
        with self._lock:
            if not self._agents:
                self.logger.warning("No agents registered to start")
                return False
            
            self.status = AgentManagerStatus.RUNNING
            self._start_time = datetime.now()
            
            for agent_id, agent in self._agents.items():
                kwargs = agent_kwargs.get(agent_id, {})
                if not agent.start(**kwargs):
                    self.logger.error(f"Failed to start agent: {agent_id}")
                    success = False
                else:
                    self.logger.info(f"Started agent: {agent_id}")
        
        return success
    
    def stop_agent(self, agent_id: str, timeout: float = 30.0) -> bool:
        """
        Stop a specific agent.
        
        Args:
            agent_id: ID of the agent to stop
            timeout: Maximum time to wait for graceful shutdown
            
        Returns:
            bool: True if stopped successfully, False otherwise
        """
        with self._lock:
            if agent_id not in self._agents:
                self.logger.error(f"Agent {agent_id} is not registered")
                return False
            
            agent = self._agents[agent_id]
            success = agent.stop(timeout)
            
            if success:
                self.logger.info(f"Stopped agent: {agent_id}")
            
            return success
    
    def stop_all_agents(self, timeout: float = 30.0) -> bool:
        """
        Stop all running agents.
        
        Args:
            timeout: Maximum time to wait for graceful shutdown per agent
            
        Returns:
            bool: True if all agents stopped successfully, False otherwise
        """
        success = True
        
        with self._lock:
            for agent_id, agent in self._agents.items():
                if agent.is_running():
                    if not agent.stop(timeout):
                        self.logger.error(f"Failed to stop agent: {agent_id}")
                        success = False
                    else:
                        self.logger.info(f"Stopped agent: {agent_id}")
            
            if success:
                self.status = AgentManagerStatus.STOPPED
                self._end_time = datetime.now()
        
        return success
    
    def get_agent_status(self, agent_id: str) -> Optional[AgentStatus]:
        """Get the status of a specific agent"""
        agent = self._agents.get(agent_id)
        return agent.get_status() if agent else None
    
    def get_agent_result(self, agent_id: str) -> Optional[Any]:
        """Get the result of a specific agent"""
        return self._agent_results.get(agent_id)
    
    def get_agent_error(self, agent_id: str) -> Optional[Exception]:
        """Get the error of a specific agent"""
        return self._agent_errors.get(agent_id)
    
    def get_all_results(self) -> Dict[str, Any]:
        """Get results from all agents"""
        return self._agent_results.copy()
    
    def get_all_errors(self) -> Dict[str, Exception]:
        """Get errors from all agents"""
        return self._agent_errors.copy()
    
    def get_agent_statuses(self) -> Dict[str, AgentStatus]:
        """Get status of all agents"""
        return {agent_id: agent.get_status() for agent_id, agent in self._agents.items()}
    
    def are_all_agents_completed(self) -> bool:
        """Check if all agents have completed (successfully or with error)"""
        if not self._agents:
            return False
        
        for agent in self._agents.values():
            if agent.get_status() not in [AgentStatus.COMPLETED, AgentStatus.ERROR, AgentStatus.STOPPED]:
                return False
        
        return True
    
    def are_any_agents_running(self) -> bool:
        """Check if any agents are currently running"""
        return any(agent.is_running() for agent in self._agents.values())
    
    def get_running_agents(self) -> List[str]:
        """Get list of agent IDs that are currently running"""
        return [agent_id for agent_id, agent in self._agents.items() if agent.is_running()]
    
    def get_completed_agents(self) -> List[str]:
        """Get list of agent IDs that have completed successfully"""
        return [agent_id for agent_id, agent in self._agents.items() if agent.is_completed()]
    
    def get_failed_agents(self) -> List[str]:
        """Get list of agent IDs that have failed"""
        return [agent_id for agent_id, agent in self._agents.items() if agent.has_error()]
    
    def wait_for_completion(self, timeout: Optional[float] = None) -> bool:
        """
        Wait for all agents to complete.
        
        Args:
            timeout: Maximum time to wait in seconds (None for no timeout)
            
        Returns:
            bool: True if all agents completed, False if timeout occurred
        """
        start_time = time.time()
        
        while not self.are_all_agents_completed():
            if timeout and (time.time() - start_time) > timeout:
                self.logger.warning(f"Timeout waiting for agent completion after {timeout}s")
                return False
            
            time.sleep(0.1)  # Small sleep to prevent busy waiting
        
        # Update manager status
        with self._lock:
            if self.get_failed_agents():
                self.status = AgentManagerStatus.ERROR
            else:
                self.status = AgentManagerStatus.COMPLETED
            
            self._end_time = datetime.now()
        
        return True
    
    def add_completion_callback(self, callback: Callable[['AgentManager'], None]):
        """Add a callback to be called when all agents complete"""
        self._completion_callbacks.append(callback)
    
    def add_error_callback(self, callback: Callable[['AgentManager', str, Exception], None]):
        """Add a callback to be called when an agent encounters an error"""
        self._error_callbacks.append(callback)
    
    def _on_agent_completed(self, agent_id: str, status: AgentStatus):
        """Internal callback for when an agent completes"""
        agent = self._agents.get(agent_id)
        if agent:
            self._agent_results[agent_id] = agent.get_result()
            self.logger.info(f"Agent {agent_id} completed successfully")
            
            # Check if all agents are done
            if self.are_all_agents_completed():
                self._trigger_completion_callbacks()
    
    def _on_agent_error(self, agent_id: str, status: AgentStatus):
        """Internal callback for when an agent encounters an error"""
        agent = self._agents.get(agent_id)
        if agent:
            error = agent.get_error()
            self._agent_errors[agent_id] = error
            self.logger.error(f"Agent {agent_id} encountered an error: {str(error)}")
            
            # Trigger error callbacks
            for callback in self._error_callbacks:
                try:
                    callback(self, agent_id, error)
                except Exception as e:
                    self.logger.error(f"Error in error callback: {str(e)}", exc_info=True)
            
            # Check if all agents are done
            if self.are_all_agents_completed():
                self._trigger_completion_callbacks()
    
    def _trigger_completion_callbacks(self):
        """Trigger all completion callbacks"""
        with self._lock:
            if self.get_failed_agents():
                self.status = AgentManagerStatus.ERROR
            else:
                self.status = AgentManagerStatus.COMPLETED
            
            self._end_time = datetime.now()
        
        for callback in self._completion_callbacks:
            try:
                callback(self)
            except Exception as e:
                self.logger.error(f"Error in completion callback: {str(e)}", exc_info=True)
    
    def get_execution_summary(self) -> Dict[str, Any]:
        """Get a summary of the execution"""
        execution_time = None
        if self._start_time and self._end_time:
            execution_time = (self._end_time - self._start_time).total_seconds()
        
        return {
            "manager_id": self.manager_id,
            "status": self.status.value,
            "execution_time": execution_time,
            "total_agents": len(self._agents),
            "completed_agents": len(self.get_completed_agents()),
            "failed_agents": len(self.get_failed_agents()),
            "running_agents": len(self.get_running_agents()),
            "agent_statuses": {agent_id: agent.get_status().value for agent_id, agent in self._agents.items()},
            "results_available": list(self._agent_results.keys()),
            "errors": {agent_id: str(error) for agent_id, error in self._agent_errors.items()}
        }
    
    def __str__(self) -> str:
        return f"AgentManager({self.manager_id})[{self.status.value}] - {len(self._agents)} agents"
    
    def __repr__(self) -> str:
        return f"<AgentManager: {self}>" 