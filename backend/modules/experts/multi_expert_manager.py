"""
Multi-Expert Manager for Parallel Expert Consultations

This module manages parallel consultations with multiple experts and
synthesizes their responses into a coherent answer.
"""

import asyncio
import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from datetime import datetime

from .confidence_router import ConfidenceRouter, RoutingDecision
from .confidence_expert import ConfidenceResponse
from .expert_registry import ExpertRegistry

# Import configuration management
try:
    from config.confidence_config import get_config
    CONFIG_AVAILABLE = True
except ImportError:
    CONFIG_AVAILABLE = False


@dataclass
class ExpertConsultationResult:
    """Result from a single expert consultation"""
    expert_name: str
    response: str
    confidence: float
    knowledge_gaps: List[str]
    suggested_experts: List[str]
    reasoning: str
    success: bool
    error: Optional[str] = None
    consultation_time: float = 0.0


@dataclass
class MultiExpertResponse:
    """Synthesized response from multiple experts"""
    primary_response: str
    expert_contributions: List[ExpertConsultationResult]
    overall_confidence: float
    knowledge_gaps: List[str]
    synthesis_notes: str
    total_consultation_time: float
    experts_consulted: List[str]


class MultiExpertManager:
    """
    Manages parallel consultations with multiple experts and synthesizes responses.
    
    This manager:
    1. Routes queries to appropriate experts based on confidence assessments
    2. Runs parallel consultations with multiple experts
    3. Synthesizes responses into coherent answers
    4. Handles timeouts and error scenarios
    """
    
    def __init__(self, expert_registry: ExpertRegistry, confidence_router: ConfidenceRouter = None):
        """
        Initialize multi-expert manager.
        
        Args:
            expert_registry: Registry containing available experts
            confidence_router: Router for confidence-based decisions
        """
        self.expert_registry = expert_registry
        self.confidence_router = confidence_router or ConfidenceRouter()
        self.logger = logging.getLogger(__name__)
        
        # Require configuration - no fallbacks
        if not CONFIG_AVAILABLE:
            raise RuntimeError(
                "CRITICAL: Configuration system not available. "
                "MultiExpertManager requires config/confidence_config.py to be properly set up. "
                "No fallback values allowed - fix configuration first."
            )
        
        # Load configuration (required)
        config = get_config()
        self.max_parallel_experts = config.multi_expert.max_parallel_experts
        self.expert_timeout = config.timeouts.default
        self.synthesis_timeout = config.multi_expert.synthesis_timeout
        self.logger.info(f"[MULTI_EXPERT_MANAGER] Using configuration: max_experts={self.max_parallel_experts}, timeout={self.expert_timeout}s")
    
    async def process_query(self, query: str, context: Dict[str, Any]) -> MultiExpertResponse:
        """
        Process query using multiple experts with confidence-based routing.
        
        Args:
            query: User's query
            context: Additional context
            
        Returns:
            Synthesized response from multiple experts
        """
        start_time = datetime.now()
        
        try:
            # Step 1: Get initial expert assessment
            initial_expert = self._get_initial_expert(query)
            if not initial_expert:
                return self._create_fallback_response(query, "No suitable expert found")
            
            # Step 2: Get confidence-based response from initial expert
            if hasattr(initial_expert, 'answer_with_confidence'):
                # Confidence-based expert
                confidence_response = await initial_expert.answer_with_confidence(query, context)
                routing_decision = self.confidence_router.route_response(confidence_response, query)
            else:
                # Legacy expert - create mock confidence response
                legacy_result = await initial_expert.consult(query, context)
                confidence_response = ConfidenceResponse(
                    answer=legacy_result.get("response", ""),
                    overall_confidence=0.7,  # Default confidence for legacy experts
                    knowledge_gaps=[],
                    suggested_experts=[],
                    reasoning="Legacy expert response",
                    expert_name=initial_expert.get_capabilities()["name"]
                )
                routing_decision = self.confidence_router.route_response(confidence_response, query)
            
            # Step 3: Execute routing decision
            if routing_decision.decision_type == "direct":
                return await self._handle_direct_response(confidence_response, start_time)
            elif routing_decision.decision_type == "multi_expert":
                return await self._handle_multi_expert_consultation(
                    query, context, routing_decision.additional_experts, start_time
                )
            else:  # partial
                return await self._handle_partial_response(confidence_response, start_time)
                
        except Exception as e:
            self.logger.error(f"[MULTI_EXPERT_MANAGER] Error processing query: {e}")
            return self._create_fallback_response(query, str(e))
    
    def _get_initial_expert(self, query: str):
        """Get the best initial expert for the query."""
        return self.expert_registry.get_expert_by_query(query)
    
    async def _handle_direct_response(self, confidence_response: ConfidenceResponse, start_time: datetime) -> MultiExpertResponse:
        """Handle direct response from single expert."""
        consultation_time = (datetime.now() - start_time).total_seconds()
        
        result = ExpertConsultationResult(
            expert_name=confidence_response.expert_name,
            response=confidence_response.answer,
            confidence=confidence_response.overall_confidence,
            knowledge_gaps=confidence_response.knowledge_gaps,
            suggested_experts=confidence_response.suggested_experts,
            reasoning=confidence_response.reasoning,
            success=True,
            consultation_time=consultation_time
        )
        
        return MultiExpertResponse(
            primary_response=confidence_response.answer,
            expert_contributions=[result],
            overall_confidence=confidence_response.overall_confidence,
            knowledge_gaps=confidence_response.knowledge_gaps,
            synthesis_notes=f"Direct response from {confidence_response.expert_name} with {confidence_response.overall_confidence:.1%} confidence",
            total_consultation_time=consultation_time,
            experts_consulted=[confidence_response.expert_name]
        )
    
    async def _handle_multi_expert_consultation(
        self, 
        query: str, 
        context: Dict[str, Any], 
        suggested_experts: List[str], 
        start_time: datetime
    ) -> MultiExpertResponse:
        """Handle consultation with multiple experts."""
        try:
            # Get expert instances
            experts = self._get_expert_instances(suggested_experts)
            if not experts:
                return self._create_fallback_response(query, "No suggested experts available")
            
            # Limit to max parallel experts
            experts = experts[:self.max_parallel_experts]
            
            # Run parallel consultations
            consultation_tasks = [
                self._consult_expert(expert, query, context)
                for expert in experts
            ]
            
            results = await asyncio.gather(*consultation_tasks, return_exceptions=True)
            
            # Process results
            expert_results = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    expert_results.append(ExpertConsultationResult(
                        expert_name=experts[i].get_capabilities()["name"],
                        response="",
                        confidence=0.0,
                        knowledge_gaps=["Consultation failed"],
                        suggested_experts=[],
                        reasoning="",
                        success=False,
                        error=str(result),
                        consultation_time=0.0
                    ))
                else:
                    expert_results.append(result)
            
            # Synthesize responses
            return self._synthesize_responses(expert_results, start_time)
            
        except Exception as e:
            self.logger.error(f"[MULTI_EXPERT_MANAGER] Error in multi-expert consultation: {e}")
            return self._create_fallback_response(query, str(e))
    
    def _get_expert_instances(self, expert_names: List[str]) -> List:
        """Get expert instances by name."""
        experts = []
        for name in expert_names:
            expert = self.expert_registry.get_expert_by_confidence_suggestion(name)
            if expert and expert.is_available():
                experts.append(expert)
        return experts
    
    async def _consult_expert(self, expert, query: str, context: Dict[str, Any]) -> ExpertConsultationResult:
        """Consult a single expert with timeout."""
        start_time = datetime.now()
        
        try:
            if hasattr(expert, 'answer_with_confidence'):
                # Confidence-based expert
                confidence_response = await asyncio.wait_for(
                    expert.answer_with_confidence(query, context),
                    timeout=self.expert_timeout
                )
                
                consultation_time = (datetime.now() - start_time).total_seconds()
                
                return ExpertConsultationResult(
                    expert_name=confidence_response.expert_name,
                    response=confidence_response.answer,
                    confidence=confidence_response.overall_confidence,
                    knowledge_gaps=confidence_response.knowledge_gaps,
                    suggested_experts=confidence_response.suggested_experts,
                    reasoning=confidence_response.reasoning,
                    success=True,
                    consultation_time=consultation_time
                )
            else:
                # Legacy expert
                legacy_result = await asyncio.wait_for(
                    expert.consult(query, context),
                    timeout=self.expert_timeout
                )
                
                consultation_time = (datetime.now() - start_time).total_seconds()
                
                return ExpertConsultationResult(
                    expert_name=expert.get_capabilities()["name"],
                    response=legacy_result.get("response", ""),
                    confidence=0.7,  # Default confidence for legacy experts
                    knowledge_gaps=[],
                    suggested_experts=[],
                    reasoning="Legacy expert response",
                    success=legacy_result.get("success", False),
                    error=legacy_result.get("error"),
                    consultation_time=consultation_time
                )
                
        except asyncio.TimeoutError:
            consultation_time = (datetime.now() - start_time).total_seconds()
            return ExpertConsultationResult(
                expert_name=expert.get_capabilities()["name"],
                response="",
                confidence=0.0,
                knowledge_gaps=["Consultation timeout"],
                suggested_experts=[],
                reasoning="",
                success=False,
                error="Expert consultation timed out",
                consultation_time=consultation_time
            )
        except Exception as e:
            consultation_time = (datetime.now() - start_time).total_seconds()
            return ExpertConsultationResult(
                expert_name=expert.get_capabilities()["name"],
                response="",
                confidence=0.0,
                knowledge_gaps=["Consultation error"],
                suggested_experts=[],
                reasoning="",
                success=False,
                error=str(e),
                consultation_time=consultation_time
            )
    
    def _synthesize_responses(self, expert_results: List[ExpertConsultationResult], start_time: datetime) -> MultiExpertResponse:
        """Synthesize responses from multiple experts."""
        total_time = (datetime.now() - start_time).total_seconds()
        
        # Filter successful consultations
        successful_results = [r for r in expert_results if r.success and r.response.strip()]
        
        if not successful_results:
            return MultiExpertResponse(
                primary_response="All expert consultations failed or returned empty responses.",
                expert_contributions=expert_results,
                overall_confidence=0.0,
                knowledge_gaps=["All experts failed"],
                synthesis_notes="No successful expert consultations",
                total_consultation_time=total_time,
                experts_consulted=[r.expert_name for r in expert_results]
            )
        
        # Find the highest confidence response as primary
        primary_result = max(successful_results, key=lambda r: r.confidence)
        
        # Combine knowledge gaps
        all_knowledge_gaps = []
        for result in successful_results:
            all_knowledge_gaps.extend(result.knowledge_gaps)
        all_knowledge_gaps = list(set(all_knowledge_gaps))  # Remove duplicates
        
        # Calculate overall confidence (average of successful consultations)
        overall_confidence = sum(r.confidence for r in successful_results) / len(successful_results)
        
        # Create synthesis notes
        synthesis_notes = f"Consulted {len(expert_results)} experts, {len(successful_results)} successful. "
        synthesis_notes += f"Primary response from {primary_result.expert_name} ({primary_result.confidence:.1%} confidence). "
        synthesis_notes += f"Overall confidence: {overall_confidence:.1%}"
        
        return MultiExpertResponse(
            primary_response=primary_result.response,
            expert_contributions=expert_results,
            overall_confidence=overall_confidence,
            knowledge_gaps=all_knowledge_gaps,
            synthesis_notes=synthesis_notes,
            total_consultation_time=total_time,
            experts_consulted=[r.expert_name for r in expert_results]
        )
    
    async def _handle_partial_response(self, confidence_response: ConfidenceResponse, start_time: datetime) -> MultiExpertResponse:
        """Handle partial response with knowledge gaps."""
        consultation_time = (datetime.now() - start_time).total_seconds()
        
        result = ExpertConsultationResult(
            expert_name=confidence_response.expert_name,
            response=confidence_response.answer,
            confidence=confidence_response.overall_confidence,
            knowledge_gaps=confidence_response.knowledge_gaps,
            suggested_experts=confidence_response.suggested_experts,
            reasoning=confidence_response.reasoning,
            success=True,
            consultation_time=consultation_time
        )
        
        return MultiExpertResponse(
            primary_response=confidence_response.answer,
            expert_contributions=[result],
            overall_confidence=confidence_response.overall_confidence,
            knowledge_gaps=confidence_response.knowledge_gaps,
            synthesis_notes=f"Partial response from {confidence_response.expert_name} with knowledge gaps",
            total_consultation_time=consultation_time,
            experts_consulted=[confidence_response.expert_name]
        )
    
    def _create_fallback_response(self, query: str, error: str) -> MultiExpertResponse:
        """Create fallback response when processing fails."""
        return MultiExpertResponse(
            primary_response=f"I encountered an error while processing your query: {error}. Please try again or contact support.",
            expert_contributions=[],
            overall_confidence=0.0,
            knowledge_gaps=["System error"],
            synthesis_notes=f"Fallback response due to error: {error}",
            total_consultation_time=0.0,
            experts_consulted=[]
        )
    
    def get_manager_status(self) -> Dict[str, Any]:
        """Get status information about the manager."""
        return {
            "max_parallel_experts": self.max_parallel_experts,
            "expert_timeout": self.expert_timeout,
            "synthesis_timeout": self.synthesis_timeout,
            "expert_registry_status": self.expert_registry.get_registry_status()
        } 