"""
Confidence-Based Expert Base Class

This module provides the foundation for experts that can self-assess their confidence
and suggest other experts when they lack knowledge. Uses OllamaClient for local LLM
confidence assessment.
"""

import json
import re
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
try:
    from modules.llm.ollama_client import OllamaClient
except ImportError:
    try:
        from ..llm.ollama_client import OllamaClient
    except ImportError:
        # Fallback for testing
        OllamaClient = None

# Import configuration management
try:
    from config.confidence_config import get_config
    CONFIG_AVAILABLE = True
except ImportError:
    CONFIG_AVAILABLE = False


@dataclass
class ConfidenceResponse:
    """Structured response from a confidence-based expert"""
    answer: str
    overall_confidence: float  # 0.0-1.0
    knowledge_gaps: List[str]
    suggested_experts: List[str]
    reasoning: str
    expert_name: str


class ConfidenceBasedExpert(ABC):
    """
    Base class for experts that can self-assess confidence and suggest other experts.
    
    This expert type uses OllamaClient for local LLM confidence assessment,
    providing structured responses with confidence scores, knowledge gaps,
    and expert suggestions.
    """
    
    def __init__(self, expert_name: str, llm_client: Optional[OllamaClient] = None):
        """
        Initialize confidence-based expert.
        
        Args:
            expert_name: Name of this expert for identification
            llm_client: OllamaClient instance for confidence assessment
        """
        self.expert_name = expert_name
        self.llm_client = llm_client or OllamaClient(instance_name="confidence")
        self.logger = logging.getLogger(f"{__name__}.{expert_name}")
    
    def get_priority(self) -> int:
        """
        Expert priority for selection (lower number = higher priority).
        
        Returns:
            Priority level (default 1 for confidence-based experts)
        """
        return 1
    
    @abstractmethod
    async def answer_with_confidence(self, query: str, context: Dict[str, Any]) -> ConfidenceResponse:
        """
        Answer a query with confidence assessment.
        
        Args:
            query: The user's question
            context: Additional context (flight data, parameters, etc.)
            
        Returns:
            ConfidenceResponse with answer, confidence, and expert suggestions
        """
        pass
    
    def _build_confidence_prompt(self, query: str, context: Dict[str, Any]) -> str:
        """
        Build the confidence assessment prompt for the LLM.
        
        Args:
            query: The user's question
            context: Additional context
            
        Returns:
            Formatted prompt for confidence assessment
        """
        # Require configuration - no fallbacks
        if not CONFIG_AVAILABLE:
            raise RuntimeError(
                "CRITICAL: Configuration system not available. "
                "ConfidenceBasedExpert requires config/confidence_config.py to be properly set up. "
                "No fallback values allowed - fix configuration first."
            )
        
        # Load configuration (required)
        config = get_config()
        guidelines = config.get_confidence_prompt_guidelines()
        format_instructions = config.get_confidence_format_instructions()
        available_experts = ", ".join(config.get_available_expert_types())
        
        # Build prompt with configuration
        prompt = f"""
You are {self.expert_name}, an expert in your domain. Assess your confidence in answering the following query.

USER QUERY: {query}

CONTEXT: {json.dumps(context, indent=2) if context else "No additional context provided"}

Please provide a structured response in the following JSON format:

{format_instructions}

{guidelines}

KNOWLEDGE GAPS: Be specific about what you don't know or are uncertain about.

SUGGESTED EXPERTS: Available experts include: {available_experts}
Recommend other experts who might have better knowledge in areas where you lack confidence.

Respond only with valid JSON. Do not include any text before or after the JSON.
"""
        return prompt
    
    def _parse_confidence_response(self, llm_response: str) -> ConfidenceResponse:
        """
        Parse the LLM response into a structured ConfidenceResponse.
        
        Args:
            llm_response: Raw response from the LLM
            
        Returns:
            Parsed ConfidenceResponse with fallback values on parsing errors
        """
        try:
            # Clean the response - remove any non-JSON text
            cleaned_response = self._extract_json_from_response(llm_response)
            
            # Parse JSON
            parsed = json.loads(cleaned_response)
            
            # Extract fields with validation
            answer = parsed.get('answer', 'Unable to provide a confident answer.')
            overall_confidence = self._validate_confidence(parsed.get('overall_confidence', 0.0))
            knowledge_gaps = parsed.get('knowledge_gaps', [])
            suggested_experts = parsed.get('suggested_experts', [])
            reasoning = parsed.get('reasoning', 'No reasoning provided.')
            
            # Ensure lists are actually lists
            if not isinstance(knowledge_gaps, list):
                knowledge_gaps = [str(knowledge_gaps)] if knowledge_gaps else []
            if not isinstance(suggested_experts, list):
                suggested_experts = [str(suggested_experts)] if suggested_experts else []
            
            return ConfidenceResponse(
                answer=answer,
                overall_confidence=overall_confidence,
                knowledge_gaps=knowledge_gaps,
                suggested_experts=suggested_experts,
                reasoning=reasoning,
                expert_name=self.expert_name
            )
            
        except (json.JSONDecodeError, KeyError, TypeError) as e:
            self.logger.warning(f"Failed to parse confidence response: {e}")
            self.logger.debug(f"Raw LLM response: {llm_response}")
            
            # Return fallback response
            return ConfidenceResponse(
                answer="I encountered an error while assessing my confidence. Here's what I can tell you: " + 
                       (llm_response[:500] + "..." if len(llm_response) > 500 else llm_response),
                overall_confidence=0.3,  # Low confidence due to parsing error
                knowledge_gaps=["Unable to properly assess knowledge gaps due to parsing error"],
                suggested_experts=[],  # Can't make suggestions on parsing error
                reasoning="Failed to parse confidence assessment from LLM response",
                expert_name=self.expert_name
            )
    
    def _extract_json_from_response(self, response: str) -> str:
        """
        Extract JSON from LLM response, handling common formatting issues.
        
        Args:
            response: Raw LLM response
            
        Returns:
            Cleaned JSON string
        """
        # Try to find JSON block
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            return json_match.group(0)
        
        # If no JSON found, return the whole response (will fail gracefully)
        return response
    
    def _validate_confidence(self, confidence: Any) -> float:
        """
        Validate and normalize confidence score.
        
        Args:
            confidence: Raw confidence value
            
        Returns:
            Normalized confidence float between 0.0 and 1.0
        """
        try:
            confidence_float = float(confidence)
            # Clamp between 0.0 and 1.0
            return max(0.0, min(1.0, confidence_float))
        except (ValueError, TypeError):
            self.logger.warning(f"Invalid confidence value: {confidence}, using 0.5")
            return 0.5
    
    def get_capabilities(self) -> Dict[str, Any]:
        """
        Return expert capabilities including confidence-based features.
        
        Returns:
            Dict with expert capabilities
        """
        return {
            "name": self.expert_name,
            "description": f"Confidence-based expert with self-assessment capabilities",
            "confidence_based": True,
            "query_types": self._get_query_types(),
            "keywords": self._get_keywords()
        }
    
    @abstractmethod
    def _get_query_types(self) -> List[str]:
        """Return list of query types this expert handles."""
        pass
    
    @abstractmethod
    def _get_keywords(self) -> List[str]:
        """Return list of keywords that indicate this expert should be used."""
        pass
    
    def is_available(self) -> bool:
        """
        Check if this expert is available for consultation.
        
        Returns:
            True if expert is ready to answer questions
        """
        return self.llm_client is not None 