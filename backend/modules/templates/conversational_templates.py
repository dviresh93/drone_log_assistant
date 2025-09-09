"""
Conversational Response Templates for professional aviation communication.

This module provides templates for formatting expert responses, follow-up questions,
and partial responses in a professional, aviation-appropriate manner.
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class PartialResponseData:
    """Data structure for partial response formatting."""
    partial_response: str
    follow_up_questions: List[str]
    missing_aspects: List[str]
    expert_name: str = "unknown"
    confidence: float = 0.0


@dataclass
class CompleteResponseData:
    """Data structure for complete response formatting."""
    response: str
    expert_name: str = "unknown"
    confidence: float = 1.0
    sources: List[str] = None
    
    def __post_init__(self):
        if self.sources is None:
            self.sources = []


class ConversationalTemplate:
    """
    Professional aviation-specific response templates.
    
    These templates maintain user trust and provide actionable guidance
    when expert responses are incomplete or when follow-up questions are needed.
    """
    
    @staticmethod
    def format_partial_response(partial_result: PartialResponseData) -> str:
        """
        Format a partial response with follow-up questions.
        
        Args:
            partial_result: Partial consultation result data
            
        Returns:
            Formatted partial response string
        """
        # Start with the partial information
        response_parts = []
        
        if partial_result.partial_response:
            response_parts.append(f"**{partial_result.expert_name.title()} Expert Response:**")
            response_parts.append(partial_result.partial_response)
            response_parts.append("")  # Empty line for spacing
        
        # Add missing aspects if available
        if partial_result.missing_aspects:
            response_parts.append("**Missing Information:**")
            for aspect in partial_result.missing_aspects:
                response_parts.append(f"• {aspect.replace('_', ' ').title()}")
            response_parts.append("")
        
        # Add follow-up questions
        if partial_result.follow_up_questions:
            response_parts.append("**To provide a complete answer, I need to know:**")
            for i, question in enumerate(partial_result.follow_up_questions, 1):
                response_parts.append(f"{i}. {question}")
        
        # Add confidence indicator if low
        if partial_result.confidence < 0.5:
            response_parts.append("")
            response_parts.append("*Note: This response has limited confidence. Please provide additional context for a more accurate answer.*")
        
        return "\n".join(response_parts)
    
    @staticmethod
    def format_questions(questions: List[str]) -> str:
        """
        Format follow-up questions in a professional manner.
        
        Args:
            questions: List of follow-up questions
            
        Returns:
            Formatted questions string
        """
        if not questions:
            return "No specific questions needed at this time."
        
        response_parts = []
        response_parts.append("**To provide you with the most accurate information, please clarify:**")
        
        for i, question in enumerate(questions, 1):
            response_parts.append(f"{i}. {question}")
        
        response_parts.append("")
        response_parts.append("*These details will help me provide a more comprehensive and accurate response.*")
        
        return "\n".join(response_parts)
    
    @staticmethod
    def format_complete_response(result: CompleteResponseData) -> str:
        """
        Format a complete expert response.
        
        Args:
            result: Complete consultation result data
            
        Returns:
            Formatted complete response string
        """
        response_parts = []
        
        # Add expert attribution
        if result.expert_name and result.expert_name != "unknown":
            response_parts.append(f"**{result.expert_name.title()} Expert Analysis:**")
        
        # Add the main response
        response_parts.append(result.response)
        
        # Add sources if available
        if result.sources:
            response_parts.append("")
            response_parts.append("**Sources:**")
            for source in result.sources:
                response_parts.append(f"• {source}")
        
        # Add confidence indicator if not perfect
        if result.confidence < 0.9:
            response_parts.append("")
            confidence_level = "High" if result.confidence >= 0.7 else "Medium" if result.confidence >= 0.4 else "Low"
            response_parts.append(f"*Confidence Level: {confidence_level} ({result.confidence:.1%})*")
        
        return "\n".join(response_parts)
    
    @staticmethod
    def format_expert_unavailable(error_msg: str = "Expert unavailable") -> str:
        """
        Format message when expert is unavailable.
        
        Args:
            error_msg: Error message from expert
            
        Returns:
            Formatted unavailable message
        """
        return f"""**Expert System Status: Unavailable**

The technical expert system is currently unavailable: {error_msg}

**What you can do:**
• Try rephrasing your question with more specific technical details
• Check back in a few minutes as the system may be temporarily busy
• Use the flight data analysis features for immediate insights

*I'll still help you with flight data analysis and general aviation questions.*"""
    
    @staticmethod
    def format_consultation_error(error_msg: str = "Unknown error") -> str:
        """
        Format message when consultation encounters an error.
        
        Args:
            error_msg: Error message
            
        Returns:
            Formatted error message
        """
        return f"""**Consultation Error**

I encountered an error while consulting the expert system: {error_msg}

**Next Steps:**
• Please try again in a moment
• If the issue persists, try rephrasing your question
• Contact support if the problem continues

*I can still help you with flight data analysis and general questions.*"""
    
    @staticmethod
    def format_missing_context(missing_aspects: List[str]) -> str:
        """
        Format message when context is missing for complete response.
        
        Args:
            missing_aspects: List of missing aspects
            
        Returns:
            Formatted missing context message
        """
        response_parts = []
        response_parts.append("**Additional Context Needed**")
        response_parts.append("")
        response_parts.append("To provide a complete answer, I need more information about:")
        
        for aspect in missing_aspects:
            response_parts.append(f"• {aspect.replace('_', ' ').title()}")
        
        response_parts.append("")
        response_parts.append("**Please provide:**")
        response_parts.append("• Specific technical details or parameters")
        response_parts.append("• Flight conditions or scenarios")
        response_parts.append("• Any error messages or specific behaviors")
        
        return "\n".join(response_parts)
    
    @staticmethod
    def format_technical_summary(response: str, confidence: float = 1.0) -> str:
        """
        Format a technical summary response.
        
        Args:
            response: Technical response
            confidence: Confidence level (0.0-1.0)
            
        Returns:
            Formatted technical summary
        """
        response_parts = []
        response_parts.append("**Technical Summary:**")
        response_parts.append(response)
        
        if confidence < 1.0:
            response_parts.append("")
            confidence_level = "High" if confidence >= 0.8 else "Medium" if confidence >= 0.5 else "Low"
            response_parts.append(f"*Confidence: {confidence_level} ({confidence:.1%})*")
        
        return "\n".join(response_parts)
    
    @staticmethod
    def format_aviation_guidance(guidance_type: str, details: List[str]) -> str:
        """
        Format aviation-specific guidance.
        
        Args:
            guidance_type: Type of guidance (e.g., "Safety", "Best Practices", "Troubleshooting")
            details: List of guidance details
            
        Returns:
            Formatted guidance
        """
        response_parts = []
        response_parts.append(f"**{guidance_type} Guidance:**")
        response_parts.append("")
        
        for detail in details:
            response_parts.append(f"• {detail}")
        
        response_parts.append("")
        response_parts.append("*This guidance is based on aviation best practices and technical documentation.*")
        
        return "\n".join(response_parts) 