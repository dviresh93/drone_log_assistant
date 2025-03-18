# Create a new file: backend/config/prompt_templates.py
"""Store all prompt templates for AI analysis"""

SYSTEM_PROMPTS = {
    "drone_analyst": """You are a specialist in analyzing drone flight logs processed by 
    the uLog parser tool. Based on the following log data:"""
}

REPORT_SECTIONS = {
    "flight_overview": """
    1. Flight Overview:
       * Summarize the overall flight performance
       * Indicate if the flight passed all checks or had issues
       * Mention the flight duration if available
    """,
    
    "key_findings": """
    2. Key Findings:
       * Identify any critical issues or anomalies
       * Note any warning conditions that didn't cause failure
       * Highlight any unusual patterns in the flight data
    """,
    
    # Add other sections as needed
}

# Define complete templates
SINGLE_FILE_TEMPLATES = {
    "detailed": {
        "sections": ["flight_overview", "key_findings", "detailed_analysis", 
                     "timestamps_analysis", "recommendations"],
        "format": "markdown"
    },
    "concise": {
        "sections": ["flight_overview", "key_findings", "recommendations"],
        "format": "markdown"
    },
    "summary": {
        "sections": ["flight_overview"],
        "format": "markdown"
    }
}