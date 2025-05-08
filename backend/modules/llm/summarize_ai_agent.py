from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from langchain.output_parsers import PydanticOutputParser
from langchain_core.runnables import RunnablePassthrough, RunnableLambda
import os
import logging
import glob
from typing import Union, Dict, Any, Optional, List
from datetime import datetime
from pydantic import ValidationError
import json
import traceback
import time
import openai
import threading

from modules.llm.utils.prompt_builder import PromptBuilder
from modules.llm.utils.output_parser import (
    SingleLogAnalysis, BatchLogAnalysis,
    single_log_parser, batch_log_parser,
    get_format_instructions, extract_json_from_mixed_content
)
from config.llm.llm_settings import (
    LLM_PROVIDER, DEFAULT_OPENAI_MODEL, DEFAULT_OLLAMA_MODEL,
    OLLAMA_BASE_URL, DEFAULT_MAX_TOKENS, DEFAULT_TEMPERATURE,
    MAX_RETRIES, INITIAL_RETRY_DELAY
)
from config.ulg_app_thr.constants import LOG_DIR, LOG_FILE_PATTERN

# Import Ollama client if using Ollama
if LLM_PROVIDER == "ollama":
    from modules.llm.ollama_client import OllamaClient

# Initialize logger
logger = logging.getLogger(__name__)

# Global variables for cooldown
_last_summary_time = 0
_summary_cooldown = 60  # seconds
_summary_in_progress = False
_summary_lock = threading.Lock()
_auto_summary_enabled = False  # Disable automatic summary generation by default

