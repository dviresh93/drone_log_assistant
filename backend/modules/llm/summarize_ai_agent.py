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

from modules.llm.utils.prompt_builder import PromptBuilder
from modules.llm.utils.output_parser import (
    SingleLogAnalysis, BatchLogAnalysis,
    single_log_parser, batch_log_parser,
    get_format_instructions, extract_json_from_mixed_content
)
from config.llm.llm_settings import (
    DEFAULT_LLM_MODEL, DEFAULT_MAX_TOKENS,
    DEFAULT_TEMPERATURE, MAX_RETRIES, INITIAL_RETRY_DELAY
)
from config.ulg_app_thr.constants import LOG_DIR, LOG_FILE_PATTERN

# Initialize logger
logger = logging.getLogger(__name__)

class SummarizeUlogAgent():
    def __init__(self, base_module_class): 
        self.base_log_parser_module = base_module_class
        
        # Initialize LangChain components
        # You should set the API key in your environment or config
        self.llm = ChatOpenAI(model=DEFAULT_LLM_MODEL, temperature=DEFAULT_TEMPERATURE)
    
    def process_ulog_results_ai(self, report_type="detailed"):
        """
        Process drone log data through the LLM using LCEL.
        
        Args:
            report_type: Type of report to generate ("detailed", "concise", or "summary")
            
        Returns:
            Either a structured Pydantic model or string depending on parsing success
        """
        # Get the log file and content
        log_file_path = self._get_latest_log_file()
        log_content = self._read_log_file(log_file_path)
        
        # Build the prompt using the appropriate template
        prompt_text = self._prepare_prompt(log_content, report_type)
        
        # Call the LLM with better error handling
        result = self._improved_llm_call(prompt_text)
        
        # Process the LLM result
        return self._process_llm_result(result, log_file_path)
    
    def _prepare_prompt(self, log_content: str, report_type: str) -> str:
        """
        Prepare the prompt for the LLM based on log content and report type.
        
        Args:
            log_content: The content of the log file
            report_type: Type of report to generate
            
        Returns:
            The formatted prompt text ready to send to the LLM
        """
        logger.info(f"Log content length: {len(log_content) if log_content else 0}")
        
        # Determine if we're dealing with a single log file or multiple files
        log_output = self.base_log_parser_module.log_files
        is_single_file = self._is_single_log_file(log_output)
        
        # Create a prompt builder and use the appropriate template
        builder = PromptBuilder()
        
        if is_single_file:
            # Set up the template for single file
            builder.use_template("single_file", report_type)
            builder.with_structured_output(SingleLogAnalysis)
            self.parser_model = SingleLogAnalysis
        else:
            # Set up the template for batch files
            builder.use_template("batch_files", report_type)
            builder.with_structured_output(BatchLogAnalysis)
            self.parser_model = BatchLogAnalysis
        
        # Build the template without substitutions
        template_text = builder.build(log_content)
        
        # MANUALLY replace the placeholder to avoid template parsing issues
        prompt_text = template_text.replace("{log_content}", log_content)
        
        logger.debug("Prompt preview: " + 
                    (prompt_text[:500] + "..." if len(prompt_text) > 500 else prompt_text))
        
        return prompt_text
    
    def _process_llm_result(self, result: Optional[str], log_file_path: Optional[str]) -> Union[Dict[str, Any], str, SingleLogAnalysis, BatchLogAnalysis]:
        """
        Process the LLM response into a structured format.
        
        Args:
            result: The raw LLM response text
            log_file_path: Path to the processed log file
            
        Returns:
            Structured data or raw text if parsing fails
        """
        logger.debug("LLM response preview: " + 
                    (result[:500] + "..." if result and len(result) > 500 else str(result)))
        
        # Process the result if not None
        if result is not None:
            # Clean the response to remove markdown code block markers
            cleaned_result = self._clean_llm_response(result)
            
            try:
                # Use the existing function to extract JSON
                json_data = extract_json_from_mixed_content(cleaned_result)
                
                if json_data:
                    try:
                        # If we need to convert to a Pydantic model
                        if hasattr(self, 'parser_model') and self.parser_model:
                            return self.parser_model(**json_data)
                        return json_data
                    except Exception as e:
                        logger.error(f"Error converting to Pydantic model: {e}")
                        return json_data
                else:
                    logger.error("Failed to extract JSON from LLM response")
                    return cleaned_result
            except Exception as e:
                logger.error(f"Error parsing LLM response: {e}")
                # Fall back to returning the cleaned response
                return cleaned_result
        else:
            # Return a fallback response if the LLM returned None
            return self._create_fallback_response(log_file_path)
    
    def _create_fallback_response(self, log_file_path: Optional[str]) -> Dict[str, Any]:
        """
        Create a fallback response for when the LLM fails.
        
        Args:
            log_file_path: Path to the log file that was being processed
            
        Returns:
            A structured response with error information
        """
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
                    logger.info(f"Attempt {attempt+1} to call LLM API")
                    
                    # Call the API
                    response = client.chat.completions.create(
                        model=DEFAULT_LLM_MODEL,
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
            logger.error(f"Unexpected error setting up LLM call: {str(e)}")
            return None
    
    def _get_latest_log_file(self) -> Optional[str]:
        """
        Get the path to the latest log file in the logs directory.
        
        Returns:
            Path to the latest log file or None if no files found
        """
        # Use constants instead of hardcoded paths
        log_dir = LOG_DIR
        
        # If the path doesn't start with /, assume it's relative to current directory
        if not log_dir.startswith('/'):
            # Handle the case where code is run from different directory
            if not os.path.exists(log_dir) and os.path.exists(log_dir.replace("backend/", "")):
                log_dir = log_dir.replace("backend/", "")
        
        # Look for all log files in the directory using the pattern from constants
        log_files = glob.glob(f"{log_dir}/{LOG_FILE_PATTERN}")
        
        if not log_files:
            logger.warning(f"No log files found in {log_dir}")
            return None
        
        # Get the latest log file by modification time
        latest_log = max(log_files, key=os.path.getmtime)
        logger.info(f"Latest log file: {latest_log}")
        return latest_log
    
    def _read_log_file(self, file_path: Optional[str]) -> str:
        """
        Read content from a log file.
        
        Args:
            file_path: Path to the log file to read
            
        Returns:
            Content of the log file or error message
        """
        if not file_path or not os.path.exists(file_path):
            logger.warning(f"Log file not found: {file_path}")
            return "No log data available"
        
        try:
            with open(file_path, 'r') as file:
                content = file.read()
                return content
        except Exception as e:
            logger.error(f"Error reading log file {file_path}: {str(e)}")
            return f"Error reading log file: {str(e)}"
    
    def _is_single_log_file(self, log_output: Any) -> bool:
        """
        Determine if we're dealing with a single log file or multiple files.
        
        Args:
            log_output: The log data to evaluate
            
        Returns:
            True if dealing with a single file, False otherwise
        """
        if isinstance(log_output, dict) and len(log_output) == 1:
            return True
        elif isinstance(log_output, list) and len(log_output) == 1:
            return True
        elif not isinstance(log_output, (dict, list)) or 'filename' in str(log_output).lower():
            return True
        return False
    
    def _clean_llm_response(self, response: str) -> str:
        """
        Clean the LLM response by removing markdown code block markers.
        
        Args:
            response: The raw LLM response
            
        Returns:
            Cleaned response text
        """
        if not response:
            return ""
        
        # Remove markdown code block markers
        cleaned = response.replace("```json", "").replace("```", "").strip()
        
        return cleaned