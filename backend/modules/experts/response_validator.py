"""
Response validator for PX4 expert consultations.

This module validates the quality of responses from PX4 expert consultations
to detect placeholder responses and ensure technical content is present.
"""

import re
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass


@dataclass
class ValidationResult:
    """Result of response validation."""
    is_valid: bool
    confidence: float
    issues: List[str]
    quality_score: float
    technical_content_present: bool
    placeholder_detected: bool


class ResponseValidator:
    """Validates PX4 expert response quality."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Placeholder phrases that indicate generic responses
        self.placeholder_phrases = [
            "I can help with PX4 autopilot questions",
            "Common topics include",
            "This is a placeholder response",
            "I apologize, but I encountered an issue",
            "Please try rephrasing your question",
            "However, I can help you with PX4 autopilot questions",
            "Ask about a specific PX4 topic",
            "Type 'help' for more guidance",
            "🤖 **PX4 Assistant**",
            "I'm here to help with PX4 autopilot questions"
        ]
        
        # PX4 technical terms that should be present in good responses
        self.px4_technical_terms = [
            "parameter", "COM_", "RTL", "mission", "failsafe", "mode",
            "EKF", "GPS", "IMU", "calibration", "flight controller",
            "autopilot", "pixhawk", "mavlink", "uORB", "sensor",
            "algorithm", "implementation", "firmware", "code", "function",
            "variable", "constant", "struct", "enum", "define", "include",
            "namespace", "class", "method", "callback", "handler"
        ]
        
        # Minimum length requirements for different query types
        self.min_lengths = {
            "technical": 100,  # Technical questions need detailed answers
            "general": 50,     # General questions can be shorter
            "parameter": 80,   # Parameter questions need explanation
            "implementation": 120  # Implementation questions need code details
        }
    
    def validate_px4_response(self, response: str, query: str) -> ValidationResult:
        """
        Validate PX4 expert response quality.
        
        Args:
            response: The response text to validate
            query: The original query for context
            
        Returns:
            ValidationResult with validation details
        """
        if not response or not response.strip():
            return ValidationResult(
                is_valid=False,
                confidence=0.0,
                issues=["empty_response"],
                quality_score=0.0,
                technical_content_present=False,
                placeholder_detected=True
            )
        
        response_lower = response.lower()
        query_lower = query.lower()
        issues = []
        
        # Check 1: Detect placeholder phrases
        placeholder_detected = False
        for phrase in self.placeholder_phrases:
            if phrase.lower() in response_lower:
                placeholder_detected = True
                issues.append("placeholder_detected")
                break
        
        # Check 2: Minimum length based on query type
        query_type = self._categorize_query(query)
        min_length = self.min_lengths.get(query_type, 50)
        
        if len(response.strip()) < min_length:
            issues.append("too_short")
        
        # Check 3: Technical terminology presence
        technical_terms_found = []
        for term in self.px4_technical_terms:
            if term.lower() in response_lower:
                technical_terms_found.append(term)
        
        if len(technical_terms_found) < 2:  # Need at least 2 technical terms
            issues.append("insufficient_technical_content")
        
        # Check 4: Specific PX4 parameter references
        px4_params = re.findall(r'[A-Z_]{3,}', response)
        if not px4_params:
            issues.append("no_px4_parameters")
        
        # Check 5: Code or implementation details
        code_indicators = ["function", "struct", "enum", "define", "include", "namespace", "class"]
        has_code_content = any(indicator in response_lower for indicator in code_indicators)
        
        if not has_code_content and "implementation" in query_lower or "code" in query_lower:
            issues.append("missing_implementation_details")
        
        # Calculate confidence score
        confidence = self._calculate_confidence_score(issues, len(technical_terms_found), len(response))
        
        # Calculate quality score
        quality_score = self._calculate_quality_score(response, technical_terms_found, px4_params, has_code_content)
        
        return ValidationResult(
            is_valid=len(issues) == 0,
            confidence=confidence,
            issues=issues,
            quality_score=quality_score,
            technical_content_present=len(technical_terms_found) >= 2,
            placeholder_detected=placeholder_detected
        )
    
    def _categorize_query(self, query: str) -> str:
        """Categorize query type for minimum length requirements."""
        query_lower = query.lower()
        
        if any(term in query_lower for term in ["parameter", "COM_", "RTL", "mission"]):
            return "parameter"
        elif any(term in query_lower for term in ["implementation", "code", "function", "algorithm"]):
            return "implementation"
        elif any(term in query_lower for term in ["how does", "what is", "explain", "describe"]):
            return "technical"
        else:
            return "general"
    
    def _calculate_confidence_score(self, issues: List[str], technical_terms: int, response_length: int) -> float:
        """Calculate confidence score based on validation results."""
        base_score = 1.0
        
        # Deduct for each issue
        for issue in issues:
            if issue == "placeholder_detected":
                base_score -= 0.5
            elif issue == "too_short":
                base_score -= 0.2
            elif issue == "insufficient_technical_content":
                base_score -= 0.3
            elif issue == "no_px4_parameters":
                base_score -= 0.2
            elif issue == "missing_implementation_details":
                base_score -= 0.3
        
        # Boost for technical content
        if technical_terms >= 3:
            base_score += 0.1
        elif technical_terms >= 2:
            base_score += 0.05
        
        # Boost for longer responses
        if response_length > 200:
            base_score += 0.1
        elif response_length > 100:
            base_score += 0.05
        
        return max(0.0, min(1.0, base_score))
    
    def _calculate_quality_score(self, response: str, technical_terms: List[str], 
                               px4_params: List[str], has_code_content: bool) -> float:
        """Calculate overall quality score."""
        score = 0.0
        
        # Length factor (0-30 points)
        length_score = min(30, len(response) / 10)
        score += length_score
        
        # Technical content factor (0-30 points)
        tech_score = min(30, len(technical_terms) * 10)
        score += tech_score
        
        # PX4 parameter factor (0-20 points)
        param_score = min(20, len(px4_params) * 5)
        score += param_score
        
        # Code content factor (0-20 points)
        if has_code_content:
            score += 20
        
        return min(100.0, score)
    
    def get_validation_summary(self, result: ValidationResult) -> str:
        """Get a human-readable validation summary."""
        if result.is_valid:
            return f"✅ Response validated successfully (Quality: {result.quality_score:.1f}/100)"
        
        issues_desc = {
            "placeholder_detected": "Generic placeholder response detected",
            "too_short": "Response too short for query type",
            "insufficient_technical_content": "Missing technical PX4 terminology",
            "no_px4_parameters": "No PX4 parameter references found",
            "missing_implementation_details": "Missing implementation/code details"
        }
        
        issue_descriptions = [issues_desc.get(issue, issue) for issue in result.issues]
        return f"❌ Response validation failed: {', '.join(issue_descriptions)} (Quality: {result.quality_score:.1f}/100)" 