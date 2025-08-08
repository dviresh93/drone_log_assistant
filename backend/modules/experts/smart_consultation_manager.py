"""
Smart Consultation Manager for intelligent expert consultation.

This module replaces the blind retry system with intelligent single-attempt
consultation that provides clear feedback when experts fail or provide
incomplete responses.
"""

import asyncio
from dataclasses import dataclass
from typing import Dict, Any, Optional, List
from datetime import datetime

from .response_analyzer import LLMResponseAnalyzer, ResponseCompleteness


@dataclass
class CompleteConsultationResult:
    """Result for complete expert consultation."""
    response: str
    complete: bool = True
    confidence: float = 1.0
    expert_name: str = "unknown"
    consultation_time: float = 0.0
    sources: List[str] = None
    
    def __post_init__(self):
        if self.sources is None:
            self.sources = []


@dataclass
class PartialConsultationResult:
    """Result for partial expert consultation with follow-up questions."""
    partial_response: str
    follow_up_questions: List[str]
    missing_aspects: List[str]
    complete: bool = False
    confidence: float = 0.0
    expert_name: str = "unknown"
    consultation_time: float = 0.0
    analysis_reasoning: str = ""


@dataclass
class ConsultationResult:
    """Union type for consultation results."""
    response: str
    complete: bool
    confidence: float
    expert_name: str
    consultation_time: float
    follow_up_questions: List[str] = None
    missing_aspects: List[str] = None
    analysis_reasoning: str = ""
    sources: List[str] = None
    
    def __post_init__(self):
        if self.follow_up_questions is None:
            self.follow_up_questions = []
        if self.missing_aspects is None:
            self.missing_aspects = []
        if self.sources is None:
            self.sources = []


