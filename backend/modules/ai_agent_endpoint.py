from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from langchain.chains import LLMChain
import os

class AiAgentEndpoint():
    def __init__(self, base_module_class): 
        self.base_log_parser_module = base_module_class
        
        # Initialize LangChain components
        # You should set the API key in your environment or config
        self.llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0.7)
    
    def summarize_ulog_results(self):
        # Get log data from the base module
        log_output = self.base_log_parser_module.log_files
        
        # Convert log data to a string format that can be passed to the LLM
        log_content = self._prepare_log_content(log_output)
        
        # Create a prompt template with the log content as an input variable
        prompt_template = PromptTemplate(
            input_variables=["log_content"],
            template="""
            Based on the following log data:
            
            {log_content}
            
            Provide a concise summary in exactly 3 key points.
            Each point should highlight important information or patterns from the logs.
            Format your response as a numbered list with 3 items.
            """
        )
        
        # Create and execute the chain
        chain = LLMChain(
            llm=self.llm,
            prompt=prompt_template,
            output_parser=StrOutputParser()
        )
        
        # Execute the chain with the log content
        summary = chain.invoke({"log_content": log_content})
        
        return summary
    
    def _prepare_log_content(self, log_output):
        """
        Prepare log data to be sent to the LLM.
        This method converts the log_output into a string format,
        potentially filtering or formatting it as needed.
        """
        # This implementation depends on the structure of your log_output
        # Here's a simple example assuming log_output is a dictionary or list
        if isinstance(log_output, dict):
            return "\n".join([f"{key}: {value}" for key, value in log_output.items()])
        elif isinstance(log_output, list):
            return "\n".join([str(item) for item in log_output])
        else:
            return str(log_output)