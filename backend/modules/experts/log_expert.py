"""
Log Expert for Flight-Specific Queries

This expert extends ConfidenceBasedExpert to provide flight-specific expertise
using data from BaseLogParserModule. It can answer questions about flight timeline,
vehicle motion, health status, and flight events.
"""

import asyncio
import time
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
import json

from .confidence_expert import ConfidenceBasedExpert, ConfidenceResponse
from .base_expert import BaseExpert


class LogExpert(ConfidenceBasedExpert):
    """
    Flight log expert with confidence assessment capabilities.
    
    This expert analyzes flight data from BaseLogParserModule to answer
    flight-specific questions about timeline, motion, health, and events.
    """
    
    def __init__(self, base_module=None, llm_client=None):
        """
        Initialize flight log expert.
        
        Args:
            base_module: BaseLogParserModule instance with flight data
            llm_client: OllamaClient for confidence assessment
        """
        super().__init__("Log Expert", llm_client)
        self.base_module = base_module
        
        # Log initialization
        self.logger.info(f"[LOG_EXPERT] Initialized with base module: {base_module is not None}")
    
    async def answer_with_confidence(self, query: str, context: Dict[str, Any]) -> ConfidenceResponse:
        """
        Answer flight-specific query with confidence assessment.
        
        This method:
        1. Extracts flight context from BaseLogParserModule
        2. Analyzes the query against available flight data
        3. Uses local LLM to assess confidence and suggest other experts
        4. Returns structured confidence response
        
        Args:
            query: The user's question
            context: Additional context (may include flight data)
            
        Returns:
            ConfidenceResponse with answer, confidence, and expert suggestions
        """
        try:
            # Step 1: Extract flight context
            flight_context = self._extract_flight_context()
            
            # Step 2: Analyze query against flight data
            flight_analysis = self._analyze_flight_query(query, flight_context)
            
            # Step 3: Assess confidence using local LLM
            confidence_response = await self._assess_confidence(query, context, flight_analysis)
            
            return confidence_response
            
        except Exception as e:
            self.logger.error(f"[LOG_EXPERT] Error in answer_with_confidence: {e}")
            return self._create_fallback_response(query, str(e))
    
    def _extract_flight_context(self) -> Dict[str, Any]:
        """
        Extract comprehensive flight context from BaseLogParserModule.
        
        Returns:
            Dictionary containing flight data, motion analysis, and health status
        """
        if not self.base_module:
            return {"error": "No flight data available"}
        
        try:
            context = {
                "flight_info": {},
                "motion_data": {},
                "health_status": {},
                "timeline": {},
                "parameters": {}
            }
            
            # Extract basic flight information
            if hasattr(self.base_module, 'ulog_filename') and self.base_module.ulog_filename:
                context["flight_info"]["filename"] = self.base_module.ulog_filename
            
            if hasattr(self.base_module, 'is_blue') and self.base_module.is_blue is not None:
                context["flight_info"]["is_blue_variant"] = self.base_module.is_blue
            
            # Extract motion data
            if hasattr(self.base_module, 'hover_ts') and self.base_module.hover_ts:
                context["motion_data"]["hover_timestamps"] = len(self.base_module.hover_ts)
                context["motion_data"]["hover_sections"] = self.base_module.hover_ts
            
            if hasattr(self.base_module, 'fastforward_ts') and self.base_module.fastforward_ts:
                context["motion_data"]["fastforward_timestamps"] = len(self.base_module.fastforward_ts)
                context["motion_data"]["fastforward_sections"] = self.base_module.fastforward_ts
            
            if hasattr(self.base_module, 'vehicle_motion_ts') and self.base_module.vehicle_motion_ts:
                context["motion_data"]["vehicle_motion_timestamps"] = len(self.base_module.vehicle_motion_ts)
                context["motion_data"]["vehicle_motion_sections"] = self.base_module.vehicle_motion_ts
            
            # Extract health check results
            if hasattr(self.base_module, 'validation_results') and self.base_module.validation_results:
                context["health_status"] = self.base_module.validation_results
            
            # Extract processed results
            if hasattr(self.base_module, 'get_processed_results'):
                processed_results = self.base_module.get_processed_results()
                if processed_results.get('summary'):
                    context["flight_info"]["summary"] = processed_results['summary']
                if processed_results.get('health_check_results'):
                    context["health_status"].update(processed_results['health_check_results'])
                if processed_results.get('parameters'):
                    context["parameters"] = processed_results['parameters']
            
            # Extract timeline information
            if hasattr(self.base_module, 'vehicle_not_landed_indexes') and self.base_module.vehicle_not_landed_indexes:
                context["timeline"]["not_landed_indexes"] = len(self.base_module.vehicle_not_landed_indexes)
            
            # Extract error information
            if hasattr(self.base_module, 'ulg_err') and self.base_module.ulg_err:
                context["errors"] = list(self.base_module.ulg_err.keys())
            
            return context
            
        except Exception as e:
            self.logger.error(f"[LOG_EXPERT] Error extracting flight context: {e}")
            return {"error": f"Failed to extract flight context: {str(e)}"}
    
    def _analyze_flight_query(self, query: str, flight_context: Dict[str, Any]) -> str:
        """
        Analyze flight query against available flight data.
        
        Args:
            query: The user's question
            flight_context: Extracted flight context
            
        Returns:
            Analysis of the query against available flight data
        """
        try:
            analysis = []
            
            # Check if we have basic flight data
            if flight_context.get("error"):
                return f"Flight data not available: {flight_context['error']}"
            
            # Analyze query type and available data
            query_lower = query.lower()
            
            # Timeline queries
            if any(word in query_lower for word in ["when", "time", "timeline", "duration", "start", "end"]):
                analysis.append("TIMELINE ANALYSIS:")
                if flight_context.get("motion_data", {}).get("hover_timestamps"):
                    analysis.append(f"- Found {flight_context['motion_data']['hover_timestamps']} hover sections")
                if flight_context.get("motion_data", {}).get("fastforward_timestamps"):
                    analysis.append(f"- Found {flight_context['motion_data']['fastforward_timestamps']} fast forward sections")
                if flight_context.get("motion_data", {}).get("vehicle_motion_timestamps"):
                    analysis.append(f"- Found {flight_context['motion_data']['vehicle_motion_timestamps']} motion sections")
            
            # Motion queries
            if any(word in query_lower for word in ["motion", "movement", "hover", "fast forward", "velocity", "speed"]):
                analysis.append("MOTION ANALYSIS:")
                motion_data = flight_context.get("motion_data", {})
                if motion_data.get("hover_timestamps"):
                    analysis.append(f"- Hover sections: {motion_data['hover_timestamps']}")
                if motion_data.get("fastforward_timestamps"):
                    analysis.append(f"- Fast forward sections: {motion_data['fastforward_timestamps']}")
                if motion_data.get("vehicle_motion_timestamps"):
                    analysis.append(f"- Vehicle motion sections: {motion_data['vehicle_motion_timestamps']}")
            
            # Health queries
            if any(word in query_lower for word in ["health", "status", "error", "problem", "issue", "fault"]):
                analysis.append("HEALTH STATUS ANALYSIS:")
                health_status = flight_context.get("health_status", {})
                if health_status:
                    analysis.append(f"- Health checks available: {list(health_status.keys())}")
                if flight_context.get("errors"):
                    analysis.append(f"- Errors detected: {flight_context['errors']}")
            
            # Parameter queries
            if any(word in query_lower for word in ["parameter", "setting", "config", "value"]):
                analysis.append("PARAMETER ANALYSIS:")
                if flight_context.get("parameters"):
                    analysis.append(f"- Parameters available: {len(flight_context['parameters'])} parameters")
            
            # Summary queries
            if any(word in query_lower for word in ["summary", "overview", "what happened", "describe"]):
                analysis.append("SUMMARY ANALYSIS:")
                if flight_context.get("flight_info", {}).get("summary"):
                    analysis.append("- Flight summary available")
                if flight_context.get("flight_info", {}).get("filename"):
                    analysis.append(f"- Flight file: {flight_context['flight_info']['filename']}")
            
            # If no specific analysis, provide general overview
            if not analysis:
                analysis.append("GENERAL FLIGHT DATA ANALYSIS:")
                if flight_context.get("motion_data"):
                    analysis.append("- Motion data available")
                if flight_context.get("health_status"):
                    analysis.append("- Health status data available")
                if flight_context.get("parameters"):
                    analysis.append("- Parameter data available")
            
            return "\n".join(analysis)
            
        except Exception as e:
            self.logger.error(f"[LOG_EXPERT] Error analyzing flight query: {e}")
            return f"Error analyzing flight query: {str(e)}"
    
    async def _assess_confidence(self, query: str, context: Dict[str, Any], flight_analysis: str) -> ConfidenceResponse:
        """
        Assess confidence in answering flight query using local LLM.
        
        Args:
            query: Original user query
            context: Additional context
            flight_analysis: Analysis of query against flight data
            
        Returns:
            ConfidenceResponse with assessment
        """
        try:
            # Build confidence assessment prompt
            prompt = self._build_log_confidence_prompt(query, context, flight_analysis)
            
            # Get confidence assessment from local LLM
            llm_response = await self.llm_client.generate_response(prompt)
            
            # Parse confidence response
            confidence_response = self._parse_confidence_response(llm_response)
            
            # Override the answer with the flight analysis
            confidence_response.answer = flight_analysis
            
            return confidence_response
            
        except Exception as e:
            self.logger.error(f"[LOG_EXPERT] Error assessing confidence: {e}")
            return self._create_fallback_response(query, str(e))
    
    def _build_log_confidence_prompt(self, query: str, context: Dict[str, Any], flight_analysis: str) -> str:
        """
        Build flight log-specific confidence assessment prompt.
        
        Args:
            query: Original user query
            context: Additional context
            flight_analysis: Analysis of query against flight data
            
        Returns:
            Formatted prompt for confidence assessment
        """
        prompt = f"""
You are a Log Expert assessing your confidence in answering a flight-specific query.

USER QUERY: {query}

FLIGHT CONTEXT: {json.dumps(context, indent=2) if context else "No additional context provided"}

FLIGHT ANALYSIS: {flight_analysis}

Based on the query and your flight data analysis, assess your confidence level and identify any knowledge gaps or areas where other experts might help.

Please provide a structured response in the following JSON format:

{{
    "overall_confidence": 0.85,
    "knowledge_gaps": ["List any areas where you lack knowledge"],
    "suggested_experts": ["List other experts who might help"],
    "reasoning": "Explain your confidence level and reasoning"
}}

CONFIDENCE GUIDELINES FOR LOG EXPERT:
- 0.9-1.0: Very high confidence - comprehensive flight data available, clear timeline/motion analysis
- 0.75-0.89: High confidence - good flight data, minor gaps in specific details
- 0.5-0.74: Medium confidence - some flight data, significant gaps in analysis
- 0.25-0.49: Low confidence - limited flight data available
- 0.0-0.24: Very low confidence - minimal flight data or no relevant data

KNOWLEDGE GAPS: Be specific about flight data, timeline, or motion aspects you're uncertain about.

SUGGESTED EXPERTS: Consider suggesting:
- "PX4 Expert" for technical PX4 firmware and parameter questions
- "Flight Analysis Expert" for detailed motion and behavior analysis
- "Health Check Expert" for system health and diagnostics
- "Parameter Expert" for specific parameter questions

Respond only with valid JSON. Do not include any text before or after the JSON.
"""
        return prompt
    
    def _create_fallback_response(self, query: str, error: str) -> ConfidenceResponse:
        """
        Create fallback response when confidence assessment fails.
        
        Args:
            query: Original user query
            error: Error message
            
        Returns:
            Fallback ConfidenceResponse
        """
        return ConfidenceResponse(
            answer=f"I encountered an error while processing your flight query: {error}. Please try again or contact support.",
            overall_confidence=0.3,  # Low confidence due to error
            knowledge_gaps=["System error occurred during processing"],
            suggested_experts=["PX4 Expert"],  # Suggest PX4 expert as fallback
            reasoning=f"Fallback response due to system error: {error}",
            expert_name=self.expert_name
        )
    
    # Backward compatibility methods for existing system
    async def consult(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Backward compatibility method for existing expert system.
        
        This method maintains compatibility with the existing BaseExpert interface
        while using the new confidence-based system internally.
        
        Args:
            query: The user's question
            context: Additional context
            
        Returns:
            Standardized response format compatible with existing system
        """
        try:
            # Get confidence-based response
            confidence_response = await self.answer_with_confidence(query, context)
            
            # Convert to legacy format
            return {
                "success": True,
                "data": {
                    "response": confidence_response.answer,
                    "confidence": confidence_response.overall_confidence,
                    "knowledge_gaps": confidence_response.knowledge_gaps,
                    "suggested_experts": confidence_response.suggested_experts,
                    "reasoning": confidence_response.reasoning
                },
                "response": confidence_response.answer,
                "error": None,
                "user_message": None,
                "error_type": None,
                "debug_info": f"Confidence-based Log expert consultation successful (confidence: {confidence_response.overall_confidence:.2f})"
            }
            
        except Exception as e:
            self.logger.error(f"[LOG_EXPERT] Error in consult method: {e}")
            return {
                "success": False,
                "data": None,
                "response": "",
                "error": str(e),
                "user_message": "Log expert consultation failed",
                "error_type": "consultation_failed",
                "debug_info": f"Error: {str(e)}"
            }
    
    def _get_query_types(self) -> List[str]:
        """Return flight log-specific query types."""
        return ["flight_timeline", "motion_analysis", "health_status", "flight_events", "log_analysis"]
    
    def _get_keywords(self) -> List[str]:
        """Return flight log-specific keywords."""
        return [
            "flight", "log", "timeline", "when", "time", "motion", "movement", "hover", 
            "fast forward", "velocity", "speed", "health", "status", "error", "problem",
            "issue", "fault", "summary", "overview", "what happened", "describe",
            "duration", "start", "end", "takeoff", "landing", "flight data", "log file"
        ]
    
    def is_available(self) -> bool:
        """Check if Log expert is available."""
        return self.base_module is not None and self.llm_client is not None
    
    def get_timeout(self) -> int:
        """Log expert timeout (30 seconds)."""
        return 30
    
    def get_priority(self) -> int:
        """Log expert priority (medium priority for flight queries)."""
        return 2
    
    def can_handle_query(self, query: str) -> bool:
        """
        Enhanced query matching for flight log-specific queries.
        
        Args:
            query: The user's query
            
        Returns:
            True if this expert should handle this query
        """
        query_lower = query.lower()
        
        # Flight log-specific keywords that indicate this expert should be used
        log_keywords = [
            "flight", "log", "timeline", "when", "time", "motion", "movement", "hover",
            "fast forward", "velocity", "speed", "health", "status", "error", "problem",
            "issue", "fault", "summary", "overview", "what happened", "describe",
            "duration", "start", "end", "takeoff", "landing", "flight data", "log file"
        ]
        
        # Check for flight log-specific keywords
        if any(keyword in query_lower for keyword in log_keywords):
            return True
        
        # Check for timeline questions
        timeline_indicators = [
            "when", "time", "timeline", "duration", "start", "end", "how long"
        ]
        
        if any(indicator in query_lower for indicator in timeline_indicators):
            # Additional check for flight context
            flight_context_keywords = [
                "flight", "log", "hover", "motion", "takeoff", "landing"
            ]
            
            if any(context_keyword in query_lower for context_keyword in flight_context_keywords):
                return True
        
        return False 