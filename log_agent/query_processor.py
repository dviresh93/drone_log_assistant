"""
Query Processing Engine for Flight Data

Main logic for hybrid semantic + schema approach to process user queries
against BaseLogParserModule data.
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional
import json
from datetime import datetime

class HybridQueryProcessor:
    """Main query processing logic using hybrid approach"""
    
    def __init__(self, schema_introspector, semantic_store):
        self.schema_introspector = schema_introspector
        self.semantic_store = semantic_store
        self.confidence_threshold = 0.7
        self.logger = logging.getLogger(__name__)
        
        # Session storage for module instances
        self.session_modules = {}
    
    async def process_query(self, query: str, session_id: str) -> Dict[str, Any]:
        """
        Main query processing pipeline:
        1. Semantic attribute discovery
        2. Schema-based fallback if needed  
        3. Dynamic data extraction
        4. Response synthesis
        
        Args:
            query: User's natural language query
            session_id: Session ID for flight data
            
        Returns:
            {
                "answer": "Response text",
                "overall_confidence": 0.85,
                "reasoning": "Explanation of method used",
                "data_sources": ["hover_ts", "vehicle_motion_ts"],
                "method_used": "semantic_search",
                "knowledge_gaps": ["List of gaps"],
                "suggested_experts": []
            }
        """
        try:
            # Step 1: Semantic search for relevant attributes
            semantic_candidates = self.semantic_store.semantic_search(query, session_id, k=5)
            
            # Step 2: Check if we have good semantic matches
            best_semantic_score = max([c["score"] for c in semantic_candidates]) if semantic_candidates else 0
            
            if best_semantic_score < self.confidence_threshold:
                # Fallback to schema-based selection
                schema_candidates = self._schema_based_selection(query, session_id)
                selected_attributes = schema_candidates
                method_used = "schema_fallback"
            else:
                # Use semantic results
                selected_attributes = [c for c in semantic_candidates if c["score"] > 0.5]
                method_used = "semantic_search"
            
            # Step 3: Extract data from BaseLogParserModule
            module = self._get_module_for_session(session_id)
            if not module:
                return self._create_error_response("No flight data available for this session")
            
            extracted_data = self._extract_relevant_data(module, selected_attributes)
            
            # Step 4: Calculate confidence and generate response
            confidence = self._calculate_dynamic_confidence(extracted_data, query, method_used, best_semantic_score)
            response_text = self._generate_response_text(query, extracted_data, selected_attributes)
            
            return {
                "answer": response_text,
                "overall_confidence": confidence,
                "reasoning": f"Used {method_used} to find {len(selected_attributes)} relevant attributes",
                "data_sources": [attr["attribute"] for attr in selected_attributes],
                "method_used": method_used,
                "knowledge_gaps": self._identify_knowledge_gaps(extracted_data, query),
                "suggested_experts": self._suggest_experts(query, extracted_data),
                "semantic_scores": {attr["attribute"]: attr["score"] for attr in selected_attributes if "score" in attr}
            }
            
        except Exception as e:
            self.logger.error(f"[QUERY_PROCESSOR] Error processing query: {e}")
            return self._create_error_response(f"Error processing query: {str(e)}")
    
    def _schema_based_selection(self, query: str, session_id: str) -> List[Dict[str, Any]]:
        """
        Fallback schema-based attribute selection when semantic search fails
        
        Args:
            query: User query
            session_id: Session ID
            
        Returns:
            List of selected attributes with metadata
        """
        try:
            query_lower = query.lower()
            selected = []
            
            # Get session data to see what's available
            session_data = self.semantic_store.get_session_data(session_id)
            
            # Keyword-based selection
            if any(word in query_lower for word in ["hover", "hovering", "stationary", "still"]):
                if "hover_ts" in session_data:
                    selected.append({
                        "attribute": "hover_ts",
                        "description": "Timestamps when drone was hovering/stationary",
                        "score": 0.8,  # High score for direct match
                        "type": "List[float]",
                        "data_category": "timestamp"
                    })
                if "hover_ts_window" in session_data:
                    selected.append({
                        "attribute": "hover_ts_window",
                        "description": "Time windows of hover periods",
                        "score": 0.7,
                        "type": "List[Tuple[float, float]]",
                        "data_category": "time_range"
                    })
            
            if any(word in query_lower for word in ["motion", "movement", "moving", "travel"]):
                if "vehicle_motion_ts" in session_data:
                    selected.append({
                        "attribute": "vehicle_motion_ts",
                        "description": "Vehicle motion and movement timestamps",
                        "score": 0.8,
                        "type": "List[float]",
                        "data_category": "timestamp"
                    })
                if "movement_ts_window" in session_data:
                    selected.append({
                        "attribute": "movement_ts_window",
                        "description": "Time windows of movement periods",
                        "score": 0.7,
                        "type": "List[Tuple[float, float]]",
                        "data_category": "time_range"
                    })
            
            if any(word in query_lower for word in ["fast forward", "fastforward", "speed", "rapid"]):
                if "fastforward_ts" in session_data:
                    selected.append({
                        "attribute": "fastforward_ts",
                        "description": "Fast forward movement periods",
                        "score": 0.8,
                        "type": "List[float]",
                        "data_category": "timestamp"
                    })
                if "fastforward_ts_window" in session_data:
                    selected.append({
                        "attribute": "fastforward_ts_window",
                        "description": "Time windows of fast forward periods",
                        "score": 0.7,
                        "type": "List[Tuple[float, float]]",
                        "data_category": "time_range"
                    })
            
            if any(word in query_lower for word in ["error", "problem", "issue", "fault", "health", "status"]):
                if "ulg_err" in session_data:
                    selected.append({
                        "attribute": "ulg_err",
                        "description": "ULog processing errors",
                        "score": 0.8,
                        "type": "Dict[str, Any]",
                        "data_category": "error"
                    })
                if "validation_results" in session_data:
                    selected.append({
                        "attribute": "validation_results",
                        "description": "Health check and validation results",
                        "score": 0.8,
                        "type": "Dict[str, Any]",
                        "data_category": "results"
                    })
            
            # If no specific matches, return general flight data
            if not selected:
                for attr_name, attr_data in session_data.items():
                    if attr_data.get("has_data", False):
                        selected.append({
                            "attribute": attr_name,
                            "description": attr_data["description"],
                            "score": 0.5,  # Lower score for general match
                            "type": attr_data["type"],
                            "data_category": attr_data["data_category"]
                        })
            
            return selected
            
        except Exception as e:
            self.logger.error(f"[QUERY_PROCESSOR] Error in schema-based selection: {e}")
            return []
    
    def _extract_relevant_data(self, module, selected_attributes: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Dynamic data extraction using getattr()"""
        extracted = {}
        
        for attr_info in selected_attributes:
            attr_name = attr_info["attribute"]
            if hasattr(module, attr_name):
                attr_value = getattr(module, attr_name)
                extracted[attr_name] = {
                    "value": attr_value,
                    "description": attr_info["description"],
                    "type": type(attr_value).__name__,
                    "count": len(attr_value) if hasattr(attr_value, '__len__') else 1,
                    "data_category": attr_info.get("data_category", "general"),
                    "score": attr_info.get("score", 0.0)
                }
        
        return extracted
    
    def _calculate_dynamic_confidence(self, data: Dict[str, Any], query: str, method_used: str, semantic_score: float = 0.0) -> float:
        """
        Calculate confidence based on:
        - Data availability
        - Semantic match quality  
        - Query complexity
        """
        if not data:
            return 0.1
        
        # Base confidence from method used
        base_confidence = 0.8 if method_used == "semantic_search" else 0.6
        
        # Boost for semantic score if available
        semantic_boost = min(semantic_score * 0.2, 0.2) if semantic_score > 0 else 0
        
        # Boost for data availability
        data_boost = 0.0
        for attr_name, attr_data in data.items():
            if attr_data["count"] > 0:
                data_boost += 0.05  # Small boost per attribute with data
        
        # Cap at 0.95
        total_confidence = base_confidence + semantic_boost + data_boost
        return min(total_confidence, 0.95)
    
    def _generate_response_text(self, query: str, extracted_data: Dict[str, Any], selected_attributes: List[Dict[str, Any]]) -> str:
        """Generate human-readable response text"""
        try:
            if not extracted_data:
                return "I couldn't find any relevant flight data for your query."
            
            response_parts = []
            
            # Generate response based on data types
            for attr_name, attr_data in extracted_data.items():
                value = attr_data["value"]
                description = attr_data["description"]
                count = attr_data["count"]
                
                if isinstance(value, (list, tuple)):
                    if count == 0:
                        response_parts.append(f"No {description.lower()} found.")
                    elif count == 1:
                        response_parts.append(f"Found 1 {description.lower()}: {value[0]}")
                    else:
                        response_parts.append(f"Found {count} {description.lower()}: {value[:3]}{'...' if count > 3 else ''}")
                
                elif isinstance(value, dict):
                    if count == 0:
                        response_parts.append(f"No {description.lower()} available.")
                    else:
                        response_parts.append(f"Found {count} {description.lower()}: {list(value.keys())[:3]}{'...' if count > 3 else ''}")
                
                else:
                    response_parts.append(f"{description}: {value}")
            
            return " ".join(response_parts)
            
        except Exception as e:
            self.logger.error(f"[QUERY_PROCESSOR] Error generating response text: {e}")
            return f"Found relevant data but encountered an error formatting the response: {str(e)}"
    
    def _identify_knowledge_gaps(self, extracted_data: Dict[str, Any], query: str) -> List[str]:
        """Identify knowledge gaps in the response"""
        gaps = []
        
        query_lower = query.lower()
        
        # Check for missing data types
        if any(word in query_lower for word in ["hover", "hovering"]) and "hover_ts" not in extracted_data:
            gaps.append("Hover timestamp data not available")
        
        if any(word in query_lower for word in ["motion", "movement"]) and "vehicle_motion_ts" not in extracted_data:
            gaps.append("Vehicle motion data not available")
        
        if any(word in query_lower for word in ["error", "problem"]) and "ulg_err" not in extracted_data:
            gaps.append("Error data not available")
        
        # Check for empty data
        for attr_name, attr_data in extracted_data.items():
            if attr_data["count"] == 0:
                gaps.append(f"No data available for {attr_data['description']}")
        
        return gaps
    
    def _suggest_experts(self, query: str, extracted_data: Dict[str, Any]) -> List[str]:
        """Suggest other experts that might help"""
        suggestions = []
        query_lower = query.lower()
        
        # Suggest PX4 expert for technical questions
        if any(word in query_lower for word in ["parameter", "setting", "config", "firmware", "px4"]):
            suggestions.append("PX4 Expert")
        
        # Suggest health expert for system questions
        if any(word in query_lower for word in ["health", "status", "diagnostic", "system"]):
            suggestions.append("Health Check Expert")
        
        # Suggest analysis expert for complex patterns
        if any(word in query_lower for word in ["pattern", "behavior", "analysis", "trend"]):
            suggestions.append("Flight Analysis Expert")
        
        return suggestions
    
    def _get_module_for_session(self, session_id: str):
        """Get module instance for session"""
        return self.session_modules.get(session_id)
    
    def store_module_for_session(self, session_id: str, module) -> bool:
        """Store module instance for a session"""
        try:
            self.session_modules[session_id] = module
            self.logger.info(f"[QUERY_PROCESSOR] Stored module for session {session_id}")
            return True
        except Exception as e:
            self.logger.error(f"[QUERY_PROCESSOR] Error storing module for session {session_id}: {e}")
            return False
    
    def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """Create error response"""
        return {
            "answer": f"Error: {error_message}",
            "overall_confidence": 0.0,
            "reasoning": "Query processing failed",
            "data_sources": [],
            "method_used": "error",
            "knowledge_gaps": [error_message],
            "suggested_experts": ["PX4 Expert"]
        } 