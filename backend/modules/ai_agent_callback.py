import logging
from typing import Dict, Any, Union
from modules.llm.summarize_ai_agent import SummarizeUlogAgent

class AiAgentCallback:
    def __init__(self, base_log_parser_module=None):
        """
        Initialize the AI Agent Callback for processing drone logs.
        
        Args:
            base_log_parser_module: The module containing parsed log data
        """
        self.logger = logging.getLogger(__name__)
        self.base_log_parser_module = base_log_parser_module

    def get_ai_generated_summary(self, log_file_path: str = None) -> Union[Dict[str, Any], str]:
        """
        Generate an AI-powered summary of the drone log data.
        
        Args:
            log_file_path: Optional path to log file. If provided, will override the 
                           log file from base_log_parser_module.
                           
        Returns:
            Either a structured dictionary with analysis or a string if parsing fails
        """
        self.logger.info("=== Starting get_ai_generated_summary ===")
        try:
            # If a specific log file is provided, use it
            if log_file_path and self.base_log_parser_module:
                self.base_log_parser_module.log_files = log_file_path
                self.logger.info(f"Using provided log file: {log_file_path}")
            
            self.logger.info("Creating SummarizeUlogAgent instance")
            summarize_agent_class = SummarizeUlogAgent(self.base_log_parser_module)
            
            self.logger.info("Calling process_ulog_results_ai")
            summarize_agent_response = summarize_agent_class.process_ulog_results_ai()

            self.logger.info(f"Raw AI processing type: {type(summarize_agent_response)}")
            
            # Process different response types
            return self._process_response(summarize_agent_response)
            
        except Exception as e:
            self.logger.error(f"Error generating AI response: {str(e)}", exc_info=True)
            return {
                "error": True,
                "message": f"Error generating summary: {str(e)}",
                "summary": "An error occurred during log analysis"
            }
    
    def _process_response(self, response: Any) -> Union[Dict[str, Any], str]:
        """
        Process the AI response into the appropriate format.
        
        Args:
            response: The raw response from the SummarizeUlogAgent
            
        Returns:
            Formatted response data
        """
        # Check if we got a Pydantic model (has model_dump method)
        if hasattr(response, 'model_dump'):
            self.logger.info("Response is a Pydantic model, converting to dict")
            return response.model_dump()
            
        # If the response is a string (fallback from parsing error)
        elif isinstance(response, str):
            self.logger.info("Summarize Agent response is a string")
            return response
            
        # If it's a LangChain message object with content
        elif hasattr(response, 'content'):
            self.logger.info("AI response is a LangChain message")
            return response.content
            
        # If it's a dict with a 'text' field (from older LangChain)
        elif isinstance(response, dict) and 'text' in response:
            self.logger.info("Extracting 'text' field from ai response dict")
            return response['text']
            
        # If it's already a dict
        elif isinstance(response, dict):
            self.logger.info("Response is already a dictionary")
            return response
            
        # For any other type of response
        else:
            self.logger.info(f"Converting unknown response type {type(response)} to string")
            return str(response)
    retry_delay = 2  # seconds