class SmartConsultationManager:
    """
    Intelligent consultation manager that replaces blind retries with smart analysis.
    
    This manager:
    1. Makes a single expert consultation attempt
    2. Analyzes response completeness using LLM
    3. Provides clear feedback on failures or incomplete responses
    4. Generates intelligent follow-up questions when needed
    """
    
    def __init__(self, response_analyzer: Optional[LLMResponseAnalyzer] = None):
        """
        Initialize the smart consultation manager.
        
        Args:
            response_analyzer: LLM response analyzer for completeness analysis
        """
        self.response_analyzer = response_analyzer or LLMResponseAnalyzer()
        self.logger = self._setup_logger()
    
    def _setup_logger(self):
        """Setup logger for the manager."""
        import logging
        logger = logging.getLogger(__name__)
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger
    
    async def consult_with_intelligence(self, expert, query: str, context: Dict[str, Any] = None) -> ConsultationResult:
        """
        Perform intelligent consultation with a single expert attempt.
        
        Args:
            expert: The expert to consult (must have async consult method)
            query: The user's query
            context: Optional context for the consultation
            
        Returns:
            ConsultationResult with either complete or partial response
        """
        start_time = datetime.now()
        
        try:
            self.logger.info(f"[SMART_CONSULTATION] Starting intelligent consultation for: {query[:50]}...")
            
            # Single expert consultation attempt
            expert_response = await self._consult_expert(expert, query, context)
            
            if not expert_response or not expert_response.get('success', False):
                # Expert consultation failed
                return self._handle_expert_failure(expert_response, query, start_time)
            
            # Analyze response completeness
            response_text = self._extract_response_text(expert_response)
            completeness_analysis = await self.response_analyzer.analyze_completeness(
                response_text, query, context
            )
            
            consultation_time = (datetime.now() - start_time).total_seconds()
            
            if completeness_analysis.complete:
                # Complete response
                return CompleteConsultationResult(
                    response=response_text,
                    complete=True,
                    confidence=completeness_analysis.confidence,
                    expert_name=getattr(expert, 'name', 'unknown'),
                    consultation_time=consultation_time,
                    sources=self._extract_sources(expert_response)
                )
            else:
                # Partial response with follow-up questions
                return PartialConsultationResult(
                    partial_response=response_text,
                    follow_up_questions=completeness_analysis.follow_up_questions,
                    missing_aspects=completeness_analysis.missing_aspects,
                    complete=False,
                    confidence=completeness_analysis.confidence,
                    expert_name=getattr(expert, 'name', 'unknown'),
                    consultation_time=consultation_time,
                    analysis_reasoning=completeness_analysis.analysis_reasoning
                )
                
        except Exception as e:
            self.logger.error(f"[SMART_CONSULTATION] Consultation failed: {e}")
            return self._handle_consultation_error(e, query, start_time)
    
    async def _consult_expert(self, expert, query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Consult the expert with proper error handling.
        
        Args:
            expert: The expert to consult
            query: The user's query
            context: Optional context
            
        Returns:
            Expert response dictionary
        """
        try:
            # Check if expert has async consult method
            if hasattr(expert, 'consult') and asyncio.iscoroutinefunction(expert.consult):
                return await expert.consult(query, context)
            elif hasattr(expert, 'consult'):
                # Synchronous consult method
                loop = asyncio.get_event_loop()
                return await loop.run_in_executor(None, lambda: expert.consult(query, context))
            else:
                raise AttributeError(f"Expert {type(expert)} has no consult method")
                
        except Exception as e:
            self.logger.error(f"[SMART_CONSULTATION] Expert consultation failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'response': f"Expert consultation failed: {str(e)}"
            }
    
    def _extract_response_text(self, expert_response: Dict[str, Any]) -> str:
        """
        Extract response text from expert response dictionary.
        
        Args:
            expert_response: Expert response dictionary
            
        Returns:
            Extracted response text
        """
        if not expert_response:
            return "No response received from expert."
        
        # Try different possible response fields
        response_fields = ['response', 'answer', 'data', 'content', 'result']
        
        for field in response_fields:
            if field in expert_response:
                value = expert_response[field]
                if isinstance(value, str):
                    return value
                elif isinstance(value, dict):
                    # Try to extract text from nested dict
                    for nested_field in response_fields:
                        if nested_field in value and isinstance(value[nested_field], str):
                            return value[nested_field]
        
        # Fallback to string representation
        return str(expert_response.get('response', 'No response text available.'))
    
    def _extract_sources(self, expert_response: Dict[str, Any]) -> List[str]:
        """
        Extract sources from expert response.
        
        Args:
            expert_response: Expert response dictionary
            
        Returns:
            List of sources
        """
        sources = []
        
        if not expert_response:
            return sources
        
        # Try to extract sources from various possible locations
        if 'sources' in expert_response:
            sources.extend(expert_response['sources'])
        elif 'data' in expert_response and isinstance(expert_response['data'], dict):
            if 'sources' in expert_response['data']:
                sources.extend(expert_response['data']['sources'])
        
        return sources
    
    def _handle_expert_failure(self, expert_response: Dict[str, Any], query: str, start_time: datetime) -> ConsultationResult:
        """
        Handle expert consultation failure.
        
        Args:
            expert_response: Failed expert response
            query: Original user query
            start_time: Consultation start time
            
        Returns:
            ConsultationResult indicating failure
        """
        consultation_time = (datetime.now() - start_time).total_seconds()
        
        error_msg = expert_response.get('error', 'Unknown error') if expert_response else 'Expert unavailable'
        user_message = f"The expert is currently unavailable: {error_msg}"
        
        self.logger.warning(f"[SMART_CONSULTATION] Expert consultation failed: {error_msg}")
        
        return ConsultationResult(
            response=user_message,
            complete=False,
            confidence=0.0,
            expert_name="unknown",
            consultation_time=consultation_time,
            follow_up_questions=["Please try again later or rephrase your question."],
            missing_aspects=["expert_unavailable"],
            analysis_reasoning=f"Expert consultation failed: {error_msg}"
        )
    
    def _handle_consultation_error(self, error: Exception, query: str, start_time: datetime) -> ConsultationResult:
        """
        Handle consultation error.
        
        Args:
            error: The error that occurred
            query: Original user query
            start_time: Consultation start time
            
        Returns:
            ConsultationResult indicating error
        """
        consultation_time = (datetime.now() - start_time).total_seconds()
        
        error_msg = f"Consultation error: {str(error)}"
        user_message = "I encountered an error while consulting the expert. Please try again."
        
        self.logger.error(f"[SMART_CONSULTATION] {error_msg}")
        
        return ConsultationResult(
            response=user_message,
            complete=False,
            confidence=0.0,
            expert_name="unknown",
            consultation_time=consultation_time,
            follow_up_questions=["Please try again or contact support if the issue persists."],
            missing_aspects=["consultation_error"],
            analysis_reasoning=error_msg
        )
    
    def handle_expert_failure(self, result: Dict[str, Any]) -> ConsultationResult:
        """
        Handle expert failure from external consultation.
        
        Args:
            result: Failed consultation result
            
        Returns:
            ConsultationResult with failure information
        """
        error_msg = result.get('error', 'Unknown error') if result else 'Expert unavailable'
        user_message = f"The expert is currently unavailable: {error_msg}"
        
        return ConsultationResult(
            response=user_message,
            complete=False,
            confidence=0.0,
            expert_name="unknown",
            consultation_time=0.0,
            follow_up_questions=["Please try again later or rephrase your question."],
            missing_aspects=["expert_unavailable"],
            analysis_reasoning=f"Expert consultation failed: {error_msg}"
        ) 