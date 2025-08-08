"""
Smart Consultation Manager for intelligent conversational retries.

This module replaces blind retries with intelligent analysis and conversational
follow-up questions when expert responses are incomplete.
"""

import logging
import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

from .response_analyzer import LLMResponseAnalyzer, ResponseCompleteness


@dataclass
class CompleteConsultationResult:
    """Result when consultation is complete."""
    response: str
    complete: bool = True
    confidence: float = 1.0


@dataclass
class PartialConsultationResult:
    """Result when consultation is incomplete and needs follow-up."""
    partial_response: str
    follow_up_questions: List[str]
    missing_aspects: List[str]
    complete: bool = False
    confidence: float = 0.0


@dataclass
class ConsultationResult:
    """Union type for consultation results."""
    response: str
    complete: bool
    confidence: float
    follow_up_questions: Optional[List[str]] = None
    missing_aspects: Optional[List[str]] = None
    partial_response: Optional[str] = None


class SmartConsultationManager:
    """Manages intelligent consultation with conversational follow-up."""
    
    def __init__(self, llm_client=None):
        """
        Initialize smart consultation manager.
        
        Args:
            llm_client: LLM client for analysis (creates default if None)
        """
        self.analyzer = LLMResponseAnalyzer(llm_client)
        self.logger = logging.getLogger(__name__)
        
    async def consult_with_intelligence(self, expert, query: str, context: Dict) -> ConsultationResult:
        """
        Single intelligent consultation with conversational follow-up.
        
        Args:
            expert: Expert instance to consult
            query: The user's question
            context: Additional context for the consultation
            
        Returns:
            ConsultationResult with either complete response or follow-up questions
        """
        self.logger.info(f"[SMART_CONSULTATION] Starting intelligent consultation for: '{query}'")
        
        # Single expert consultation
        result = await expert.consult(query, context)
        
        if not result.get('success'):
            return self.handle_expert_failure(result)
            
        # Extract response text
        response_text = self._extract_response_text(result)
        
        # Analyze response completeness using LLM
        analysis = await self.analyzer.analyze_completeness(response_text, query)
        
        self.logger.info(f"[SMART_CONSULTATION] Analysis complete - "
                        f"Complete: {analysis.complete}, "
                        f"Confidence: {analysis.confidence:.2f}")
        
        if analysis.complete:
            return ConsultationResult(
                response=response_text,
                complete=True,
                confidence=analysis.confidence
            )
        else:
            # Generate conversational follow-up questions
            follow_up_questions = await self.analyzer.generate_follow_up_questions(
                response_text, query
            )
            
            self.logger.info(f"[SMART_CONSULTATION] Generated {len(follow_up_questions)} follow-up questions")
            
            return ConsultationResult(
                response=response_text,
                complete=False,
                confidence=analysis.confidence,
                follow_up_questions=follow_up_questions,
                missing_aspects=analysis.missing_aspects,
                partial_response=response_text
            )
    
    def handle_expert_failure(self, result: Dict) -> ConsultationResult:
        """Handle expert consultation failure."""
        error_msg = result.get('error', 'Unknown error')
        user_message = result.get('user_message', f'Expert consultation failed: {error_msg}')
        
        self.logger.error(f"[SMART_CONSULTATION] Expert consultation failed: {error_msg}")
        
        return ConsultationResult(
            response=user_message,
            complete=False,
            confidence=0.0,
            follow_up_questions=[
                "The expert system is currently unavailable. Please try again later.",
                "You can also try rephrasing your question or providing more context."
            ],
            missing_aspects=["expert_unavailable"],
            partial_response=""
        )
    
    def _extract_response_text(self, result: Dict[str, Any]) -> str:
        """Extract response text from consultation result."""
        data = result.get('data', {})
        
        if isinstance(data, dict):
            if 'response' in data:
                return data['response']
            elif 'data' in data and isinstance(data['data'], dict):
                if 'response' in data['data']:
                    return data['data']['response']
                else:
                    return str(data['data'])
            else:
                return str(data)
        else:
            return str(data) 