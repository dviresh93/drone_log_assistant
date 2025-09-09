from .base_template import BaseTemplate

class DetailedSummaryTemplate(BaseTemplate):
    """Template for detailed drone log analysis"""
    
    def __init__(self):
        super().__init__("detailed_summary")
    
    def get_required_variables(self) -> list:
        return ["log_content"]
    
    def render(self, **kwargs) -> str:
        log_content = kwargs["log_content"]
        
        return f"""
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
      "values": {{"max": max_value, "min": min_value, "mean": mean_value, "count": count}},
      "timestamps": [timestamp1, timestamp2]
    }}
  ],
  "flight_pattern": {{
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
  }}
}}

Use double quotes for keys/strings, no trailing commas.
"""

class ConciseSummaryTemplate(BaseTemplate):
    """Template for concise drone log analysis"""
    
    def __init__(self):
        super().__init__("concise_summary")
    
    def get_required_variables(self) -> list:
        return ["log_content"]
    
    def render(self, **kwargs) -> str:
        log_content = kwargs["log_content"]
        
        return f"""
You are an expert drone analyst. Analyze this flight log and provide a meaningful summary in 4-6 bullet points:

{log_content}

Create a professional analysis focusing on:

**Essential Information:**
- **Flight Status**: Start with overall assessment (PASS/FAIL/WARNING and primary reason)
- **Critical Issues**: Any system failures, sensor problems, or safety concerns (be specific with values/thresholds)
- **Performance Insights**: Key flight metrics like battery performance, altitude reached, flight duration, or unusual patterns
- **System Health**: Important sensor status, GPS quality, motor performance, or calibration issues
- **Recommendations**: One actionable insight if significant issues found

**Format Requirements:**
- Use **bold** for key terms and values
- Be specific with numbers (e.g., "Battery voltage dropped to **10.2V**" not "battery issues")
- Focus on actionable insights over generic statements
- Each bullet should provide clear value to the pilot/operator
- Maximum 6 bullets, minimum 4

**Example Style:**
• **Flight Status**: PASS - Successful 8.3-minute flight with minor GPS interference
• **Battery Performance**: Healthy consumption at **0.63A** average during hover operations  
• **GPS Signal**: Intermittent degradation detected between **2:15-3:40**, recommend environment check
• **Altitude Performance**: Stable hovering maintained at **15-20m** with good position control
"""

class QuickSummaryTemplate(BaseTemplate):
    """Template for quick drone log summary"""
    
    def __init__(self):
        super().__init__("quick_summary")
    
    def get_required_variables(self) -> list:
        return ["log_content"]
    
    def render(self, **kwargs) -> str:
        log_content = kwargs["log_content"]
        
        return f"""
You are an expert drone analyst. Provide a brief summary of this flight log:

{log_content}

Focus on:
1. Flight Status: PASS/FAIL/WARNING with brief reason
2. Flight Duration: Based on timestamp data
3. Key Issues: Maximum 3 bullet points of the most critical findings
4. One recommendation if necessary

Keep your response under 5 lines total.
"""

class BatchSummaryTemplate(BaseTemplate):
    """Template for batch drone log analysis"""
    
    def __init__(self):
        super().__init__("batch_summary")
    
    def get_required_variables(self) -> list:
        return ["log_content"]
    
    def render(self, **kwargs) -> str:
        log_content = kwargs["log_content"]
        
        return f"""
You are an expert drone analyst reviewing multiple flight logs. Analyze this batch of drone log data:

{log_content}

For each log in the batch:
1. Check for "Invalid FW" or "Req ulg topics not present" errors
2. Examine all error sections and timestamps
3. Classify each log as PASS, FAIL, or INVALID

Analyze the batch data thoroughly, then provide your analysis in this JSON structure:
{{
  "total_files": <integer>,
  "pass_rate": <float between 0 and 1>,
  "fail_rate": <float between 0 and 1>,
  "invalid_rate": <float between 0 and 1>,
  "log_summaries": [
    {{
      "filename": <string>,
      "status": <"PASS"|"FAIL"|"INVALID">,
      "issues": [<string list of issues found>]
    }}
  ],
  "common_issues": [<string list of patterns or recurring problems>],
  "recommendations": [<string list of maintenance or procedure suggestions>]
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