"""
Conversational Response Templates for smart consultation.

This module provides templates for formatting partial responses with follow-up
questions in a conversational, transparent manner.
"""

from typing import List, Dict, Any


class ConversationalTemplate:
    """Templates for conversational response formatting."""
    
    @staticmethod
    def format_partial_response(data: dict) -> str:
        """
        Format a partial response with follow-up questions.
        
        Args:
            partial_result: Result from smart consultation with partial response
            
        Returns:
            Formatted conversational response
        """
        partial = data.get("partial_response", "")
        questions = data.get("follow_up_questions", [])
        missing = data.get("missing_aspects", [])
        guidance = (
            "If this is part of a feature/bug, capture open questions in `04_FEEDBACK.md` of the active session.\n"
        )
        out = [guidance, partial]
        if questions:
            out.append("Follow-up questions:")
            out.extend([f"- {q}" for q in questions])
        if missing:
            out.append("Missing aspects:")
            out.extend([f"- {m}" for m in missing])
        return "\n".join(out)
    
    @staticmethod
    def format_questions(questions: List[str]) -> str:
        """
        Format a list of questions for display.
        
        Args:
            questions: List of follow-up questions
            
        Returns:
            Formatted questions string
        """
        if not questions:
            return ""
        
        formatted_questions = []
        for i, question in enumerate(questions, 1):
            formatted_questions.append(f"• {question}")
        
        return "\n".join(formatted_questions)
    
    @staticmethod
    def format_complete_response(answer: str, confidence: float) -> str:
        """
        Format a complete response with confidence indication.
        
        Args:
            response: The complete expert response
            confidence: Confidence score (0-1)
            
        Returns:
            Formatted complete response
        """
        header = f"Confidence: {confidence:.2f}\n"
        guidance = (
            "If this relates to an active work item, update the session files in `docs/context/SESSIONS/` as per the 5-step workflow (Discuss, Plan, TODO, Feedback, Summary). Keep responses concise and cite exact files/functions.\n"
        )
        return header + guidance + answer
    
    @staticmethod
    def format_expert_unavailable(error_msg: str) -> str:
        """
        Format response when expert is unavailable.
        
        Args:
            error_msg: Error message from expert
            
        Returns:
            Formatted error response
        """
        return f"""
I'm sorry, but the PX4 expert system is currently unavailable.

**Error**: {error_msg}

**What you can do:**
• Try again in a few moments
• Rephrase your question with more specific details
• Check if you're asking about a supported PX4 topic
• Contact support if the issue persists

**Supported topics include:**
• PX4 parameters and configuration
• Flight modes and failsafes
• Sensor calibration and troubleshooting
• Firmware implementation details
"""
    
    @staticmethod
    def _format_missing_aspects(missing_aspects: List[str]) -> str:
        """
        Format missing aspects for display.
        
        Args:
            missing_aspects: List of missing aspects
            
        Returns:
            Formatted missing aspects string
        """
        if not missing_aspects:
            return ""
        
        # Map technical aspects to user-friendly descriptions
        aspect_mapping = {
            "technical_details": "Specific technical implementation details",
            "parameters": "Relevant PX4 parameters and their values",
            "modes": "Flight modes and state transitions",
            "failsafes": "Failsafe behavior and triggers",
            "implementation": "Code implementation and algorithms",
            "configuration": "Configuration settings and options",
            "troubleshooting": "Troubleshooting steps and diagnostics"
        }
        
        formatted_aspects = []
        for aspect in missing_aspects:
            friendly_name = aspect_mapping.get(aspect, aspect.replace("_", " ").title())
            formatted_aspects.append(f"• {friendly_name}")
        
        return "\n".join(formatted_aspects)
    
    @staticmethod
    def format_consultation_summary(consultation_result: Dict[str, Any]) -> str:
        """
        Format a summary of the consultation process.
        
        Args:
            consultation_result: Result from smart consultation
            
        Returns:
            Formatted summary
        """
        complete = consultation_result.get('complete', False)
        confidence = consultation_result.get('confidence', 0.0)
        
        if complete:
            return f"✅ **Consultation Complete** (Confidence: {confidence:.1%})"
        else:
            return f"🔄 **Consultation Incomplete** (Confidence: {confidence:.1%}) - Follow-up questions provided" 