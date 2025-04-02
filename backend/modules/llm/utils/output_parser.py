# backend/modules/llm/output_parser.py
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union
from langchain.output_parsers import PydanticOutputParser
import json
import re
import hjson
import logging

logger = logging.getLogger(__name__)

class Finding(BaseModel):
    """Model for a single finding in the log analysis"""
    severity: str = Field(description="Severity level: 'critical', 'warning', or 'info'")
    description: str = Field(description="Detailed description of the finding")
    component: str = Field(description="Which component is affected (e.g., 'ESC', 'Battery')")

class Recommendation(BaseModel):
    """Model for a recommendation based on findings"""
    description: str = Field(description="The recommendation text")
    priority: str = Field(description="Priority level: 'high', 'medium', or 'low'")

class DetailedAnalysis(BaseModel):
    """Detailed analysis of drone components"""
    esc_performance: Optional[str] = Field(None, description="Analysis of ESC/motor behavior")
    position_control: Optional[str] = Field(None, description="Analysis of position and attitude control")
    sensor_health: Optional[str] = Field(None, description="Health status of various sensors")
    battery_performance: Optional[str] = Field(None, description="Analysis of battery performance")

class FlightIssue(BaseModel):
    """A specific issue found in the flight log"""
    issue_type: str = Field(..., description="Category of the issue (e.g., 'Magnetometer', 'Position Tracking')")
    description: str = Field(..., description="Description of the issue")
    severity: str = Field(..., description="Severity level: 'Critical', 'Warning', or 'Info'")
    values: Optional[Dict[str, Any]] = Field(None, description="Specific measured values related to the issue")
    timestamps: Optional[List[float]] = Field(None, description="Timestamps when the issue occurred")

class FlightPattern(BaseModel):
    """Flight pattern statistics"""
    total_duration: float = Field(..., description="Total flight duration in seconds")
    hover_duration: Optional[float] = Field(None, description="Total duration spent in hover mode")
    motion_duration: Optional[float] = Field(None, description="Total duration spent in motion mode")
    fastforward_duration: Optional[float] = Field(None, description="Total duration spent in fastforward mode")
    hover_count: Optional[int] = Field(None, description="Number of hover instances")
    motion_count: Optional[int] = Field(None, description="Number of motion instances")
    fastforward_count: Optional[int] = Field(None, description="Number of fastforward instances")
    hover_timestamps: Optional[List[List[float]]] = Field(None, description="List of start-end timestamp pairs for hover periods")
    motion_timestamps: Optional[List[List[float]]] = Field(None, description="List of start-end timestamp pairs for motion periods")
    fastforward_timestamps: Optional[List[List[float]]] = Field(None, description="List of start-end timestamp pairs for fastforward periods")

class SingleLogAnalysis(BaseModel):
    """Analysis results for a single flight log"""
    log_filename: str = Field(..., description="Name of the analyzed log file")
    drone_type: str = Field(..., description="Type of drone (e.g., 'altax Black')")
    firmware_version: str = Field(..., description="Firmware version")
    flight_duration: float = Field(..., description="Total flight duration in seconds")
    flight_summary: str = Field(..., description="A 2-3 line summary of the entire flight and its issues")
    issues: List[FlightIssue] = Field(..., description="Detailed list of issues found")
    flight_pattern: Optional[FlightPattern] = Field(None, description="Analysis of flight pattern based on timestamps")

class BatchLogSummary(BaseModel):
    """Summary information for a batch of log files"""
    filename: str = Field(..., description="Name of the log file")
    status: str = Field(..., description="Status: 'PASS', 'FAIL', or 'INVALID'")
    issues: List[str] = Field(..., description="List of issue types")

class BatchLogAnalysis(BaseModel):
    """Analysis results for a batch of flight logs"""
    total_files: int = Field(..., description="Total number of files processed")
    pass_rate: float = Field(..., description="Percentage of logs that passed")
    fail_rate: float = Field(..., description="Percentage of logs that failed")
    invalid_rate: float = Field(..., description="Percentage of logs that are invalid")
    log_summaries: List[BatchLogSummary] = Field(..., description="Summary of each log file")
    common_issues: List[str] = Field(..., description="List of common issues found across logs")
    recommendations: List[str] = Field(..., description="List of recommendations based on the analysis")

# Create parser instances that can be imported elsewhere
single_log_parser = PydanticOutputParser(pydantic_object=SingleLogAnalysis)
batch_log_parser = PydanticOutputParser(pydantic_object=BatchLogAnalysis)

def get_format_instructions(model_class: BaseModel) -> str:
    """
    Generate format instructions for the specified model class.
    
    Args:
        model_class: The Pydantic model class to generate instructions for
        
    Returns:
        Formatted instruction string for the LLM
    """
    schema = model_class.schema()
    
    # Create a simplified JSON example
    example = {}
    for field_name, field in schema.get("properties", {}).items():
        if field.get("type") == "array":
            example[field_name] = ["example item"]
        elif field.get("type") == "object":
            example[field_name] = {"key": "value"}
        elif field.get("type") == "number":
            example[field_name] = 0
        elif field.get("type") == "integer":
            example[field_name] = 0
        elif field.get("type") == "boolean":
            example[field_name] = True
        else:
            example[field_name] = "example"
    
    # Format the instructions
    instructions = f"""
Your response MUST be formatted as a JSON object that matches the following schema:

```json
{json.dumps(schema, indent=2)}
```

Here's a simplified example of the expected format:

```json
{json.dumps(example, indent=2)}
```

Important: Your entire response should be valid JSON that can be parsed directly. Don't include any text outside the JSON structure.
"""
    
    return instructions

def extract_json_from_mixed_content(content: str) -> Optional[Dict[str, Any]]:
    """
    Extract JSON data from a potentially mixed content response from an LLM.
    
    Args:
        content: The raw content string from the LLM response
        
    Returns:
        Extracted JSON data as a dictionary or a fallback structure if parsing fails
    """
    import re
    
    # Look for content enclosed in triple backticks with json tag
    json_pattern = r'```(?:json)?\s*([\s\S]*?)```'
    json_match = re.search(json_pattern, content)
    
    if json_match:
        try:
            return json.loads(json_match.group(1))
        except json.JSONDecodeError as e:
            logger.debug(f"JSON decode error in direct match: {e}")
            # Try hjson on the direct match content
            try:
                return hjson.loads(json_match.group(1))
            except Exception as e2:
                logger.debug(f"hjson also failed on direct match: {e2}")
    
    # If the entire content looks like JSON, try parsing it directly
    if content and content.strip().startswith('{') and content.strip().endswith('}'):
        try:
            return json.loads(content)
        except json.JSONDecodeError as e:
            logger.debug(f"JSON decode error in full content: {e}")
            # Try hjson on the full content
            try:
                return hjson.loads(content)
            except Exception as e2:
                logger.debug(f"hjson also failed on full content: {e2}")
    
    # Last resort - try hjson on the entire content
    if content:
        try:
            return hjson.loads(content)
        except Exception as e:
            logger.debug(f"hjson failed on entire content: {e}")
    
    logger.warning("Could not extract any JSON from the response")
    # If everything fails, create a simple structured response with the raw text
    return {
        "log_filename": "parsing_failed",
        "drone_type": "Unknown",
        "firmware_version": "Unknown",
        "flight_summary": "Unknown",
        "flight_duration": 0,
        "issues": [
            {
                "issue_type": "Parser Error",
                "description": "Could not extract structured data from LLM response",
                "severity": "Critical",
                "values": {"raw_response_length": len(content) if content else 0}
            }
        ]
    }