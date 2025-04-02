from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from langchain.output_parsers import PydanticOutputParser
from langchain_core.runnables import RunnablePassthrough, RunnableLambda
import os
from modules.llm.utils.prompt_builder import PromptBuilder
from modules.llm.utils.output_parser import (
    SingleLogAnalysis, BatchLogAnalysis,
    single_log_parser, batch_log_parser,
    get_format_instructions, extract_json_from_mixed_content
)
from typing import Union, Dict, Any
import glob
from datetime import datetime
from pydantic import ValidationError
import json
import traceback

class SummarizeUlogAgent():
    def __init__(self, base_module_class): 
        self.base_log_parser_module = base_module_class
        
        # Initialize LangChain components
        # You should set the API key in your environment or config
        self.llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0.7)
    
    def process_ulog_results_ai(self, report_type="detailed"):
        """
        Process drone log data through the LLM using LCEL.
        
        Args:
            report_type: Type of report to generate ("detailed", "concise", or "summary")
            
        Returns:
            Either a structured Pydantic model or string depending on parsing success
        """
        # Get the path to the latest log file
        log_file_path = self._get_latest_log_file()
        
        # Read the log file content
        log_content = self._read_log_file(log_file_path)
        
        # Print debug info
        print(f"Processing log file: {log_file_path}")
        print(f"Log content length: {len(log_content) if log_content else 0}")
        
        # Determine if we're dealing with a single log file or multiple files
        log_output = self.base_log_parser_module.log_files
        is_single_file = self._is_single_log_file(log_output)
        
        # Create a prompt builder and use the appropriate template
        builder = PromptBuilder()
        
        if is_single_file:
            # Set up the template for single file
            builder.use_template("single_file", report_type)
            builder.with_structured_output(SingleLogAnalysis)
            parser_model = SingleLogAnalysis
        else:
            # Set up the template for batch files
            builder.use_template("batch_files", report_type)
            builder.with_structured_output(BatchLogAnalysis)
            parser_model = BatchLogAnalysis
        
        # Build the template without substitutions
        template_text = builder.build(log_content)
        
        # MANUALLY replace the placeholder to avoid template parsing issues
        prompt_text = template_text.replace("{log_content}", log_content)
        
        print("prompt getting sent to llm ")
        print(prompt_text[:500] + "..." if len(prompt_text) > 500 else prompt_text)
        print("*********************************")
        
        # Call the LLM with better error handling
        result = self._improved_llm_call(prompt_text)
        
        print("response from llm")
        print(result)
        print("************************************")
        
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
                        if parser_model:
                            return parser_model(**json_data)
                        return json_data
                    except Exception as e:
                        print(f"Error converting to Pydantic model: {e}")
                        return json_data
                else:
                    print("Failed to extract JSON from LLM response")
                    return cleaned_result
            except Exception as e:
                print(f"Error parsing LLM response: {e}")
                # Fall back to returning the cleaned response
                return cleaned_result
        else:
            # Return a fallback response if the LLM returned None
            return {
                "log_filename": log_file_path.split("/")[-1] if log_file_path else "unknown",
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
    
    def _improved_llm_call(self, prompt_text):
        """
        Make an improved call to the LLM with better error handling.
        
        Args:
            prompt_text: The processed prompt text
            
        Returns:
            The LLM response or None if there was an error
        """
        # Import necessary libraries based on your LLM service
        try:
            # Example for OpenAI - modify for your specific LLM provider
            import os
            import time
            import openai
            
            # Set up API key - ensure your environment has this set
            api_key = os.environ.get("OPENAI_API_KEY")
            if not api_key:
                print("ERROR: OPENAI_API_KEY environment variable not set")
                return None
            
            # Initialize client
            client = openai.OpenAI(api_key=api_key)
            
            # Print API key status (first few chars only for security)
            print(f"Using API key: {api_key[:4]}...")
            
            # Handle retry logic for API rate limits
            max_retries = 3
            retry_delay = 5  # seconds
            
            for attempt in range(max_retries):
                try:
                    print(f"Attempt {attempt+1} to call LLM API")
                    
                    # Call the API
                    response = client.chat.completions.create(
                        model="gpt-3.5-turbo",  # or your model of choice
                        messages=[
                            {"role": "system", "content": "You are a drone analyst expert."},
                            {"role": "user", "content": prompt_text}
                        ],
                        temperature=0.1,  # lower temperature for more deterministic output
                        max_tokens=1500
                    )
                    
                    # Extract the response content
                    if response and response.choices and len(response.choices) > 0:
                        return response.choices[0].message.content
                    else:
                        print("API returned empty response structure")
                        return None
                    
                except openai.RateLimitError:
                    if attempt < max_retries - 1:
                        print(f"Rate limit exceeded. Waiting {retry_delay} seconds...")
                        time.sleep(retry_delay)
                        retry_delay *= 2  # Exponential backoff
                    else:
                        print("Rate limit exceeded after all retries")
                        return None
                except Exception as e:
                    print(f"Error calling OpenAI API: {str(e)}")
                    return None
            
            return None
            
        except ImportError:
            print("OpenAI package not installed. Install with: pip install openai")
            return None
        except Exception as e:
            print(f"Unexpected error setting up LLM call: {str(e)}")
            return None
    
    def _get_latest_log_file(self):
        """Get the path to the latest log file in the logs directory"""
        log_dir = "logs/ulog_parser_app_report"
        # If the path doesn't start with /, assume it's relative to current directory
        if not log_dir.startswith('/'):
            # Handle the case where code is run from different directory
            if not os.path.exists(log_dir) and os.path.exists(log_dir.replace("backend/", "")):
                log_dir = log_dir.replace("backend/", "")
        
        # Look for all log files in the directory
        log_files = glob.glob(f"{log_dir}/*.txt")
        
        if not log_files:
            print(f"No log files found in {log_dir}")
            return None
        
        # Get the latest log file by modification time
        latest_log = max(log_files, key=os.path.getmtime)
        print(f"Latest log file: {latest_log}")
        return latest_log
    
    def _read_log_file(self, file_path):
        """Read content from a log file"""
        if not file_path or not os.path.exists(file_path):
            print(f"Log file not found: {file_path}")
            return "No log data available"
        
        try:
            with open(file_path, 'r') as file:
                content = file.read()
                return content
        except Exception as e:
            print(f"Error reading log file {file_path}: {str(e)}")
            return f"Error reading log file: {str(e)}"
    
    def _is_single_log_file(self, log_output):
        """Determine if we're dealing with a single log file or multiple files."""
        if isinstance(log_output, dict) and len(log_output) == 1:
            return True
        elif isinstance(log_output, list) and len(log_output) == 1:
            return True
        elif not isinstance(log_output, (dict, list)) or 'filename' in str(log_output).lower():
            return True
        return False
    
    def _get_single_file_detailed_prompt(self):
        """
        Return a detailed prompt template for single log file analysis.
        """
        return PromptTemplate(
            input_variables=["log_content"],
            template="""
            You are a specialist in analyzing drone flight logs processed by the uLog parser tool. Based on the following log data from a single flight:
            
            {log_content}
            
            Provide a comprehensive analysis of this flight log with the following structure:
            
            1. Flight Overview:
               * Summarize the overall flight performance
               * Indicate if the flight passed all checks or had issues
               * Mention the flight duration if available
            
            2. Key Findings:
               * Identify any critical issues or anomalies
               * Note any warning conditions that didn't cause failure
               * Highlight any unusual patterns in the flight data
            
            3. Detailed Analysis:
               * ESC Performance: Analyze motor/ESC behavior
               * Position & Attitude Control: Evaluate position, velocity, and yaw tracking
               * Sensor Health: Assess GPS, magnetometer, accelerometer, and other sensor data
               * Battery Performance: Review voltage and current patterns
            
            4. Timestamps Analysis:
               * Analyze hover and fastforward timestamps if available
               * Note any missing timestamp sections
            
            5. Recommendations:
               * Provide 2-3 specific recommendations based on the findings
               * Suggest follow-up checks if applicable
            
            Format your response as a clean, well-organized markdown report with clear section headers.
            Use bullet points for clarity and include specific values only when they help illustrate the severity of issues.
            """
        )
    
    def _get_single_file_summary_prompt(self):
        """
        Return a summary prompt template for single log file analysis.
        """
        return PromptTemplate(
            input_variables=["log_content"],
            template="""
            You are a specialist in analyzing drone flight logs processed by the uLog parser tool. Based on the following log data from a single flight:
            
            {log_content}
            
            Provide a brief summary of this flight log with the following structure:
            
            1. Flight Status:
               * Passed or Failed - one line explanation
               * Flight duration
            
            2. Key Findings (3-5 bullet points):
               * List only the most significant findings
               * Focus on any critical issues that caused failure
            
            3. Recommendations (1-2 bullet points):
               * Provide only essential recommendations
            
            Keep your response concise and to the point - no more than 10-15 lines total.
            Use markdown formatting for readability.
            """
        )
    
    def _get_single_file_concise_prompt(self):
        """
        Return a concise prompt template for single log file analysis.
        """
        return PromptTemplate(
            input_variables=["log_content"],
            template="""
            You are a specialist in analyzing drone flight logs processed by the uLog parser tool. Based on the following log data from a single flight:
            
            {log_content}
            
            Provide an extremely concise analysis focusing ONLY on:
            
            1. Status: PASS/FAIL
            2. Critical Issues: List only issues that caused failure, if any
            3. Action Items: Maximum 1-2 recommendations, only if necessary
            
            Keep your entire response under 5-7 lines total. Use markdown for formatting.
            """
        )
    
    def _get_batch_files_detailed_prompt(self):
        """
        Return a detailed prompt template for batch log file analysis.
        """
        return PromptTemplate(
            input_variables=["log_content"],
            template="""
            You are a specialist in analyzing drone flight logs processed by the uLog parser tool. Based on the following log data from multiple flights:
            
            {log_content}
            
            Your task:
            
            1. Generate a comprehensive summary of the processing results following this structure:
               - Statistics section showing:
                 * Total files processed (number)
                 * Total Pass % (logs with no issues or only timestamp warnings)
                 * Total Fail % (logs with actual errors like ESC failures, GPS issues, etc.)
                 * Total Invalid Log Files % (logs with missing topics or corrupted files)
            
            2. Categorize logs into these groups:
               - Passed Logs:
                 * Logs with no reported issues
                 * Logs with only timestamp warnings (missing hover or fastforward timestamps)
               - Failed Logs (group by issue type):
                 * ESC Failure Issues
                 * Position/Velocity Tracking Issues
                 * Yaw Tracking Issues
                 * Magnetometer Issues
                 * GPS Issues (jamming, accuracy problems)
                 * Battery Issues
                 * Actuator Control Issues
                 * RAW Accel Data Issues
                 * Other sensor or control issues
               - Invalid Logs:
                 * Logs with Missing Required Topics
                 * Corrupted Files
            
            3. For each category, list all the log filenames and count how many logs fall into that category.
            
            4. Important classification rules:
               * If a log file is only missing hover timestamps, it's considered PASSED but labeled as "no hover timestamps"
               * If a log file is missing fastforward flight, it's considered PASSED but labeled as "no fastforward timestamps"
               * If a log has ESC errors or any sensor issues, it's considered FAILED
               * If a log is missing required topics or is corrupted, it's considered INVALID
               * A log can appear in multiple categories if it has multiple types of issues
            
            5. Only use information provided in the input text - do not invent or assume details.
            
            Format your output as a clean markdown report with clear sections and subsections.
            """
        )
    
    def _get_batch_files_summary_prompt(self):
        """
        Return a summary prompt template for batch log file analysis.
        """
        return PromptTemplate(
            input_variables=["log_content"],
            template="""
            You are a specialist in analyzing drone flight logs processed by the uLog parser tool. Based on the following log data from multiple flights:
            
            {log_content}
            
            Provide a brief summary with:
            
            1. Basic Statistics:
               * Total files: X
               * Pass rate: X%
               * Fail rate: X%
               * Invalid rate: X%
            
            2. Top Issue Categories:
               * List the 3-5 most common issue types and how many logs had each
            
            3. Overall Assessment:
               * 1-2 sentence evaluation of the dataset
            
            Keep your response under 15 lines total. Use markdown for formatting.
            """
        )
    
    def _get_batch_files_concise_prompt(self):
        """
        Return a concise prompt template for batch log file analysis.
        """
        return PromptTemplate(
            input_variables=["log_content"],
            template="""
            You are a specialist in analyzing drone flight logs processed by the uLog parser tool. Based on the following log data from multiple flights:
            
            {log_content}
            
            Provide only:
            
            1. Files: X total, X% pass, X% fail, X% invalid
            2. Top Issues: List only the top 1-3 issue types
            
            Keep your entire response under 5 lines. Use markdown.
            """
        )
    
    def _prepare_log_content(self, log_output):
        """
        Prepare log data to be sent to the LLM.
        This method converts the log_output into a string format,
        potentially filtering or formatting it as needed.
        """
        print("************************")
        print(type(log_output), log_output)
        print("************************")

        if isinstance(log_output, dict):
            return "\n".join([f"{key}: {value}" for key, value in log_output.items()])
        elif isinstance(log_output, list):
            return "\n".join([str(item) for item in log_output])
        else:
            return str(log_output)

    def _clean_llm_response(self, response):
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