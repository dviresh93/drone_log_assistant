"""
Consultation manager for iterative PX4 expert consultations.

This module manages multiple consultation attempts with query refinement
to improve response quality when initial attempts fail.
"""

import asyncio
import logging
import time
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass

from .response_validator import ResponseValidator, ValidationResult


@dataclass
class ConsultationAttempt:
    """Represents a single consultation attempt."""
    attempt_number: int
    query: str
    response: str
    validation_result: ValidationResult
    duration: float
    success: bool


@dataclass
class ConsultationResult:
    """Result of iterative consultation process."""
    final_response: str
    attempts: List[ConsultationAttempt]
    total_attempts: int
    successful_attempts: int
    best_quality_score: float
    final_validation: ValidationResult
    consultation_successful: bool


class ConsultationManager:
    """Manages iterative consultation with query refinement."""
    
    def __init__(self, max_attempts: int = 3, min_quality_threshold: float = 60.0):
        """
        Initialize consultation manager.
        
        Args:
            max_attempts: Maximum number of consultation attempts
            min_quality_threshold: Minimum quality score to consider successful
        """
        self.max_attempts = max_attempts
        self.min_quality_threshold = min_quality_threshold
        self.validator = ResponseValidator()
        self.logger = logging.getLogger(__name__)
        
        # Query refinement templates for different attempt types
        self.query_refinements = {
            1: lambda q: q,  # Original query
            2: lambda q: f"Please provide technical details about: {q}",
            3: lambda q: f"Explain the PX4 implementation and parameters for: {q}"
        }
    
    async def consult_with_retries(self, 
                                 expert_consult_func,
                                 original_query: str, 
                                 context: Dict[str, Any]) -> ConsultationResult:
        """
        Perform iterative consultation with retry logic.
        
        Args:
            expert_consult_func: Function to call for expert consultation
            original_query: The original user query
            context: Additional context for the consultation
            
        Returns:
            ConsultationResult with all attempt details
        """
        attempts = []
        best_response = ""
        best_quality_score = 0.0
        best_validation = None
        
        self.logger.info(f"[CONSULTATION] Starting iterative consultation for: '{original_query}'")
        
        for attempt_num in range(1, self.max_attempts + 1):
            # Refine query based on attempt number
            refined_query = self.query_refinements[attempt_num](original_query)
            
            self.logger.info(f"[CONSULTATION] Attempt {attempt_num}/{self.max_attempts} with query: '{refined_query}'")
            
            # Perform consultation
            attempt_start = time.time()
            try:
                result = await expert_consult_func(refined_query, context)
                duration = time.time() - attempt_start
                
                if result.get('success'):
                    response_text = self._extract_response_text(result)
                    
                    # Validate response quality
                    validation = self.validator.validate_px4_response(response_text, original_query)
                    
                    attempt = ConsultationAttempt(
                        attempt_number=attempt_num,
                        query=refined_query,
                        response=response_text,
                        validation_result=validation,
                        duration=duration,
                        success=validation.is_valid and validation.quality_score >= self.min_quality_threshold
                    )
                    
                    self.logger.info(f"[CONSULTATION] Attempt {attempt_num} completed - "
                                   f"Quality: {validation.quality_score:.1f}/100, "
                                   f"Valid: {validation.is_valid}")
                    
                    # Track best response
                    if validation.quality_score > best_quality_score:
                        best_response = response_text
                        best_quality_score = validation.quality_score
                        best_validation = validation
                    
                    attempts.append(attempt)
                    
                    # Check if we have a good enough response
                    if validation.is_valid and validation.quality_score >= self.min_quality_threshold:
                        self.logger.info(f"[CONSULTATION] High-quality response found on attempt {attempt_num}")
                        break
                        
                else:
                    # Consultation failed
                    attempt = ConsultationAttempt(
                        attempt_number=attempt_num,
                        query=refined_query,
                        response="",
                        validation_result=ValidationResult(
                            is_valid=False,
                            confidence=0.0,
                            issues=["consultation_failed"],
                            quality_score=0.0,
                            technical_content_present=False,
                            placeholder_detected=False
                        ),
                        duration=duration,
                        success=False
                    )
                    attempts.append(attempt)
                    
                    self.logger.warning(f"[CONSULTATION] Attempt {attempt_num} failed: {result.get('error', 'Unknown error')}")
                    
            except Exception as e:
                duration = time.time() - attempt_start
                self.logger.error(f"[CONSULTATION] Attempt {attempt_num} exception: {e}")
                
                attempt = ConsultationAttempt(
                    attempt_number=attempt_num,
                    query=refined_query,
                    response="",
                    validation_result=ValidationResult(
                        is_valid=False,
                        confidence=0.0,
                        issues=["exception_occurred"],
                        quality_score=0.0,
                        technical_content_present=False,
                        placeholder_detected=False
                    ),
                    duration=duration,
                    success=False
                )
                attempts.append(attempt)
        
        # Determine final result
        successful_attempts = sum(1 for a in attempts if a.success)
        consultation_successful = successful_attempts > 0
        
        if not consultation_successful:
            # Create a failure message
            best_response = self._generate_failure_message(original_query, attempts)
            best_validation = ValidationResult(
                is_valid=False,
                confidence=0.0,
                issues=["all_attempts_failed"],
                quality_score=0.0,
                technical_content_present=False,
                placeholder_detected=False
            )
        
        result = ConsultationResult(
            final_response=best_response,
            attempts=attempts,
            total_attempts=len(attempts),
            successful_attempts=successful_attempts,
            best_quality_score=best_quality_score,
            final_validation=best_validation or ValidationResult(
                is_valid=False,
                confidence=0.0,
                issues=["no_validation"],
                quality_score=0.0,
                technical_content_present=False,
                placeholder_detected=False
            ),
            consultation_successful=consultation_successful
        )
        
        self.logger.info(f"[CONSULTATION] Consultation completed - "
                        f"Success: {consultation_successful}, "
                        f"Best Quality: {best_quality_score:.1f}/100, "
                        f"Attempts: {len(attempts)}")
        
        return result
    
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
    
    def _generate_failure_message(self, original_query: str, attempts: List[ConsultationAttempt]) -> str:
        """Generate a failure message when all attempts fail."""
        error_summary = []
        
        for attempt in attempts:
            if attempt.validation_result.issues:
                issues = ', '.join(attempt.validation_result.issues)
                error_summary.append(f"Attempt {attempt.attempt_number}: {issues}")
        
        return f"""❌ **PX4 Expert Consultation Failed**

I was unable to provide a satisfactory answer to your question: "{original_query}"

**Consultation Summary:**
• Total attempts: {len(attempts)}
• Successful attempts: {sum(1 for a in attempts if a.success)}
• Best quality score: {max((a.validation_result.quality_score for a in attempts), default=0.0):.1f}/100

**Issues encountered:**
{chr(10).join(f"• {error}" for error in error_summary)}

**Recommendations:**
• Try rephrasing your question with more specific PX4 terminology
• Ask about specific PX4 parameters (e.g., COM_RCL_EXCEPT, RTL_RETURN_ALT)
• Include technical context about what you're trying to accomplish
• Contact support if this issue persists

The PX4 expert system may be experiencing technical difficulties. Please try again later or contact support for assistance."""
    
    def get_consultation_summary(self, result: ConsultationResult) -> str:
        """Get a human-readable consultation summary."""
        if result.consultation_successful:
            return (f"✅ Consultation successful after {result.total_attempts} attempts "
                   f"(Quality: {result.best_quality_score:.1f}/100)")
        else:
            return (f"❌ Consultation failed after {result.total_attempts} attempts "
                   f"(Best Quality: {result.best_quality_score:.1f}/100)") 