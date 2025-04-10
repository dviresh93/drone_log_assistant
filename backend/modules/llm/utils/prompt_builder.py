from pydantic import BaseModel
from typing import Type, Optional, Dict, Any
import json
from langchain.prompts import PromptTemplate
import hjson

class PromptBuilder:
    """
    Builds prompts for LLM analysis of drone log files.
    """
    def __init__(self):
        self.template_type = None
        self.report_type = None
        self.output_model = None
        
    def use_template(self, template_type: str, report_type: str = "detailed"):
        """
        Set the template type and report detail level.
        
        Args:
            template_type: "single_file" or "batch_files"
            report_type: "detailed", "concise", or "summary"
        """
        self.template_type = template_type
        self.report_type = report_type
        return self
        
    def with_structured_output(self, model_class: Type[BaseModel]):
        """
        Specify the Pydantic model for structured output.
        
        Args:
            model_class: Pydantic model class for output validation
        """
        self.output_model = model_class
        return self
        
    def build(self, log_content) -> str:
        """
        Build the prompt template with log content.
        
        Args:
            log_content: The log content to include in the prompt
        
        Returns:
            The complete prompt string
        """
        if self.template_type == "single_file":
            if self.report_type == "detailed":
                template = self._get_single_file_detailed_template()
            elif self.report_type == "concise":
                template = self._get_single_file_concise_template()
            else:
                template = self._get_single_file_summary_template()
        else:
            if self.report_type == "detailed":
                template = self._get_batch_files_detailed_template()
            elif self.report_type == "concise":
                template = self._get_batch_files_concise_template()
            else:
                template = self._get_batch_files_summary_template()
        
        # Return the template with log_content placeholder intact
        return template
    
    def _get_single_file_detailed_template(self) -> str:
        return """
You are an expert drone analyst specializing in uLog data interpretation. Analyze this drone flight log carefully:

{log_content}

IMPORTANT: Extract ALL data exactly as it appears in the log without filtering or summarizing.

When analyzing the log, follow these strict guidelines:
1. Check if the log shows "Invalid FW" or "Req ulg topics not present" errors at the top
2. Extract ALL timestamp sections including the complete lists of:
   - Hover timestamps (all start-end pairs)
   - Motion timestamps (all start-end pairs)
   - Fastforward timestamps (all start-end pairs)
3. For EVERY error or measurement section (Battery, Position, Velocity, Magnetometer, etc.):
   - Include the COMPLETE section with ALL Max/Min/Mean values
   - Include ALL timestamps (e.g., "at 666.77s")
   - Include ALL count values
   - Include EVERY axis (X, Y, Z) mentioned in the logs
   - Do not summarize or interpret the values - extract them EXACTLY as shown

For flight summary section: 
1.) Review the issues in the log
2.) Review, the drone type, fw version 
3.) Generate a 2 to 3 line summary of what was noted during this flight 
4.) Do not hallucinate or make too many assumptions, just put what you see in words 

For the issues section, include a separate issue entry for EACH measurement type with:
1. The exact measurement type as the issue_type (e.g., "Magnetometer Norm", "Velocity setpoint tracking on X") 
2. Description that includes ALL stats in this format: "Max: [value], Min: [value], Mean: [value], at times: [timestamps]"
3. Include the complete values dictionary with all Max, Min, Mean values
4. Include the complete list of all timestamps mentioned

For the flight pattern section, include:
1. Total duration, hover duration, motion duration, fastforward duration
2. Hover count, motion count, fastforward count
3. Complete arrays of all timestamp ranges for hover, motion, and fastforward exactly as shown in the log

Provide valid JSON using this structure:
{
  "log_filename": "filename.txt",
  "drone_type": "drone type",
  "firmware_version": "version",
  "flight_duration": 999.99,
  "flight_summary": "2-3 line summary of the flight including observed issues",
  "issues": [
    {
      "issue_type": "exact measurement name",
      "description": "complete stats with all values",
      "severity": "Info",
      "values": {"max": max_value, "min": min_value, "mean": mean_value, "count": count},
      "timestamps": [timestamp1, timestamp2]
    }
  ],
  "flight_pattern": {
    "total_duration": X, 
    "hover_duration": Y, 
    "hover_count": Z, 
    "motion_duration": A, 
    "motion_count": B,
    "fastforward_duration": C,
    "fastforward_count": D,
    "hover_timestamps": [[start1, end1], [start2, end2]],
    "motion_timestamps": [[start1, end1], [start2, end2]],
    "fastforward_timestamps": [[start1, end1], [start2, end2]]
  }
}

IMPORTANT JSON FORMATTING RULES:
1. Use double quotes for all keys and string values
2. Do not include trailing commas after the last element in arrays or objects
3. Ensure all brackets and braces are properly closed
4. Do not include any text outside the JSON structure
"""

    def _get_single_file_concise_template(self) -> str:
        return """
You are an expert drone analyst. Analyze this drone flight log concisely:

{log_content}

IMPORTANT: Extract ALL issues from the log data without filtering or prioritizing.

Focus on these key elements:
1. Check for "Invalid FW" or "Req ulg topics not present" errors at the top (indicates invalid logs)
2. Extract ALL timestamp sections (hover, motion, fastforward)
3. Extract ALL readings from the log, including but not limited to:
   - Position/velocity tracking on ALL axes (X, Y, Z)
   - Magnetometer norm
   - RAW Accel data
   - Battery current
   - Any other measurements present in the log

Provide a concise analysis that includes EVERY issue found in the log without filtering:
"""

    def _get_single_file_summary_template(self) -> str:
        # Other template implementations...
        return """
You are an expert drone analyst. Provide a brief summary of this flight log:

{log_content}

Focus on:
1. Flight Status: PASS/FAIL/WARNING with brief reason
2. Flight Duration: Based on timestamp data
3. Key Issues: Maximum 3 bullet points of the most critical findings
4. One recommendation if necessary

Keep your response under 5 lines total.
"""

    def _get_batch_files_detailed_template(self) -> str:
        return """
You are an expert drone analyst reviewing multiple flight logs. Analyze this batch of drone log data:

{log_content}

For each log in the batch:
1. Check for "Invalid FW" or "Req ulg topics not present" errors
2. Examine all error sections and timestamps
3. Classify each log as PASS, FAIL, or INVALID

Analyze the batch data thoroughly, then provide your analysis in this JSON structure:
{
  "total_files": <integer>,
  "pass_rate": <float between 0 and 1>,
  "fail_rate": <float between 0 and 1>,
  "invalid_rate": <float between 0 and 1>,
  "log_summaries": [
    {
      "filename": <string>,
      "status": <"PASS"|"FAIL"|"INVALID">,
      "issues": [<string list of issues found>]
    }
  ],
  "common_issues": [<string list of patterns or recurring problems>],
  "recommendations": [<string list of maintenance or procedure suggestions>]
}

When creating this JSON:
- Include all logs in log_summaries
- Group similar issues under common_issues
- Make actionable recommendations based on patterns observed

IMPORTANT JSON FORMATTING RULES:
1. Use double quotes for all keys and string values
2. Express rates as decimal values between 0 and 1 (e.g., 0.75 for 75%)
3. Do not include trailing commas after the last element in arrays or objects
4. Ensure all brackets and braces are properly closed
5. Do not include any text outside the JSON structure
"""

    def _get_batch_files_concise_template(self) -> str:
        # Other batch template implementations
        return """
You are an expert drone analyst. Provide a concise summary of this batch of flight logs:

{log_content}

Provide only:
1. Files: Total count with pass/fail/invalid percentages
2. Top Issues: List only the top 3 most common problems
3. Key Recommendation: One line addressing the most critical issue

Keep your entire response under 7 lines total.
"""

def _get_batch_files_summary_template(self) -> str:
    """Get template for batch files summary report."""
    return """
You are an expert drone analyst. Provide the shortest possible summary of this batch of flight logs:

{log_content}

Include only:
1. Files: X total, X% pass, X% fail, X% invalid
2. Top Issue: Single most common problem

Keep your entire response under 3 lines.

Your response MUST be formatted as a JSON object with this structure:
"""

def extract_json_from_mixed_content(content: str) -> Optional[Dict[str, Any]]:
    # First try standard JSON parsing
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        # If standard parsing fails, try hjson
        try:
            return hjson.loads(content)
        except Exception as e:
            print(f"Even hjson failed: {e}")
            # Fall back to your error handling
