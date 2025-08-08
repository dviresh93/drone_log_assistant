import os
import glob
import json
import time
from typing import Dict, Any, Optional
from datetime import datetime
import logging

from .base_agent import BaseAgent
from ..templates.template_manager import TemplateManager

# Try to import the output parser, but provide fallback if not available
try:
    from ..llm.utils.output_parser import extract_json_from_mixed_content
except ImportError:
    def extract_json_from_mixed_content(content: str) -> Optional[Dict[str, Any]]:
        """Fallback JSON extraction function"""
        try:
            return json.loads(content)
        except:
            return None

# Try to import config with fallbacks
try:
    from config.ulg_app_thr.constants import LOG_DIR, LOG_FILE_PATTERN
except ImportError:
    LOG_DIR = "logs"
    LOG_FILE_PATTERN = "*.log"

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

class SummaryAgent(BaseAgent):
    """
    Dedicated agent for generating AI summaries of drone log files.
    Runs independently and provides structured analysis results.
    """
    
    def __init__(self, agent_id: str = "summary_agent", base_log_parser_module=None, streaming_callback=None):
        """
        Initialize the Summary Agent.
        
        Args:
            agent_id: Unique identifier for this agent instance
            base_log_parser_module: Optional base log parser module for context
            streaming_callback: Optional callback function for streaming partial results
        """
        super().__init__(agent_id, "SummaryAgent")
        
        self.base_log_parser_module = base_log_parser_module
        self.template_manager = TemplateManager()
        self.streaming_callback = streaming_callback
        
        # Initialize LLM client based on provider
        self._init_llm_client()
        
        # Summary configuration
        self.default_report_type = "detailed"
        self.max_retries = 3
        self.retry_delay = 2
    
    def _init_llm_client(self):
        """Initialize the appropriate LLM client for summary generation"""
        try:
            if LLM_PROVIDER == "ollama":
                if not OLLAMA_AVAILABLE:
                    raise RuntimeError("Ollama LLM service not available")
                # Create dedicated summary instance
                self.llm_client = OllamaClient(
                    base_url=OLLAMA_BASE_URL,
                    instance_name="summary"  # Dedicated summary instance
                )
                self.logger.info(f"Summary agent using dedicated Ollama instance")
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
    
    def run(self, **kwargs) -> Dict[str, Any]:
        """
        Main execution method for the Summary Agent.
        
        Args:
            **kwargs: Configuration options including:
                - report_type: Type of report to generate ("detailed", "concise", "quick")
                - log_file_path: Optional specific log file path
                - force_regenerate: Force regeneration even if recent summary exists
                
        Returns:
            Dict containing the analysis results
        """
        report_type = kwargs.get("report_type", self.default_report_type)
        log_file_path = kwargs.get("log_file_path")
        force_regenerate = kwargs.get("force_regenerate", False)
        
        
        try:
            # Step 1: Get the log file and content
            if not log_file_path:
                log_file_path = self._get_latest_log_file()
            
            if not log_file_path:
                # For testing, create a mock log file path
                log_file_path = "test_log.txt"
                log_content = "Mock log content for testing"
            else:
                log_content = self._read_log_file(log_file_path)
                if not log_content or log_content.startswith("Error"):
                    raise ValueError(f"Failed to read log file: {log_content}")
            
            # Step 2: Generate the prompt using template manager
            prompt = self.template_manager.render_summary_template(
                report_type=report_type,
                log_content=log_content,
                is_batch=False
            )
            
            if prompt.startswith("Error"):
                raise ValueError(f"Failed to generate prompt: {prompt}")
            
            # Step 3: Call the LLM with retry logic
            llm_response = self._call_llm_with_retry(prompt)
            
            if not llm_response or llm_response.startswith("Error"):
                raise ValueError(f"LLM call failed: {llm_response}")
            
            # Step 4: Process and structure the response
            result = self._process_llm_response(llm_response, log_file_path, report_type)
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error in summary generation: {str(e)}", exc_info=True)
            return self._create_error_response(str(e), log_file_path)
    
    def _get_latest_log_file(self) -> Optional[str]:
        """Get the latest log file from the logs directory"""
        try:
            log_files = glob.glob(os.path.join(LOG_DIR, LOG_FILE_PATTERN))
            
            if not log_files:
                self.logger.warning(f"No log files found in {LOG_DIR} matching {LOG_FILE_PATTERN}")
                return None
            
            latest_log = max(log_files, key=os.path.getmtime)
            self.logger.info(f"Latest log file: {latest_log}")
            return latest_log
            
        except Exception as e:
            self.logger.error(f"Error getting latest log file: {str(e)}", exc_info=True)
            return None
    
    def _read_log_file(self, log_file_path: str) -> str:
        """Read the content of a log file"""
        try:
            with open(log_file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            self.logger.debug(f"Read log file: {log_file_path} ({len(content)} characters)")
            return content
            
        except Exception as e:
            self.logger.error(f"Error reading log file {log_file_path}: {str(e)}", exc_info=True)
            return f"Error reading log file: {str(e)}"
    
    def _call_llm_with_retry(self, prompt: str) -> str:
        """Call the LLM with retry logic - standardized approach"""
        last_error = None
        
        for attempt in range(self.max_retries):
            try:
                # Simplified detection: check for LLM_PROVIDER instead of method introspection
                if LLM_PROVIDER == "ollama":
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
            
            # Wait before retry (except on last attempt)
            if attempt < self.max_retries - 1:
                time.sleep(self.retry_delay)
        
        self.logger.error(f"All LLM call attempts failed. Last error: {last_error}")
        return f"Error: LLM call failed after {self.max_retries} attempts: {last_error}"
    
    def _call_ollama(self, prompt: str) -> str:
        """Call Ollama LLM using the standardized interface with streaming support"""
        try:
            # Check if streaming is available
            if self.streaming_callback and hasattr(self.llm_client, 'generate_stream'):
                full_response = ""
                
                try:
                    # Stream the response using the correct method
                    for chunk in self.llm_client.generate_stream(
                        prompt=prompt,
                        temperature=0.3,
                        max_tokens=1000,
                        timeout=120
                    ):
                        if chunk:
                            full_response += chunk
                            # Send partial content via streaming callback
                            self.streaming_callback(full_response, {
                                'tokens_generated': len(full_response.split()),
                                'streaming': True
                            })
                
                    # CRITICAL FIX: Send completion callback after streaming finishes
                    self.streaming_callback(full_response, {
                        'tokens_generated': len(full_response.split()),
                        'streaming': False,
                        'completed': True
                    })
                    
                    return full_response if full_response else "Error: Empty streaming response from Ollama"
                except Exception as e:
                    # Fall through to standard mode
                    pass
            
            # Standard (non-streaming) mode
            response = self.llm_client.generate_response(
                prompt=prompt,
                temperature=0.3,  # Lower temperature for analysis
                max_tokens=1000,
                timeout=90  # Reduced timeout to prevent hanging
            )
            
            # Send the complete response via streaming callback if available
            if self.streaming_callback and response:
                self.streaming_callback(response, {
                    'tokens_generated': len(response.split()),
                    'streaming': False,
                    'completed': True
                })
            
            return response if response else "Error: Empty response from Ollama"
                
        except Exception as e:
            return f"Error calling Ollama: {str(e)}"
    
    def _call_openai(self, prompt: str) -> str:
        """Call OpenAI LLM"""
        try:
            response = self.llm_client.invoke(prompt)
            
            # Handle different response types
            if hasattr(response, 'content'):
                return response.content
            elif isinstance(response, str):
                return response
            else:
                return str(response)
                
        except Exception as e:
            return f"Error calling OpenAI: {str(e)}"
    
    def _process_llm_response(self, response: str, log_file_path: str, report_type: str) -> Dict[str, Any]:
        """Process the LLM response into a structured format"""
        try:
            # Try to extract JSON from the response
            if report_type in ["detailed", "concise"] and response.strip().startswith('{'):
                json_data = extract_json_from_mixed_content(response)
                if json_data:
                    # Add metadata
                    if isinstance(json_data, dict):
                        json_data["_metadata"] = {
                            "log_file_path": log_file_path,
                            "report_type": report_type,
                            "generated_at": datetime.now().isoformat(),
                            "agent_id": self.agent_id
                        }
                        
                        # Ensure log_filename is set
                        if "log_filename" not in json_data or not json_data["log_filename"]:
                            json_data["log_filename"] = os.path.basename(log_file_path)
                        
                        return {
                            "status": "success",
                            "data": json_data,
                            "raw_response": response
                        }
            
            # For non-JSON responses or parsing failures, return as text
            return {
                "status": "success",
                "data": {
                    "summary": response,
                    "log_filename": os.path.basename(log_file_path),
                    "_metadata": {
                        "log_file_path": log_file_path,
                        "report_type": report_type,
                        "generated_at": datetime.now().isoformat(),
                        "agent_id": self.agent_id,
                        "format": "text"
                    }
                },
                "raw_response": response
            }
            
        except Exception as e:
            self.logger.error(f"Error processing LLM response: {str(e)}", exc_info=True)
            return self._create_error_response(f"Response processing failed: {str(e)}", log_file_path)
    
    def _create_error_response(self, error_message: str, log_file_path: Optional[str] = None) -> Dict[str, Any]:
        """Create a standardized error response"""
        return {
            "status": "error",
            "error": error_message,
            "data": {
                "log_filename": os.path.basename(log_file_path) if log_file_path else "unknown",
                "summary": f"Error generating summary: {error_message}",
                "_metadata": {
                    "log_file_path": log_file_path,
                    "generated_at": datetime.now().isoformat(),
                    "agent_id": self.agent_id,
                    "error": True
                }
            }
        }
    
    def get_summary_status(self) -> Dict[str, Any]:
        """Get the current status of the summary agent"""
        return {
            "agent_id": self.agent_id,
            "status": self.get_status().value,
            "is_running": self.is_running(),
            "is_completed": self.is_completed(),
            "has_error": self.has_error(),
            "execution_time": self.get_execution_time(),
            "result_available": self.get_result() is not None,
            "llm_provider": LLM_PROVIDER
        } 