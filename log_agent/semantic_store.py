"""
Semantic Store Module for Flight Data

Stores and searches BaseLogParserModule attributes using vector embeddings
for intelligent query matching.
"""

import numpy as np
from typing import Dict, List, Tuple, Any, Optional
import logging
import json
from sentence_transformers import SentenceTransformer

class FlightDataSemanticStore:
    """Stores and searches BaseLogParserModule attributes semantically"""
    
    def __init__(self, schema_introspector=None):
        self.logger = logging.getLogger(__name__)
        
        # Initialize embedding model (use lightweight model for performance)
        try:
            self.model = SentenceTransformer('all-MiniLM-L6-v2')
            self.logger.info("[SEMANTIC_STORE] Loaded sentence transformer model")
        except Exception as e:
            self.logger.error(f"[SEMANTIC_STORE] Failed to load embedding model: {e}")
            self.model = None
        
        # Store for session data: session_id -> {attr_name: {data, embedding}}
        self.attribute_store = {}
        
        # Schema introspector for attribute descriptions
        self.schema_introspector = schema_introspector
        
        # Cache for embeddings to avoid recomputation
        self.embedding_cache = {}
    
    def embed_module_attributes(self, module, session_id: str) -> bool:
        """
        Embed all module attributes for semantic search
        
        Args:
            module: BaseLogParserModule instance
            session_id: Unique session identifier
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if not self.model:
                self.logger.error("[SEMANTIC_STORE] No embedding model available")
                return False
            
            if not self.schema_introspector:
                self.logger.error("[SEMANTIC_STORE] No schema introspector available")
                return False
            
            # Get schema for this module
            schema = self.schema_introspector.build_complete_schema(module)
            
            session_data = {}
            
            for attr_name, attr_info in schema.items():
                if hasattr(module, attr_name):
                    attr_value = getattr(module, attr_name)
                    
                    # Create searchable text
                    search_text = self._create_searchable_text(attr_name, attr_info, attr_value)
                    
                    # Generate embedding
                    embedding = self._get_embedding(search_text)
                    
                    if embedding is not None:
                        # Store with metadata
                        session_data[attr_name] = {
                            "embedding": embedding,
                            "description": attr_info['description'],
                            "type": attr_info['type'],
                            "data_category": attr_info['data_category'],
                            "data_count": len(attr_value) if hasattr(attr_value, '__len__') else 1,
                            "sample_data": self._get_sample_data(attr_value),
                            "has_data": self._has_meaningful_data(attr_value),
                            "search_text": search_text
                        }
            
            self.attribute_store[session_id] = session_data
            self.logger.info(f"[SEMANTIC_STORE] Embedded {len(session_data)} attributes for session {session_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"[SEMANTIC_STORE] Failed to embed module attributes: {e}")
            return False
    
    def _create_searchable_text(self, attr_name: str, attr_info: Dict, attr_value: Any) -> str:
        """
        Create searchable text for an attribute
        
        Args:
            attr_name: Attribute name
            attr_info: Attribute metadata
            attr_value: Actual attribute value
            
        Returns:
            Searchable text string
        """
        # Start with description and name
        search_parts = [
            attr_info['description'],
            attr_name,
            attr_info['type']
        ]
        
        # Add category information
        if attr_info.get('data_category'):
            search_parts.append(attr_info['data_category'])
        
        # Add sample data if available
        sample_data = self._get_sample_data(attr_value)
        if sample_data:
            search_parts.append(str(sample_data))
        
        # Add common synonyms and related terms
        synonyms = self._get_attribute_synonyms(attr_name)
        search_parts.extend(synonyms)
        
        return " ".join(search_parts)
    
    def _get_attribute_synonyms(self, attr_name: str) -> List[str]:
        """Get synonyms and related terms for an attribute"""
        synonym_map = {
            "hover_ts": ["hover", "hovering", "stationary", "still", "stop", "halt"],
            "vehicle_motion_ts": ["motion", "movement", "moving", "travel", "flight"],
            "fastforward_ts": ["fast forward", "fastforward", "speed", "rapid", "quick"],
            "hover_ts_window": ["hover window", "hover period", "hover time", "hover duration"],
            "movement_ts_window": ["movement window", "motion period", "travel time"],
            "fastforward_ts_window": ["fast forward window", "speed period", "rapid time"],
            "vehicle_not_landed_indexes": ["not landed", "in flight", "airborne", "flying"],
            "ulog_filename": ["filename", "file", "log file", "ulog"],
            "validation_results": ["validation", "health", "status", "check", "test"],
            "ulg_err": ["error", "errors", "problem", "issue", "fault"]
        }
        
        return synonym_map.get(attr_name, [])
    
    def _get_embedding(self, text: str) -> Optional[np.ndarray]:
        """Get embedding for text, using cache if available"""
        if not self.model:
            return None
        
        # Check cache first
        if text in self.embedding_cache:
            return self.embedding_cache[text]
        
        try:
            embedding = self.model.encode(text)
            # Cache the embedding
            self.embedding_cache[text] = embedding
            return embedding
        except Exception as e:
            self.logger.error(f"[SEMANTIC_STORE] Failed to generate embedding: {e}")
            return None
    
    def _get_sample_data(self, value: Any, max_items: int = 3) -> Any:
        """Get sample data from attribute value"""
        if value is None:
            return None
        
        if isinstance(value, (list, tuple)):
            return value[:max_items] if len(value) > max_items else value
        
        if isinstance(value, dict):
            # Return first few key-value pairs
            items = list(value.items())[:max_items]
            return dict(items)
        
        return value
    
    def _has_meaningful_data(self, value: Any) -> bool:
        """Check if value has meaningful data"""
        if value is None:
            return False
        
        if isinstance(value, (list, tuple)):
            return len(value) > 0
        
        if isinstance(value, dict):
            return len(value) > 0
        
        if isinstance(value, str):
            return len(value.strip()) > 0
        
        return True
    
    def semantic_search(self, query: str, session_id: str, k: int = 5) -> List[Dict[str, Any]]:
        """
        Find most relevant attributes for query
        
        Args:
            query: User's natural language query
            session_id: Session ID to search in
            k: Number of top results to return
            
        Returns:
            [
                {
                    "attribute": "hover_ts",
                    "score": 0.85,
                    "description": "Timestamps when drone was hovering",
                    "metadata": {...}
                },
                ...
            ]
        """
        try:
            if not self.model:
                self.logger.error("[SEMANTIC_STORE] No embedding model available for search")
                return []
            
            if session_id not in self.attribute_store:
                self.logger.warning(f"[SEMANTIC_STORE] No data found for session {session_id}")
                return []
            
            # Embed the query
            query_embedding = self._get_embedding(query)
            if query_embedding is None:
                return []
            
            # Calculate similarities
            results = []
            for attr_name, attr_data in self.attribute_store[session_id].items():
                if 'embedding' not in attr_data:
                    continue
                
                # Calculate cosine similarity
                similarity = self._cosine_similarity(query_embedding, attr_data["embedding"])
                
                results.append({
                    "attribute": attr_name,
                    "score": float(similarity),
                    "description": attr_data["description"],
                    "type": attr_data["type"],
                    "data_category": attr_data["data_category"],
                    "data_count": attr_data["data_count"],
                    "has_data": attr_data["has_data"],
                    "sample_data": attr_data["sample_data"],
                    "metadata": attr_data
                })
            
            # Sort by score and return top k
            results.sort(key=lambda x: x["score"], reverse=True)
            return results[:k]
            
        except Exception as e:
            self.logger.error(f"[SEMANTIC_STORE] Error in semantic search: {e}")
            return []
    
    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Calculate cosine similarity between two vectors"""
        try:
            # Normalize vectors
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            # Calculate cosine similarity
            similarity = np.dot(vec1, vec2) / (norm1 * norm2)
            return max(0.0, min(1.0, similarity))  # Clamp to [0, 1]
            
        except Exception as e:
            self.logger.error(f"[SEMANTIC_STORE] Error calculating cosine similarity: {e}")
            return 0.0
    
    def get_session_data(self, session_id: str) -> Dict[str, Any]:
        """Get all data for a session"""
        return self.attribute_store.get(session_id, {})
    
    def has_session(self, session_id: str) -> bool:
        """Check if session exists"""
        return session_id in self.attribute_store
    
    def remove_session(self, session_id: str) -> bool:
        """Remove session data"""
        try:
            if session_id in self.attribute_store:
                del self.attribute_store[session_id]
                self.logger.info(f"[SEMANTIC_STORE] Removed session {session_id}")
                return True
            return False
        except Exception as e:
            self.logger.error(f"[SEMANTIC_STORE] Error removing session {session_id}: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the semantic store"""
        total_sessions = len(self.attribute_store)
        total_attributes = sum(len(data) for data in self.attribute_store.values())
        cache_size = len(self.embedding_cache)
        
        return {
            "total_sessions": total_sessions,
            "total_attributes": total_attributes,
            "embedding_cache_size": cache_size,
            "model_loaded": self.model is not None
        } 