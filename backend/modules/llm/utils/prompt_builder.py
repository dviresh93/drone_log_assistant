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
You are an expert drone analyst. Analyze this drone flight log:

{log_content}

Extract ALL data exactly as shown in the log.

Guidelines:
1. Check for errors at the top
2. Extract ALL timestamp sections
3. Include ALL measurement data with exact values

JSON structure:
{{
  "log_filename": "filename.txt",
  "drone_type": "drone type",
  "firmware_version": "version",
  "flight_duration": 999.99,
  "flight_summary": "brief summary of observed issues",
  "issues": [
    {{
      "issue_type": "exact measurement name",
      "description": "complete stats with all values",
      "severity": "Info",
      "values": {{"max": "max_value", "min": "min_value", "mean": "mean_value", "count": "count"}},
      "timestamps": ["timestamp1", "timestamp2"]
    }}
  ],
  "flight_pattern": {{
    "total_duration": "X", 
    "hover_duration": "Y", 
    "hover_count": "Z", 
    "motion_duration": "A", 
    "motion_count": "B",
    "fastforward_duration": "C",
    "fastforward_count": "D",
    "hover_timestamps": [["start1", "end1"], ["start2", "end2"]],
    "motion_timestamps": [["start1", "end1"], ["start2", "end2"]],
    "fastforward_timestamps": [["start1", "end1"], ["start2", "end2"]]
  }}
}}

Use double quotes for keys/strings, no trailing commas.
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

Provide your analysis in this JSON structure:
{{
  "log_filename": "filename.txt",
  "drone_type": "drone type from log",
  "firmware_version": "version from log",
  "flight_duration": 999.99,
  "flight_summary": "concise 2-3 line summary of key findings",
  "issues": [
    {{
      "issue_type": "specific issue category",
      "description": "brief description of the issue",
      "severity": "Critical"
    }}
  ]
}}

IMPORTANT: Your response must be valid JSON only. Do not include any text outside the JSON structure.
"""

    def _get_single_file_summary_template(self) -> str:
        return """
You are an expert drone analyst. Provide a brief summary of this flight log:

{log_content}

Focus on:
1. Flight Status: PASS/FAIL/WARNING with brief reason
2. Flight Duration: Based on timestamp data
3. Key Issues: Maximum 3 bullet points of the most critical findings
4. One recommendation if necessary

Provide your analysis in this JSON structure:
{{
  "log_filename": "filename.txt",
  "drone_type": "drone type from log",
  "firmware_version": "version from log", 
  "flight_duration": 999.99,
  "flight_summary": "brief summary under 5 lines",
  "issues": [
    {{
      "issue_type": "issue category",
      "description": "brief issue description",
      "severity": "Critical"
    }}
  ]
}}

IMPORTANT: Your response must be valid JSON only. Do not include any text outside the JSON structure.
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
{{
  "total_files": 0,
  "pass_rate": 0.0,
  "fail_rate": 0.0,
  "invalid_rate": 0.0,
  "log_summaries": [
    {{
      "filename": "string",
      "status": "PASS|FAIL|INVALID",
      "issues": ["string list of issues found"]
    }}
  ],
  "common_issues": ["string list of patterns or recurring problems"],
  "recommendations": ["string list of maintenance or procedure suggestions"]
}}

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

    def build_single_file_prompt(self, log_content, report_type="detailed"):
        """
        Build a prompt for analyzing a single log file.
        
        Args:
            log_content: Content of the log file
            report_type: Type of report to generate ("detailed", "concise", or "summary")
            
        Returns:
            Formatted prompt string
        """
        if report_type == "detailed":
            template = self._get_single_file_detailed_template()
        elif report_type == "concise":
            template = self._get_single_file_concise_template()
        else:  # summary
            template = self._get_single_file_summary_template()
            
        # Format the template with the log content
        return template.format(log_content=log_content)


def extract_json_from_mixed_content(content: str) -> Optional[Dict[str, Any]]:
    """Extract JSON from mixed content that may contain other text."""
    if not content or not isinstance(content, str):
        return None
        
    # First try standard JSON parsing
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        # If standard parsing fails, try hjson
        try:
            return hjson.loads(content)
        except Exception as e:
            print(f"JSON parsing failed with both json and hjson: {e}")
            # Try to extract JSON from mixed content by finding JSON blocks
            try:
                # Look for JSON-like content between braces
                import re
                json_match = re.search(r'\{.*\}', content, re.DOTALL)
                if json_match:
                    json_str = json_match.group(0)
                    return json.loads(json_str)
            except Exception:
                pass
            return None