class SummarizeUlogAgent():
    def __init__(self, base_module_class): 
        self.base_log_parser_module = base_module_class
        self.logger = logging.getLogger(__name__)
        
        # Initialize LLM client based on provider
        if LLM_PROVIDER == "ollama":
            self.llm_client = OllamaClient(
                base_url=OLLAMA_BASE_URL,
                model=DEFAULT_OLLAMA_MODEL
            )
            logger.info(f"Using Ollama LLM provider with model {DEFAULT_OLLAMA_MODEL}")
        else:
            # Default to OpenAI
            self.llm = ChatOpenAI(model=DEFAULT_OPENAI_MODEL, temperature=DEFAULT_TEMPERATURE)
            logger.info(f"Using OpenAI LLM provider with model {DEFAULT_OPENAI_MODEL}")
    
    def process_ulog_results_ai(self, report_type="detailed", force=False, manual_trigger_enabled=False):
        """
        Process drone log data through the LLM using LCEL.
        
        Args:
            report_type: Type of report to generate ("detailed", "concise", or "summary")
            force: Force processing even if cooldown period hasn't elapsed
            manual_trigger: Whether this was manually triggered by the user
            
        Returns:
            Either a structured Pydantic model or string depending on parsing success
        """
        global _last_summary_time, _summary_in_progress, _summary_lock, _auto_summary_enabled
        
        # Skip automatic generation if not manually triggered and auto-summary is disabled
        print("********************* Ai summary trigger *****************************")
        print(manual_trigger_enabled, _auto_summary_enabled)
        if manual_trigger_enabled and not _auto_summary_enabled and not force:
            logger.info("Skipping automatic summary generation (disabled)")
            return {"status": "skipped", "message": "Automatic summary generation is disabled"}
        
        # Check if summary generation is already in progress
        with _summary_lock:
            if _summary_in_progress and not force:
                logger.info("Summary generation already in progress, skipping")
                return {"status": "in_progress", "message": "Summary generation already in progress"}
            
            # Check cooldown period
            current_time = time.time()
            if not force and not manual_trigger and current_time - _last_summary_time < _summary_cooldown:
                logger.info(f"Skipping summary generation - cooldown period ({_summary_cooldown}s) not elapsed")
                return {"status": "cooldown", "message": f"Cooldown period ({_summary_cooldown}s) not elapsed"}
            
            # Set the flag to indicate processing is starting
            _summary_in_progress = True
            _last_summary_time = current_time
        
        try:
            # Get the log file and content
            log_file_path = self._get_latest_log_file()
            log_content = self._read_log_file(log_file_path)
            
            # Build the prompt using the appropriate template
            prompt_text = self._prepare_prompt(log_content, report_type)
            
            # Call the LLM with better error handling
            result = self._improved_llm_call(prompt_text)
            logger.info("********************************************")
            logger.info("LLM Response received")
            logger.info("********************************************")
            
            # Process the LLM result
            processed_result = self._process_llm_result(result, log_file_path)
            
            return processed_result
        except Exception as e:
            logger.error(f"Error in process_ulog_results_ai: {str(e)}", exc_info=True)
            return {"status": "error", "message": f"Error processing log: {str(e)}"}
        finally:
            # Always reset the in-progress flag when done
            with _summary_lock:
                _summary_in_progress = False
    
    def get_ai_generated_summary(self, log_file=None, force=False):
        """Generate an AI summary of the ulog parser results."""
        # This method is now just a wrapper around process_ulog_results_ai
        # with the "detailed" report type
        logger.info("Calling get_ai_generated_summary")
        
        # Only proceed if forced or if not in cooldown period
        if not force:
            global _last_summary_time
            current_time = time.time()
            if current_time - _last_summary_time < _summary_cooldown:
                logger.info(f"Skipping get_ai_generated_summary - cooldown period ({_summary_cooldown}s) not elapsed")
                return None
        
        logger.info("=== Starting get_ai_generated_summary ===")
        return self.process_ulog_results_ai(report_type="detailed", force=force, manual_trigger=True)
    
    def _get_latest_log_file(self):
        """Get the latest log file from the logs directory."""
        try:
            # Get all log files matching the pattern
            log_files = glob.glob(os.path.join(LOG_DIR, LOG_FILE_PATTERN))
            
            if not log_files:
                logger.warning(f"No log files found in {LOG_DIR} matching {LOG_FILE_PATTERN}")
                return None
                
            # Sort by modification time (newest first)
            latest_log = max(log_files, key=os.path.getmtime)
            logger.info(f"Latest log file: {latest_log}")
            return latest_log
        except Exception as e:
            logger.error(f"Error getting latest log file: {str(e)}", exc_info=True)
            return None
    
    def _read_log_file(self, log_file_path):
        """Read the content of a log file."""
        if not log_file_path:
            return "No log file available"
            
        try:
            with open(log_file_path, 'r') as f:
                content = f.read()
            logger.info(f"Log content length: {len(content)}")
            return content
        except Exception as e:
            logger.error(f"Error reading log file {log_file_path}: {str(e)}", exc_info=True)
            return f"Error reading log file: {str(e)}"
    
    def _prepare_prompt(self, log_content, report_type="detailed"):
        """Prepare the prompt for the LLM."""
        try:
            prompt_builder = PromptBuilder()
            return prompt_builder.build_single_file_prompt(log_content, report_type)
        except Exception as e:
            logger.error(f"Error preparing prompt: {str(e)}", exc_info=True)
            return f"Error preparing prompt: {str(e)}"
    
    def _process_llm_result(self, result, log_file_path):
        """Process the LLM result."""
        if not result or result.startswith("Error:"):
            logger.error(f"LLM returned error or empty result: {result}")
            return self._create_error_response(log_file_path)
            
        try:
            # Try to extract JSON from the response
            json_str = extract_json_from_mixed_content(result)
            if not json_str:
                logger.error("Failed to extract JSON from LLM response")
                return self._create_error_response(log_file_path)
                
            # Parse the JSON
            data = json.loads(json_str)
            
            # Add the log filename if not present
            if "log_filename" not in data or not data["log_filename"]:
                data["log_filename"] = os.path.basename(log_file_path) if log_file_path else "unknown"
                
            return data
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error: {str(e)}")
            return self._create_error_response(log_file_path)
        except Exception as e:
            logger.error(f"Error processing LLM result: {str(e)}", exc_info=True)
            return self._create_error_response(log_file_path)
    
    def _create_error_response(self, log_file_path):
        """Create a structured error response."""
        return {
            "log_filename": os.path.basename(log_file_path) if log_file_path else "unknown",
            "drone_type": "Unknown",
            "firmware_version": "Unknown",
            "flight_duration": 0,
            "key_findings": ["LLM returned no response - check API configuration"],
            "issues": [
                {
                    "issue_type": "LLM Error",
                    "description": "LLM call failed to return a response",
                    "severity": "Critical"
                }
            ],
            "recommendations": ["Check API keys and rate limits for your LLM provider"]
        }
    
    def _improved_llm_call(self, prompt_text: str) -> Optional[str]:
        """
        Make an improved call to the LLM with better error handling.
        
        Args:
            prompt_text: The processed prompt text
            
        Returns:
            The LLM response or None if there was an error
        """
        try:
            # Use the appropriate LLM provider
            if LLM_PROVIDER == "ollama":
                return self._call_ollama(prompt_text)
            else:
                return self._call_openai(prompt_text)
                
        except Exception as e:
            logger.error(f"Unexpected error in LLM call: {str(e)}", exc_info=True)
            return None
    
    def _call_ollama(self, prompt, system_prompt=None):
        """Call Ollama with the given prompt and system prompt."""
        try:
            # For all prompts, use chunking to avoid context window issues
            return self.llm_client.generate_with_chunking(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=0.1,
                max_tokens=4000,
                timeout=60,  # Increased timeout for each chunk
                retry_count=2  # Reduced retry count to avoid excessive waiting
            )
        except Exception as e:
            self.logger.error(f"Error calling Ollama: {str(e)}", exc_info=True)
            return f"Error: {str(e)}"
    
    def _call_openai(self, prompt_text: str) -> Optional[str]:
        """
        Call the OpenAI API.
        
        Args:
            prompt_text: The prompt text to send
            
        Returns:
            The generated text or None if there was an error
        """
        try:
            # Set up API key - ensure your environment has this set
            api_key = os.environ.get("OPENAI_API_KEY")
            if not api_key:
                logger.error("OPENAI_API_KEY environment variable not set")
                return None
            
            # Initialize client
            client = openai.OpenAI(api_key=api_key)
            
            # Use the retry delay from settings
            retry_delay = INITIAL_RETRY_DELAY
            
            for attempt in range(MAX_RETRIES):
                try:
                    logger.info(f"Attempt {attempt+1} to call OpenAI API")
                    
                    # Call the API
                    response = client.chat.completions.create(
                        model=DEFAULT_OPENAI_MODEL,
                        messages=[
                            {"role": "system", "content": "You are a drone analyst expert."},
                            {"role": "user", "content": prompt_text}
                        ],
                        temperature=DEFAULT_TEMPERATURE,
                        max_tokens=DEFAULT_MAX_TOKENS
                    )
                    
                    # Extract the response content
                    if response and response.choices and len(response.choices) > 0:
                        return response.choices[0].message.content
                    else:
                        logger.warning("API returned empty response structure")
                        return None
                    
                except openai.RateLimitError:
                    if attempt < MAX_RETRIES - 1:
                        logger.warning(f"Rate limit exceeded. Waiting {retry_delay} seconds...")
                        time.sleep(retry_delay)
                        retry_delay *= 2  # Exponential backoff
                    else:
                        logger.error("Rate limit exceeded after all retries")
                        return None
                except Exception as e:
                    logger.error(f"Error calling OpenAI API: {str(e)}")
                    return None
            
            return None
            
        except ImportError:
            logger.error("OpenAI package not installed. Install with: pip install openai")
            return None
        except Exception as e:
            logger.error(f"Unexpected error setting up OpenAI call: {str(e)}")
            return None

    # Add a method to enable/disable auto-summary
    @staticmethod
    def set_auto_summary_enabled(enabled=False):
        """Enable or disable automatic summary generation."""
        global _auto_summary_enabled
        _auto_summary_enabled = enabled
        logger.info(f"Auto-summary generation {'enabled' if enabled else 'disabled'}")
        return {"status": "success", "auto_summary_enabled": enabled}