"""
Response synthesis system for intelligently combining px4_agent expertise with local flight data.
"""

import logging
from typing import Dict, Any, List, Optional

class ResponseSynthesizer:
    """
    Intelligently combines local flight data with PX4 expert knowledge.
    Provides formatted responses with source attribution.
    """
    
    def __init__(self):
        """Initialize the response synthesizer."""
        self.logger = logging.getLogger(__name__)
    
    def synthesize_response(self, user_query: str, local_context: str, px4_response: str) -> str:
        """
        Combine local flight data with PX4 expert knowledge.
        
        Args:
            user_query: The user's original question
            local_context: Local flight data context
            px4_response: Response from px4_agent
            
        Returns:
            Synthesized response combining both sources
        """
        try:
            self.logger.info(f"[SYNTHESIS] Starting response synthesis for query: '{user_query}'")
            self.logger.info(f"[SYNTHESIS] Local context length: {len(local_context) if local_context else 0} chars")
            self.logger.info(f"[SYNTHESIS] PX4 response length: {len(px4_response) if px4_response else 0} chars")
            
            # Extract key information from local context
            self.logger.debug(f"[SYNTHESIS] Step 1: Extracting local insights...")
            local_insights = self._extract_local_insights(local_context)
            self.logger.info(f"[SYNTHESIS] Local insights extracted: {len(local_insights)} categories")
            self.logger.debug(f"[SYNTHESIS] Local insights: {local_insights}")
            
            # Extract key information from PX4 response
            self.logger.debug(f"[SYNTHESIS] Step 2: Extracting PX4 insights...")
            px4_insights = self._extract_px4_insights(px4_response)
            self.logger.info(f"[SYNTHESIS] PX4 insights extracted: {len(px4_insights)} categories")
            self.logger.debug(f"[SYNTHESIS] PX4 insights: {px4_insights}")
            
            # Combine insights intelligently
            self.logger.debug(f"[SYNTHESIS] Step 3: Combining insights...")
            combined_response = self._combine_insights(user_query, local_insights, px4_insights)
            self.logger.info(f"[SYNTHESIS] Combined response length: {len(combined_response)} chars")
            
            # Add source attribution
            self.logger.debug(f"[SYNTHESIS] Step 4: Adding source attribution...")
            final_response = self.add_source_attribution(combined_response, ["flight_data", "px4_expert"])
            self.logger.info(f"[SYNTHESIS] Final response length: {len(final_response)} chars")
            self.logger.debug(f"[SYNTHESIS] Final response preview: {final_response[:200]}...")
            
            return final_response
            
        except Exception as e:
            self.logger.error(f"[SYNTHESIS] Error synthesizing response: {e}")
            return "I encountered an error while combining the information. Please try again."
    
    def _extract_local_insights(self, local_context: str) -> Dict[str, Any]:
        """
        Extract key insights from local flight data.
        
        Args:
            local_context: Local flight data context
            
        Returns:
            Dictionary of extracted insights
        """
        insights = {
            "flight_events": [],
            "parameters": {},
            "issues": [],
            "statistics": {}
        }
        
        if not local_context:
            return insights
        
        try:
            # Simple keyword-based extraction for now
            context_lower = local_context.lower()
            
            # Extract flight events
            if "oscillation" in context_lower:
                insights["flight_events"].append("roll oscillation detected")
            if "battery" in context_lower and "low" in context_lower:
                insights["flight_events"].append("battery voltage low")
            if "gps" in context_lower and "loss" in context_lower:
                insights["flight_events"].append("GPS signal loss")
            
            # Extract parameters (simple pattern matching)
            import re
            param_pattern = r'(\w+)\s*[:=]\s*([\d.]+)'
            params = re.findall(param_pattern, local_context)
            for param_name, param_value in params:
                insights["parameters"][param_name] = param_value
            
            # Extract issues
            if "fail" in context_lower:
                insights["issues"].append("health check failures detected")
            if "error" in context_lower:
                insights["issues"].append("system errors detected")
            
        except Exception as e:
            self.logger.warning(f"Error extracting local insights: {e}")
        
        return insights
    
    def _extract_px4_insights(self, px4_response: str) -> Dict[str, Any]:
        """
        Extract key insights from PX4 expert response.
        
        Args:
            px4_response: Response from px4_agent
            
        Returns:
            Dictionary of extracted insights
        """
        insights = {
            "technical_explanations": [],
            "recommendations": [],
            "system_knowledge": [],
            "parameter_effects": []
        }
        
        if not px4_response:
            return insights
        
        try:
            response_lower = px4_response.lower()
            
            # Extract technical explanations
            if "failsafe" in response_lower:
                insights["technical_explanations"].append("failsafe mechanism explanation")
            if "algorithm" in response_lower:
                insights["technical_explanations"].append("algorithm details")
            if "parameter" in response_lower:
                insights["parameter_effects"].append("parameter effects explanation")
            
            # Extract recommendations
            if "recommend" in response_lower or "suggest" in response_lower:
                insights["recommendations"].append("expert recommendations")
            
            # Extract system knowledge
            if "px4" in response_lower:
                insights["system_knowledge"].append("PX4 system knowledge")
            
        except Exception as e:
            self.logger.warning(f"Error extracting PX4 insights: {e}")
        
        return insights
    
    def _combine_insights(self, user_query: str, local_insights: Dict[str, Any], px4_insights: Dict[str, Any]) -> str:
        """
        Intelligently combine local and PX4 insights.
        
        Args:
            user_query: The user's original question
            local_insights: Insights from local flight data
            px4_insights: Insights from PX4 expert
            
        Returns:
            Combined response
        """
        try:
            # Start with user query context
            response_parts = [f"Based on your question about '{user_query}', here's what I found:"]
            
            # Add local flight data insights
            if local_insights["flight_events"]:
                response_parts.append("\n📊 Flight Data Analysis:")
                for event in local_insights["flight_events"]:
                    response_parts.append(f"• {event}")
            
            if local_insights["parameters"]:
                response_parts.append("\n⚙️ Relevant Parameters:")
                for param, value in local_insights["parameters"].items():
                    response_parts.append(f"• {param}: {value}")
            
            if local_insights["issues"]:
                response_parts.append("\n⚠️ Detected Issues:")
                for issue in local_insights["issues"]:
                    response_parts.append(f"• {issue}")
            
            # Add PX4 expert insights
            if px4_insights["technical_explanations"]:
                response_parts.append("\n🔧 PX4 Technical Context:")
                for explanation in px4_insights["technical_explanations"]:
                    response_parts.append(f"• {explanation}")
            
            if px4_insights["recommendations"]:
                response_parts.append("\n💡 Expert Recommendations:")
                for recommendation in px4_insights["recommendations"]:
                    response_parts.append(f"• {recommendation}")
            
            if px4_insights["parameter_effects"]:
                response_parts.append("\n📈 Parameter Effects:")
                for effect in px4_insights["parameter_effects"]:
                    response_parts.append(f"• {effect}")
            
            # Combine all parts
            combined_response = "\n".join(response_parts)
            
            return combined_response
            
        except Exception as e:
            self.logger.error(f"Error combining insights: {e}")
            return "I encountered an error while combining the information."
    
    def format_expert_consultation(self, px4_response: str) -> str:
        """
        Format px4_agent response for user display.
        
        Args:
            px4_response: Raw response from px4_agent
            
        Returns:
            Formatted expert consultation text
        """
        if not px4_response:
            return ""
        
        try:
            # Simple formatting for now
            formatted = f"🔧 PX4 Expert Consultation:\n{px4_response}"
            return formatted
            
        except Exception as e:
            self.logger.error(f"Error formatting expert consultation: {e}")
            return px4_response
    
    def add_source_attribution(self, response: str, sources: List[str]) -> str:
        """
        Add source attribution to response.
        
        Args:
            response: The response text
            sources: List of sources used
            
        Returns:
            Response with source attribution
        """
        if not sources:
            return response
        
        try:
            # Create source attribution
            source_text = "\n\n---\nSources: " + ", ".join(sources)
            return response + source_text
            
        except Exception as e:
            self.logger.error(f"Error adding source attribution: {e}")
            return response
    
    def create_summary_response(self, user_query: str, local_data: str, px4_data: str) -> str:
        """
        Create a summary response combining both data sources.
        
        Args:
            user_query: The user's question
            local_data: Local flight data
            px4_data: PX4 expert data
            
        Returns:
            Summary response
        """
        try:
            summary = f"""
Question: {user_query}

Flight Data Analysis:
{local_data if local_data else "No flight data available"}

PX4 Expert Input:
{px4_data if px4_data else "No expert consultation available"}

This analysis combines your specific flight data with PX4 system expertise to provide comprehensive insights.
"""
            return summary.strip()
            
        except Exception as e:
            self.logger.error(f"Error creating summary response: {e}")
            return "I encountered an error while creating the summary response." 