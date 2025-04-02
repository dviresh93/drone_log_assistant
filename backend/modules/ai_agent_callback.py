import logging
from modules.llm.summarize_ai_agent import SummarizeUlogAgent

class AiAgentCallback: 
    def __init__(self, base_log_parser_module=None):
        self.logger = logging.getLogger(__name__)
        self.base_log_parser_module = base_log_parser_module

    def get_ai_generated_summary(self): 
        self.logger.info("=== Starting _get_ai_generated_summary ===")
        try:
            self.logger.info("Creating SummarizeUlogAgent instance")
            summarize_agent_class = SummarizeUlogAgent(self.base_log_parser_module)
            
            self.logger.info("Calling process_ulog_results_ai")
            summarize_agent_response = summarize_agent_class.process_ulog_results_ai()

            self.logger.info(f"Raw AI processing type: {type(summarize_agent_response)}")
            
            # Check if we got a Pydantic model (has model_dump method)
            if hasattr(summarize_agent_response, 'model_dump'):
                self.logger.info("Response is a Pydantic model, converting to dict")
                return summarize_agent_response.model_dump()
                
            # If the response is a string (fallback from parsing error)
            elif isinstance(summarize_agent_response, str):
                self.logger.info("Summarize Agent response is a string")
                return summarize_agent_response
                
            # If it's a LangChain message object with content
            elif hasattr(summarize_agent_response, 'content'):
                self.logger.info("AI response is a LangChain message")
                return summarize_agent_response.content
                
            # If it's a dict with a 'text' field (from older LangChain)
            elif isinstance(summarize_agent_response, dict) and 'text' in summarize_agent_response:
                self.logger.info("Extracting 'text' field from ai response dict")
                return summarize_agent_response['text']
                
            # For any other type of response
            else:
                self.logger.info(f"Converting AI response of type {type(summarize_agent_response)} to string")
                return str(summarize_agent_response)
            
        except Exception as e:
            self.logger.error(f"Error generating AI response: {str(e)}", exc_info=True)
            return f"Error generating summary: {str(e)}"

    retry_delay = 2  # seconds