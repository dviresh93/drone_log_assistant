"""
MCP Integration Logging Utility
Provides enhanced logging capabilities for debugging MCP integration.
"""

import logging
import json
import time
from typing import Dict, Any, Optional
from datetime import datetime

class MCPLogger:
    """
    Enhanced logger for MCP integration debugging.
    Provides structured logging with timing and context tracking.
    """
    
    def __init__(self, name: str = "mcp_logger"):
        """Initialize the MCP logger."""
        self.logger = logging.getLogger(name)
        self.session_id = f"mcp_{int(time.time())}"
        self.context_stack = []
    
    def start_session(self, session_info: Dict[str, Any]):
        """Start a new MCP session with context."""
        self.session_id = f"mcp_{int(time.time())}"
        self.context_stack = []
        
        self.logger.info(f"[SESSION_START] New MCP session: {self.session_id}")
        self.logger.info(f"[SESSION_START] Session info: {json.dumps(session_info, indent=2)}")
    
    def log_tool_selection(self, user_query: str, decision: bool, reasoning: str = None):
        """Log tool selection decision."""
        self.logger.info(f"[TOOL_SELECTION] Query: '{user_query}'")
        self.logger.info(f"[TOOL_SELECTION] Decision: {'CONSULT_EXPERT' if decision else 'USE_LOCAL_DATA'}")
        if reasoning:
            self.logger.debug(f"[TOOL_SELECTION] Reasoning: {reasoning}")
    
    def log_mcp_call(self, tool_name: str, query: str, context: Dict[str, Any] = None):
        """Log MCP tool call."""
        self.logger.info(f"[MCP_CALL] Tool: {tool_name}")
        self.logger.info(f"[MCP_CALL] Query: '{query}'")
        if context:
            self.logger.debug(f"[MCP_CALL] Context keys: {list(context.keys())}")
            self.logger.debug(f"[MCP_CALL] Context size: {len(json.dumps(context))} chars")
    
    def log_mcp_response(self, tool_name: str, success: bool, response_data: Any = None, error: str = None):
        """Log MCP tool response."""
        status = "SUCCESS" if success else "FAILED"
        self.logger.info(f"[MCP_RESPONSE] Tool: {tool_name}, Status: {status}")
        
        if success and response_data:
            if isinstance(response_data, dict):
                response_text = response_data.get('response', '')
                self.logger.info(f"[MCP_RESPONSE] Response length: {len(response_text)} chars")
                self.logger.debug(f"[MCP_RESPONSE] Full response: {response_text}")
            else:
                self.logger.info(f"[MCP_RESPONSE] Response type: {type(response_data)}")
                self.logger.debug(f"[MCP_RESPONSE] Response: {response_data}")
        
        if error:
            self.logger.warning(f"[MCP_RESPONSE] Error: {error}")
    
    def log_response_synthesis(self, user_query: str, local_context: str, px4_response: str, final_response: str):
        """Log response synthesis process."""
        self.logger.info(f"[SYNTHESIS] User query: '{user_query}'")
        self.logger.info(f"[SYNTHESIS] Local context length: {len(local_context) if local_context else 0} chars")
        self.logger.info(f"[SYNTHESIS] PX4 response length: {len(px4_response) if px4_response else 0} chars")
        self.logger.info(f"[SYNTHESIS] Final response length: {len(final_response)} chars")
        self.logger.debug(f"[SYNTHESIS] Final response preview: {final_response[:200]}...")
    
    def log_performance(self, operation: str, duration: float, details: Dict[str, Any] = None):
        """Log performance metrics."""
        self.logger.info(f"[PERFORMANCE] {operation}: {duration:.3f}s")
        if details:
            self.logger.debug(f"[PERFORMANCE] Details: {json.dumps(details, indent=2)}")
    
    def log_error(self, operation: str, error: Exception, context: Dict[str, Any] = None):
        """Log errors with context."""
        self.logger.error(f"[ERROR] {operation}: {str(error)}")
        if context:
            self.logger.debug(f"[ERROR] Context: {json.dumps(context, indent=2)}")
    
    def log_debug_info(self, message: str, data: Any = None):
        """Log debug information."""
        self.logger.debug(f"[DEBUG] {message}")
        if data:
            self.logger.debug(f"[DEBUG] Data: {json.dumps(data, indent=2)}")

