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
    
    def summarize_ulog_results(self, report_type="detailed"):
        # Get log data from the base module
        log_output = self.base_log_parser_module.log_files
        
        # Convert log data to a string format that can be passed to the LLM
        log_content = self._prepare_log_content(log_output)
        
        # Determine if we're dealing with a single log file or multiple files
        is_single_file = self._is_single_log_file(log_output)
        
        # Select the appropriate prompt template based on the log data and report type
        if is_single_file:
            if report_type == "summary":
                prompt_template = self._get_single_file_summary_prompt()
            elif report_type == "concise":
                prompt_template = self._get_single_file_concise_prompt()
            else:  # detailed is the default
                prompt_template = self._get_single_file_detailed_prompt()
        else:
            if report_type == "summary":
                prompt_template = self._get_batch_files_summary_prompt()
            elif report_type == "concise":
                prompt_template = self._get_batch_files_concise_prompt()
            else:  # detailed is the default
                prompt_template = self._get_batch_files_detailed_prompt()
        
        # Create and execute the chain
        chain = LLMChain(
            llm=self.llm,
            prompt=prompt_template,
            output_parser=StrOutputParser()
        )
        
        summary = chain.invoke({"log_content": log_content})
        
        return summary
    
    def _is_single_log_file(self, log_output):
        """
        Determine if we're dealing with a single log file or multiple files.
        This method can be customized based on your log_output structure.
        """
        # Example implementation - adjust based on your actual data structure
        if isinstance(log_output, dict) and len(log_output) == 1:
            return True
        elif isinstance(log_output, list) and len(log_output) == 1:
            return True
        elif not isinstance(log_output, (dict, list)) or 'filename' in str(log_output).lower():
            # If it's not a collection or contains a single filename reference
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
        
        if isinstance(log_output, dict):
            return "\n".join([f"{key}: {value}" for key, value in log_output.items()])
        elif isinstance(log_output, list):
            return "\n".join([str(item) for item in log_output])
        else:
            return str(log_output)