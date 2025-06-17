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

# Request-specific tracking instead of global blocking
_active_requests = {}
_requests_lock = threading.Lock()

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
    
    def generate_summary(self, report_type="detailed"):
        """
        Generate AI summary of the drone log data.
        Simplified single-purpose method.
        
        Args:
            report_type: Type of report to generate ("detailed", "concise", or "summary")
            
        Returns:
            Structured summary data or error response
        """
        # Remove global blocking - different report types should be independent requests
        
        try:
            logger.info(f"🚀 Starting AI summary generation with report_type: {report_type}")
            logger.info(f"🤖 Using LLM model: {getattr(self.llm_client, 'model', 'unknown')}")
            
            # Get the log file and content
            logger.info("📁 Step 1: Getting latest log file...")
            log_file_path = self._get_latest_log_file()
            if not log_file_path:
                logger.error("❌ No log file found")
                return {"status": "error", "message": "No log file available"}
                
            logger.info(f"📄 Step 2: Reading log file: {log_file_path}")
            log_content = self._read_log_file(log_file_path)
            logger.info(f"📊 Log content length: {len(log_content) if log_content else 0} chars")
            
            if not log_content or log_content.startswith("Error"):
                logger.error("❌ Failed to read log content")
                return {"status": "error", "message": "Failed to read log content"}
            
            # Build the prompt using the appropriate template
            logger.info("🔨 Step 3: Building prompt...")
            prompt_text = self._prepare_prompt(log_content, report_type)
            logger.info(f"💭 Prompt length: {len(prompt_text) if prompt_text else 0} chars")
            
            if not prompt_text or prompt_text.startswith("Error"):
                logger.error("❌ Failed to build prompt")
                return {"status": "error", "message": "Failed to build prompt"}
            
            # Call the LLM
            logger.info("🤖 Step 4: Calling LLM...")
            import time
            start_time = time.time()
            result = self._improved_llm_call(prompt_text)
            elapsed = time.time() - start_time
            logger.info(f"✅ LLM Response received in {elapsed:.1f}s")
            
            # Process the LLM result
            logger.info("🔄 Step 5: Processing result...")
            processed_result = self._process_llm_result(result, log_file_path)
            logger.info("🎉 Summary generation completed")
            
            return processed_result
        except Exception as e:
            logger.error(f"Error in generate_summary: {str(e)}", exc_info=True)
            return {"status": "error", "message": f"Error processing log: {str(e)}"}
        finally:
            # No longer using global flag
            pass

    def generate_summary_stream(self, report_type="detailed"):
        """
        Generate AI summary with streaming response.
        
        Args:
            report_type: Type of report to generate ("detailed", "concise", or "summary")
            
        Yields:
            Streaming chunks of the summary generation process
        """
        try:
            logger.info(f"🚀 Starting streaming AI summary generation with report_type: {report_type}")
            
            # Get the log file and content
            logger.info("📁 Step 1: Getting latest log file...")
            log_file_path = self._get_latest_log_file()
            if not log_file_path:
                logger.error("❌ No log file found")
                yield {"error": "No log file available"}
                return
                
            logger.info(f"📄 Step 2: Reading log file: {log_file_path}")
            log_content = self._read_log_file(log_file_path)
            logger.info(f"📊 Log content length: {len(log_content) if log_content else 0} chars")
            
            if not log_content or log_content.startswith("Error"):
                logger.error("❌ Failed to read log content")
                yield {"error": "Failed to read log content"}
                return
            
            # Build the prompt using the appropriate template
            logger.info("🔨 Step 3: Building prompt...")
            prompt_text = self._prepare_prompt(log_content, report_type)
            logger.info(f"💭 Prompt length: {len(prompt_text) if prompt_text else 0} chars")
            
            if not prompt_text or prompt_text.startswith("Error"):
                logger.error("❌ Failed to build prompt")
                yield {"error": "Failed to build prompt"}
                return
            
            # Stream the LLM response
            logger.info("🤖 Step 4: Starting streaming LLM call...")
            if LLM_PROVIDER == "ollama":
                logger.info("🚀 Starting Ollama streaming directly...")
                accumulated_text = ""
                chunk_count = 0
                for chunk in self._call_ollama_stream(prompt_text):
                    chunk_count += 1
                    if chunk.startswith("Error:"):
                        yield {"error": chunk}
                        return
                    accumulated_text += chunk
                    yield {"chunk": chunk, "accumulated": accumulated_text}
                
                # Process the final result
                logger.info(f"🔄 Step 5: Processing final result with {chunk_count} chunks, {len(accumulated_text)} chars")
                processed_result = self._process_llm_result(accumulated_text, log_file_path)
                yield {"final": processed_result}
            else:
                # For non-streaming providers, fall back to regular method
                result = self._improved_llm_call(prompt_text)
                processed_result = self._process_llm_result(result, log_file_path)
                yield {"final": processed_result}
                
        except Exception as e:
            logger.error(f"Error in generate_summary_stream: {str(e)}", exc_info=True)
            yield {"error": f"Error processing log: {str(e)}"}
        finally:
            logger.info("🎉 Streaming summary generation completed")
    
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
            # Log the raw response for debugging (first 200 chars)
            logger.debug(f"Raw LLM response preview: {result[:200]}...")
            
            # Try to extract JSON from the response
            json_data = extract_json_from_mixed_content(result)
            if not json_data:
                logger.error("Failed to extract JSON from LLM response")
                logger.debug(f"Full LLM response: {result}")  # Log full response for debugging
                return self._create_error_response(log_file_path)
                
            # extract_json_from_mixed_content already returns parsed JSON (dict), no need to parse again
            data = json_data
            
            # Add the log filename if not present
            if "log_filename" not in data or not data["log_filename"]:
                data["log_filename"] = os.path.basename(log_file_path) if log_file_path else "unknown"
                
            logger.info(f"Successfully processed LLM result with {len(data.get('issues', []))} issues")
            return data
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error: {str(e)}")
            logger.debug(f"Raw LLM response: {result}")  # Log full response for debugging
            return self._create_error_response(log_file_path)
        except Exception as e:
            logger.error(f"Error processing LLM result: {str(e)}", exc_info=True)
            logger.debug(f"Raw LLM response: {result}")  # Log full response for debugging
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
            # For concise reports, use regular generate to avoid chunking overhead
            if len(prompt) < 4000:  # Threshold for using regular generate
                return self.llm_client.generate(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    temperature=0.1,
                    max_tokens=2000,  # Reduced for concise reports
                    timeout=300,  # Increased timeout to 5 minutes
                    retry_count=1   # Reduced retry count
                )
            else:
                # Use chunking for larger prompts
                return self.llm_client.generate_with_chunking(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    temperature=0.1,
                    max_tokens=4000,
                    timeout=300,  # Increased timeout to 5 minutes
                    retry_count=1   # Reduced retry count
                )
        except Exception as e:
            self.logger.error(f"Error calling Ollama: {str(e)}", exc_info=True)
            return f"Error: {str(e)}"

    def _call_ollama_stream(self, prompt, system_prompt=None):
        """Call Ollama with streaming response using our existing client."""
        try:
            logger.info("🔄 Using existing OllamaClient for streaming...")
            logger.info(f"📝 Prompt length: {len(prompt)} chars")
            logger.info(f"🎯 Model: {self.llm_client.model}")
            
            # Use our existing OllamaClient.generate_stream method that was working
            stream_generator = self.llm_client.generate_stream(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=0.1,
                max_tokens=4000,
                timeout=600,
                retry_count=3
            )
            
            logger.info("✅ Stream generator created successfully")
            logger.info("🔄 Starting to iterate over stream...")
            
            chunk_count = 0
            for chunk in stream_generator:
                chunk_count += 1
                logger.info(f"📦 Yielding chunk {chunk_count}: {len(chunk) if chunk else 0} chars")
                yield chunk
                
            logger.info(f"🏁 Stream iteration completed with {chunk_count} chunks")
            
        except Exception as e:
            logger.error(f"❌ Error calling Ollama stream: {str(e)}", exc_info=True)
            yield f"Error: {str(e)}"
    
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