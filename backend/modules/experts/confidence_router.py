"""
Confidence Router for Expert Response Routing

This module implements the routing logic for confidence-based expert responses,
deciding whether to return direct responses, route to multiple experts, or
provide partial responses with knowledge gaps.
"""

import logging
from dataclasses import dataclass
from typing import List, Optional
from .confidence_expert import ConfidenceResponse

# Import configuration management
try:
    from config.confidence_config import get_config
    CONFIG_AVAILABLE = True
except ImportError:
    CONFIG_AVAILABLE = False


@dataclass
class RoutingDecision:
    """Decision made by the confidence router"""
    decision_type: str  # "direct", "multi_expert", "partial"
    response: str
    additional_experts: Optional[List[str]] = None
    confidence: float = 0.0
    knowledge_gaps: Optional[List[str]] = None
    reasoning: str = ""


class ConfidenceRouter:
    """
    Routes expert responses based on confidence scores and expert suggestions.
    
    Decision logic:
    - ≥75% confidence: Return direct response
    - <75% confidence + suggested experts: Route to multi-expert consultation
    - <75% confidence + no suggestions: Return partial response with knowledge gaps
    """
    
    def __init__(self, confidence_threshold: Optional[float] = None):
        """
        Initialize confidence router.
        
        Args:
            confidence_threshold: Minimum confidence for direct response. 
                                If None, loads from configuration.
        """
        self.logger = logging.getLogger(__name__)
        
        # Require configuration - no fallbacks
        if not CONFIG_AVAILABLE:
            raise RuntimeError(
                "CRITICAL: Configuration system not available. "
                "ConfidenceRouter requires config/confidence_config.py to be properly set up. "
                "No fallback values allowed - fix configuration first."
            )
        
        if confidence_threshold is not None:
            # Explicit override provided
            self.confidence_threshold = confidence_threshold
            self.logger.info(f"[ROUTER] Using explicit confidence threshold: {self.confidence_threshold}")
        else:
            # Load from configuration (required)
            config = get_config()
            self.confidence_threshold = config.confidence.direct_response
            self.logger.info(f"[ROUTER] Using configured confidence threshold: {self.confidence_threshold}")
    
    def route_response(self, response: ConfidenceResponse, query: str) -> RoutingDecision:
        """
        Route a confidence response based on confidence level and expert suggestions.
        
        Args:
            response: ConfidenceResponse from an expert
            query: Original user query
            
        Returns:
            RoutingDecision with appropriate action
        """
        try:
            self.logger.info(f"[ROUTER] Routing response from {response.expert_name} "
                           f"with confidence {response.overall_confidence:.2f}")
            
            # Check if confidence meets threshold for direct response
            if response.overall_confidence >= self.confidence_threshold:
                return self._create_direct_decision(response)
            
            # Check if there are suggested experts for multi-expert consultation
            elif response.suggested_experts:
                return self._create_multi_expert_decision(response)
            
            # Low confidence with no suggestions - return partial response
            else:
                return self._create_partial_decision(response)
                
        except Exception as e:
            self.logger.error(f"[ROUTER] Error during routing: {e}")
            return self._create_fallback_decision(response, str(e))
    
    def _create_direct_decision(self, response: ConfidenceResponse) -> RoutingDecision:
        """
        Create decision for high-confidence direct response.
        
        Args:
            response: ConfidenceResponse with high confidence
            
        Returns:
            RoutingDecision for direct response
        """
        self.logger.info(f"[ROUTER] High confidence ({response.overall_confidence:.2f}) - "
                        f"returning direct response")
        
        return RoutingDecision(
            decision_type="direct",
            response=response.answer,
            confidence=response.overall_confidence,
            reasoning=f"High confidence response from {response.expert_name}: {response.reasoning}"
        )
    
    def _create_multi_expert_decision(self, response: ConfidenceResponse) -> RoutingDecision:
        """
        Create decision for multi-expert consultation.
        
        Args:
            response: ConfidenceResponse with suggested experts
            
        Returns:
            RoutingDecision for multi-expert consultation
        """
        self.logger.info(f"[ROUTER] Medium confidence ({response.overall_confidence:.2f}) with "
                        f"suggested experts: {response.suggested_experts}")
        
        # Create partial response with expert suggestions
        enhanced_response = (
            f"{response.answer}\n\n"
            f"**Confidence Level**: {response.overall_confidence:.1%}\n\n"
            f"**Knowledge Gaps**:\n"
        )
        
        if response.knowledge_gaps:
            for gap in response.knowledge_gaps:
                enhanced_response += f"- {gap}\n"
        else:
            enhanced_response += "- No specific gaps identified\n"
        
        enhanced_response += f"\n**Suggested Additional Experts**: {', '.join(response.suggested_experts)}"
        
        return RoutingDecision(
            decision_type="multi_expert",
            response=enhanced_response,
            additional_experts=response.suggested_experts,
            confidence=response.overall_confidence,
            knowledge_gaps=response.knowledge_gaps,
            reasoning=f"Medium confidence with expert suggestions: {response.reasoning}"
        )
    
    def _create_partial_decision(self, response: ConfidenceResponse) -> RoutingDecision:
        """
        Create decision for partial response with knowledge gaps.
        
        Args:
            response: ConfidenceResponse with low confidence and no expert suggestions
            
        Returns:
            RoutingDecision for partial response
        """
        self.logger.info(f"[ROUTER] Low confidence ({response.overall_confidence:.2f}) with "
                        f"no expert suggestions - returning partial response")
        
        # Create partial response highlighting knowledge gaps
        partial_response = (
            f"{response.answer}\n\n"
            f"**Confidence Level**: {response.overall_confidence:.1%}\n\n"
            f"**⚠️ Knowledge Gaps**:\n"
        )
        
        if response.knowledge_gaps:
            for gap in response.knowledge_gaps:
                partial_response += f"- {gap}\n"
        else:
            partial_response += "- Limited knowledge in this area\n"
        
        partial_response += f"\n**Note**: This response may be incomplete due to knowledge gaps."
        
        return RoutingDecision(
            decision_type="partial",
            response=partial_response,
            confidence=response.overall_confidence,
            knowledge_gaps=response.knowledge_gaps,
            reasoning=f"Low confidence with no expert suggestions: {response.reasoning}"
        )
    
    def _create_fallback_decision(self, response: ConfidenceResponse, error: str) -> RoutingDecision:
        """
        Create fallback decision when routing fails.
        
        Args:
            response: Original ConfidenceResponse
            error: Error message
            
        Returns:
            RoutingDecision with fallback response
        """
        self.logger.warning(f"[ROUTER] Using fallback decision due to error: {error}")
        
        fallback_response = (
            f"{response.answer}\n\n"
            f"**Note**: There was an issue processing the confidence assessment. "
            f"Please consider this response with caution."
        )
        
        return RoutingDecision(
            decision_type="partial",
            response=fallback_response,
            confidence=0.3,  # Low confidence due to error
            knowledge_gaps=["Routing system error occurred"],
            reasoning=f"Fallback response due to routing error: {error}"
        )
    
    def get_decision_summary(self, decision: RoutingDecision) -> str:
        """
        Get a human-readable summary of the routing decision.
        
        Args:
            decision: RoutingDecision to summarize
            
        Returns:
            Summary string
        """
        if decision.decision_type == "direct":
            return f"✅ High confidence ({decision.confidence:.1%}) - Direct response"
        elif decision.decision_type == "multi_expert":
            experts_str = ", ".join(decision.additional_experts or [])
            return f"🔄 Medium confidence ({decision.confidence:.1%}) - Multi-expert consultation with: {experts_str}"
        else:  # partial
            return f"⚠️ Low confidence ({decision.confidence:.1%}) - Partial response with knowledge gaps" 