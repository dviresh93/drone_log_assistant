"""
Embedding Service for generating semantic embeddings of code and text
Uses sentence-transformers for creating vector representations
"""

import logging
import os
import time
from typing import List, Dict, Any, Optional
import numpy as np

# Fallback imports with error handling
try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    logging.warning("sentence-transformers not available, using mock embeddings")

logger = logging.getLogger(__name__)

class MockEmbeddingModel:
    """Mock embedding model for testing without dependencies"""
    def __init__(self, *args, **kwargs):
        self.embedding_dim = 384  # Match all-MiniLM-L6-v2 dimensions
        logger.info("Using mock embedding model for testing")
    
    def encode(self, texts, **kwargs):
        """Generate mock embeddings"""
        if isinstance(texts, str):
            texts = [texts]
        
        # Generate deterministic but varied embeddings based on text hash
        embeddings = []
        for text in texts:
            # Create a simple hash-based embedding
            text_hash = hash(text) % 10000
            embedding = np.random.RandomState(text_hash).random(self.embedding_dim)
            # Normalize to unit vector
            embedding = embedding / np.linalg.norm(embedding)
            embeddings.append(embedding)
        
        return np.array(embeddings)

class EmbeddingService:
    """
    Service for generating embeddings using sentence-transformers.
    Provides semantic embeddings for code search and similarity matching.
    """
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize the embedding service.
        
        Args:
            model_name: Name of the sentence-transformer model to use
        """
        self.model_name = model_name
        self.logger = logging.getLogger(__name__)
        
        # Initialize model with fallback
        self._init_model()
        
        # Performance tracking
        self._embedding_cache = {}
        self._cache_hits = 0
        self._cache_misses = 0
        
        self.logger.info(f"EmbeddingService initialized with model: {model_name}")
    
    def _init_model(self):
        """Initialize the embedding model with fallback handling"""
        try:
            if SENTENCE_TRANSFORMERS_AVAILABLE:
                self.logger.info(f"Loading sentence-transformer model: {self.model_name}")
                self.model = SentenceTransformer(self.model_name)
                self.embedding_dim = self.model.get_sentence_embedding_dimension()
                self.logger.info(f"Model loaded successfully, embedding dimension: {self.embedding_dim}")
            else:
                self.logger.warning("sentence-transformers not available, using mock model")
                self.model = MockEmbeddingModel()
                self.embedding_dim = self.model.embedding_dim
        except Exception as e:
            self.logger.error(f"Error loading embedding model: {str(e)}")
            self.logger.info("Falling back to mock embedding model")
            self.model = MockEmbeddingModel()
            self.embedding_dim = self.model.embedding_dim
    
    def generate_embedding(self, text: str, use_cache: bool = True) -> List[float]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text to embed
            use_cache: Whether to use caching
            
        Returns:
            List of float values representing the embedding
        """
        if not text or not text.strip():
            # Return zero vector for empty text
            return [0.0] * self.embedding_dim
        
        text = text.strip()
        
        # Check cache first
        if use_cache and text in self._embedding_cache:
            self._cache_hits += 1
            return self._embedding_cache[text]
        
        try:
            # Generate embedding
            start_time = time.time()
            embedding = self.model.encode([text])[0]
            generation_time = time.time() - start_time
            
            # Convert to list and cache
            embedding_list = embedding.tolist()
            if use_cache:
                self._embedding_cache[text] = embedding_list
                self._cache_misses += 1
            
            self.logger.debug(f"Generated embedding in {generation_time:.3f}s for text: {text[:50]}...")
            return embedding_list
            
        except Exception as e:
            self.logger.error(f"Error generating embedding: {str(e)}")
            # Return zero vector as fallback
            return [0.0] * self.embedding_dim
    
    def generate_embeddings_batch(self, texts: List[str], batch_size: int = 32, 
                                use_cache: bool = True) -> List[List[float]]:
        """
        Generate embeddings for multiple texts efficiently.
        
        Args:
            texts: List of texts to embed
            batch_size: Batch size for processing
            use_cache: Whether to use caching
            
        Returns:
            List of embeddings (each embedding is a list of floats)
        """
        if not texts:
            return []
        
        embeddings = []
        texts_to_process = []
        indices_to_process = []
        
        # Check cache and prepare batch
        for i, text in enumerate(texts):
            if not text or not text.strip():
                embeddings.append([0.0] * self.embedding_dim)
                continue
                
            text = text.strip()
            if use_cache and text in self._embedding_cache:
                embeddings.append(self._embedding_cache[text])
                self._cache_hits += 1
            else:
                embeddings.append(None)  # Placeholder
                texts_to_process.append(text)
                indices_to_process.append(i)
        
        # Process uncached texts in batches
        if texts_to_process:
            try:
                start_time = time.time()
                
                # Process in batches
                for batch_start in range(0, len(texts_to_process), batch_size):
                    batch_end = min(batch_start + batch_size, len(texts_to_process))
                    batch_texts = texts_to_process[batch_start:batch_end]
                    batch_indices = indices_to_process[batch_start:batch_end]
                    
                    # Generate embeddings for batch
                    batch_embeddings = self.model.encode(batch_texts)
                    
                    # Store results
                    for j, embedding in enumerate(batch_embeddings):
                        embedding_list = embedding.tolist()
                        original_index = batch_indices[j]
                        embeddings[original_index] = embedding_list
                        
                        # Cache result
                        if use_cache:
                            text = batch_texts[j]
                            self._embedding_cache[text] = embedding_list
                            self._cache_misses += 1
                
                processing_time = time.time() - start_time
                self.logger.info(f"Generated {len(texts_to_process)} embeddings in {processing_time:.3f}s")
                
            except Exception as e:
                self.logger.error(f"Error in batch embedding generation: {str(e)}")
                # Fill remaining placeholders with zero vectors
                for i, embedding in enumerate(embeddings):
                    if embedding is None:
                        embeddings[i] = [0.0] * self.embedding_dim
        
        return embeddings
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get caching statistics"""
        total_requests = self._cache_hits + self._cache_misses
        hit_rate = self._cache_hits / total_requests if total_requests > 0 else 0
        
        return {
            'cache_size': len(self._embedding_cache),
            'cache_hits': self._cache_hits,
            'cache_misses': self._cache_misses,
            'hit_rate': hit_rate,
            'total_requests': total_requests
        }
    
    def clear_cache(self):
        """Clear the embedding cache"""
        self._embedding_cache.clear()
        self._cache_hits = 0
        self._cache_misses = 0
        self.logger.info("Embedding cache cleared")
    
    def preprocess_code_text(self, code: str, include_comments: bool = True) -> str:
        """
        Preprocess code text for better embedding quality.
        
        Args:
            code: Raw code text
            include_comments: Whether to include comments in the embedding
            
        Returns:
            Preprocessed text suitable for embedding
        """
        if not code:
            return ""
        
        lines = code.split('\n')
        processed_lines = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Skip certain patterns if requested
            if not include_comments:
                # Skip comment-only lines (basic detection)
                if line.startswith('//') or line.startswith('#') or line.startswith('/*'):
                    continue
            
            processed_lines.append(line)
        
        # Join with spaces for better sentence-transformer processing
        processed_text = ' '.join(processed_lines)
        
        # Limit length to prevent issues with model context window
        max_length = 500
        if len(processed_text) > max_length:
            processed_text = processed_text[:max_length] + "..."
        
        return processed_text
    
    def embed_code_chunk(self, code_chunk: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate embedding for a code chunk with metadata.
        
        Args:
            code_chunk: Dictionary containing code and metadata
            
        Returns:
            Code chunk with added embedding
        """
        try:
            # Extract code content
            code_content = code_chunk.get('content', '')
            function_name = code_chunk.get('function_name', '')
            
            # Create enhanced text for embedding
            embedding_text = self.preprocess_code_text(code_content)
            
            # Add function name for context if available
            if function_name:
                embedding_text = f"Function {function_name}: {embedding_text}"
            
            # Generate embedding
            embedding = self.generate_embedding(embedding_text)
            
            # Add embedding to chunk
            result = code_chunk.copy()
            result['embedding'] = embedding
            result['embedding_text'] = embedding_text  # Store for debugging
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error embedding code chunk: {str(e)}")
            # Return chunk with zero embedding
            result = code_chunk.copy()
            result['embedding'] = [0.0] * self.embedding_dim
            result['embedding_text'] = ""
            return result