class MCPTimingContext:
    """Context manager for timing MCP operations."""
    
    def __init__(self, logger: MCPLogger, operation: str):
        self.logger = logger
        self.operation = operation
        self.start_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        self.logger.logger.info(f"[TIMING] Starting: {self.operation}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = time.time() - self.start_time
        self.logger.log_performance(self.operation, duration)
        
        if exc_type:
            self.logger.log_error(self.operation, exc_val)

def setup_mcp_logging(level: str = "INFO", log_file: str = "logs/mcp_integration.log"):
    """Setup MCP-specific logging configuration."""
    import logging.config
    import yaml
    import os
    
    # Create logs directory if it doesn't exist
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    
    # Configure logging
    logging_config = {
        'version': 1,
        'disable_existing_loggers': False,
        'formatters': {
            'detailed': {
                'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                'datefmt': '%Y-%m-%d %H:%M:%S'
            }
        },
        'handlers': {
            'console': {
                'class': 'logging.StreamHandler',
                'level': level,
                'formatter': 'detailed',
                'stream': 'ext://sys.stdout'
            },
            'file': {
                'class': 'logging.handlers.RotatingFileHandler',
                'level': 'DEBUG',
                'formatter': 'detailed',
                'filename': log_file,
                'maxBytes': 10485760,  # 10MB
                'backupCount': 5
            }
        },
        'loggers': {
            'modules.mcp': {
                'level': 'DEBUG',
                'handlers': ['console', 'file'],
                'propagate': False
            },
            'agents.chat_agent_confidence': {
                'level': 'DEBUG',
                'handlers': ['console', 'file'],
                'propagate': False
            },
            'modules.response': {
                'level': 'DEBUG',
                'handlers': ['console', 'file'],
                'propagate': False
            }
        }
    }
    
    logging.config.dictConfig(logging_config)
    logging.getLogger().info(f"MCP logging configured with level: {level}")

def create_mcp_log_summary(log_file: str = "logs/mcp_integration.log") -> Dict[str, Any]:
    """Create a summary of MCP integration logs."""
    import re
    from collections import defaultdict
    
    summary = {
        'total_operations': 0,
        'successful_operations': 0,
        'failed_operations': 0,
        'tool_selections': defaultdict(int),
        'mcp_calls': defaultdict(int),
        'response_syntheses': 0,
        'performance_metrics': defaultdict(list)
    }
    
    try:
        with open(log_file, 'r') as f:
            for line in f:
                if '[TOOL_SELECTION]' in line:
                    summary['tool_selections']['total'] += 1
                    if 'CONSULT_EXPERT' in line:
                        summary['tool_selections']['expert'] += 1
                    elif 'USE_LOCAL_DATA' in line:
                        summary['tool_selections']['local'] += 1
                
                elif '[MCP_CALL]' in line:
                    summary['mcp_calls']['total'] += 1
                
                elif '[MCP_RESPONSE]' in line:
                    summary['total_operations'] += 1
                    if 'SUCCESS' in line:
                        summary['successful_operations'] += 1
                    elif 'FAILED' in line:
                        summary['failed_operations'] += 1
                
                elif '[SYNTHESIS]' in line:
                    summary['response_syntheses'] += 1
                
                elif '[PERFORMANCE]' in line:
                    # Extract timing information
                    match = re.search(r'(\w+): ([\d.]+)s', line)
                    if match:
                        operation = match.group(1)
                        duration = float(match.group(2))
                        summary['performance_metrics'][operation].append(duration)
    
    except FileNotFoundError:
        summary['error'] = f"Log file not found: {log_file}"
    
    return summary 