import logging
import os
import sys
from datetime import datetime
from typing import Optional
from logging.handlers import RotatingFileHandler

class AgentLogger:
    """
    Centralized logging configuration for the agent system.
    Provides structured logging with different levels and outputs.
    """
    
    def __init__(self, log_dir: str = "logs/agents"):
        """
        Initialize the agent logging system.
        
        Args:
            log_dir: Directory to store log files
        """
        self.log_dir = log_dir
        self.ensure_log_directory()
        
        # Configure logging levels
        self.log_levels = {
            "DEBUG": logging.DEBUG,
            "INFO": logging.INFO,
            "WARNING": logging.WARNING,
            "ERROR": logging.ERROR,
            "CRITICAL": logging.CRITICAL
        }
        
        # Setup logging configuration
        self.setup_logging()
    
    def ensure_log_directory(self):
        """Ensure the log directory exists"""
        os.makedirs(self.log_dir, exist_ok=True)
    
    def setup_logging(self):
        """Setup comprehensive logging configuration"""
        # Create formatters
        detailed_formatter = logging.Formatter(
            '%(asctime)s | %(name)s | %(levelname)s | %(funcName)s:%(lineno)d | %(message)s'
        )
        
        simple_formatter = logging.Formatter(
            '%(asctime)s | %(levelname)s | %(message)s'
        )
        
        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.INFO)
        
        # Clear existing handlers
        root_logger.handlers.clear()
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(simple_formatter)
        root_logger.addHandler(console_handler)
        
        # Main agent log file
        main_log_file = os.path.join(self.log_dir, "agents_main.log")
        main_file_handler = RotatingFileHandler(
            main_log_file, 
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5
        )
        main_file_handler.setLevel(logging.INFO)
        main_file_handler.setFormatter(detailed_formatter)
        root_logger.addHandler(main_file_handler)
        
        # Error log file
        error_log_file = os.path.join(self.log_dir, "agents_errors.log")
        error_file_handler = RotatingFileHandler(
            error_log_file,
            maxBytes=5*1024*1024,  # 5MB
            backupCount=3
        )
        error_file_handler.setLevel(logging.ERROR)
        error_file_handler.setFormatter(detailed_formatter)
        root_logger.addHandler(error_file_handler)
        
        # Setup specific loggers for different components
        self.setup_component_loggers(detailed_formatter)
    
    def setup_component_loggers(self, formatter):
        """Setup specific loggers for different agent components"""
        components = [
            "modules.agents.base_agent",
            "modules.agents.agent_manager", 
            "modules.agents.summary_agent",
            "modules.agents.chat_agent",
            "modules.agents.agent_orchestrator",
            "modules.templates.template_manager"
        ]
        
        for component in components:
            logger = logging.getLogger(component)
            
            # Component-specific log file
            component_name = component.split('.')[-1]
            log_file = os.path.join(self.log_dir, f"{component_name}.log")
            
            file_handler = RotatingFileHandler(
                log_file,
                maxBytes=5*1024*1024,  # 5MB
                backupCount=2
            )
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(formatter)
            
            logger.addHandler(file_handler)
            logger.setLevel(logging.DEBUG)
    
    def get_logger(self, name: str) -> logging.Logger:
        """
        Get a logger instance for a specific component.
        
        Args:
            name: Name of the logger
            
        Returns:
            logging.Logger: Configured logger instance
        """
        return logging.getLogger(name)
    
    def log_agent_event(self, agent_id: str, event: str, details: Optional[str] = None):
        """
        Log a specific agent event.
        
        Args:
            agent_id: ID of the agent
            event: Event description
            details: Optional additional details
        """
        logger = self.get_logger("agent_events")
        message = f"Agent {agent_id}: {event}"
        if details:
            message += f" | {details}"
        logger.info(message)
    
    def log_performance_metric(self, component: str, metric: str, value: float, unit: str = ""):
        """
        Log performance metrics.
        
        Args:
            component: Component name
            metric: Metric name
            value: Metric value
            unit: Optional unit
        """
        logger = self.get_logger("performance")
        message = f"{component} | {metric}: {value}"
        if unit:
            message += f" {unit}"
        logger.info(message)
    
    def log_error_with_context(self, component: str, error: Exception, context: dict):
        """
        Log an error with additional context.
        
        Args:
            component: Component where error occurred
            error: The exception
            context: Additional context information
        """
        logger = self.get_logger(component)
        context_str = " | ".join([f"{k}={v}" for k, v in context.items()])
        logger.error(f"Error in {component}: {str(error)} | Context: {context_str}", exc_info=True)
    
    @staticmethod
    def setup_agent_logging(log_dir: str = "logs/agents") -> 'AgentLogger':
        """
        Static method to setup agent logging system.
        
        Args:
            log_dir: Directory for log files
            
        Returns:
            AgentLogger: Configured logger instance
        """
        return AgentLogger(log_dir)

# Global logger instance
_agent_logger: Optional[AgentLogger] = None

def get_agent_logger() -> AgentLogger:
    """Get the global agent logger instance"""
    global _agent_logger
    if _agent_logger is None:
        _agent_logger = AgentLogger.setup_agent_logging()
    return _agent_logger

def setup_agent_logging(log_dir: str = "logs/agents"):
    """Setup the global agent logging system"""
    global _agent_logger
    _agent_logger = AgentLogger.setup_agent_logging(log_dir) 