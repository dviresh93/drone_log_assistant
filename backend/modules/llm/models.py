from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class LogAnalysis(BaseModel):
    """Base model for log analysis results"""
    timestamp: datetime = Field(default_factory=datetime.now)
    log_file: str
    analysis_type: str
    content: Dict[str, Any]

class DetailedAnalysis(LogAnalysis):
    """Model for detailed log analysis"""
    flight_summary: Dict[str, Any]
    technical_details: Dict[str, Any]
    issues: List[Dict[str, Any]]
    recommendations: List[str]

class ConciseAnalysis(LogAnalysis):
    """Model for concise log analysis"""
    key_findings: List[str]
    critical_issues: List[str]
    action_items: List[str]

class SummaryAnalysis(LogAnalysis):
    """Model for summary log analysis"""
    overview: str
    main_points: List[str]
    status: str 