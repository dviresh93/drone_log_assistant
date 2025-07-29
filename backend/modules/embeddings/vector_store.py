"""
Vector Store for PX4 Code RAG System
Manages storage and retrieval of code embeddings using ChromaDB
"""

import logging
import os
import time
from typing import List, Dict, Any, Optional, Tuple
import json

# Fallback imports for ChromaDB
try:
    import chromadb
    from chromadb.config import Settings
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    logging.warning("chromadb not available, using mock vector store")

logger = logging.getLogger(__name__)

class MockVectorStore:
    """Mock vector store for testing without ChromaDB dependency"""
    
    def __init__(self):
        self.data = {}
        self.logger = logging.getLogger(__name__)
        self.logger.info("Using mock vector store for testing")
    
    def add_documents(self, collection_name: str, documents: List[Dict[str, Any]]) -> bool:
        """Mock add documents"""
        if collection_name not in self.data:
            self.data[collection_name] = []
        
        self.data[collection_name].extend(documents)
        self.logger.info(f"Mock: Added {len(documents)} documents to {collection_name}")
        return True
    
    def search(self, collection_name: str, query_embedding: List[float], 
               limit: int = 5, filter_dict: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """Mock search"""
        if collection_name not in self.data:
            return []
        
        # Return first N documents as mock results
        documents = self.data[collection_name][:limit]
        
        # Add mock scores
        results = []
        for i, doc in enumerate(documents):
            results.append({
                'id': doc.get('id', f'mock_{i}'),
                'score': 0.9 - (i * 0.1),  # Decreasing mock scores
                'metadata': doc.get('metadata', {}),
                'content': doc.get('content', '')
            })
        
        return results
    
    def get_collection_info(self, collection_name: str) -> Dict[str, Any]:
        """Mock collection info"""
        count = len(self.data.get(collection_name, []))
        return {
            'name': collection_name,
            'count': count,
            'status': 'mock'
        }

class VectorStore:
    """
    Vector store for managing PX4 code embeddings using ChromaDB.
    Provides semantic search capabilities for code snippets.
    """
    
    def __init__(self, host: str = None, port: int = None, persist_directory: str = None):
        """
        Initialize the vector store.
        
        Args:
            host: ChromaDB host (defaults to env CHROMADB_HOST or 'localhost')
            port: ChromaDB port (defaults to env CHROMADB_PORT or 8000)
            persist_directory: Directory for persistent storage
        """
        self.logger = logging.getLogger(__name__)
        
        # Configuration
        self.host = host or os.environ.get('CHROMADB_HOST', 'localhost')
        self.port = int(port or os.environ.get('CHROMADB_PORT', 8000))
        self.persist_directory = persist_directory or os.environ.get('CHROMADB_PERSIST_DIR', '/tmp/chromadb')
        
        # Initialize client with fallback
        self._init_client()
        
        # Collection names
        self.collections = {
            'px4_source': 'px4_source_code',
            'px4_functions': 'px4_functions',
            'px4_classes': 'px4_classes'
        }
        
        # Performance tracking
        self.stats = {
            'searches_performed': 0,
            'documents_added': 0,
            'average_search_time': 0.0
        }
        
        self.logger.info(f"VectorStore initialized with host={self.host}:{self.port}")
    
    def _init_client(self):
        """Initialize ChromaDB client with fallback handling"""
        try:
            if CHROMADB_AVAILABLE:
                # Try HTTP client first (for Docker deployment)
                try:
                    self.client = chromadb.HttpClient(
                        host=self.host,
                        port=self.port,
                        settings=Settings(allow_reset=True)
                    )
                    # Test connection
                    self.client.heartbeat()
                    self.logger.info(f"Connected to ChromaDB server at {self.host}:{self.port}")
                    self.client_type = "http"
                except Exception as e:
                    self.logger.warning(f"Failed to connect to ChromaDB server: {str(e)}")
                    self.logger.info("Falling back to persistent client")
                    
                    # Fallback to persistent client
                    os.makedirs(self.persist_directory, exist_ok=True)
                    self.client = chromadb.PersistentClient(path=self.persist_directory)
                    self.logger.info(f"Using persistent ChromaDB client at {self.persist_directory}")
                    self.client_type = "persistent"
            else:
                self.logger.warning("ChromaDB not available, using mock client")
                self.client = MockVectorStore()
                self.client_type = "mock"
                
        except Exception as e:
            self.logger.error(f"Error initializing ChromaDB client: {str(e)}")
            self.logger.info("Falling back to mock vector store")
            self.client = MockVectorStore()
            self.client_type = "mock"
    
    def create_collection(self, collection_name: str) -> bool:
        """
        Create a collection if it doesn't exist.
        
        Args:
            collection_name: Name of the collection
            
        Returns:
            bool: True if successful
        """
        try:
            if self.client_type == "mock":
                return True
            
            # Check if collection already exists
            try:
                collection = self.client.get_collection(collection_name)
                self.logger.info(f"Collection '{collection_name}' already exists")
                return True
            except Exception:
                # Collection doesn't exist, create it
                collection = self.client.create_collection(
                    name=collection_name,
                    metadata={"description": f"PX4 code embeddings: {collection_name}"}
                )
                self.logger.info(f"Created collection '{collection_name}'")
                return True
                
        except Exception as e:
            self.logger.error(f"Error creating collection {collection_name}: {str(e)}")
            return False
    
    def add_documents(self, collection_name: str, documents: List[Dict[str, Any]]) -> bool:
        """
        Add documents to a collection.
        
        Args:
            collection_name: Name of the collection
            documents: List of documents with 'content', 'metadata', and 'embedding' keys
            
        Returns:
            bool: True if successful
        """
        try:
            if not documents:
                self.logger.warning("No documents provided to add")
                return False
            
            # Handle mock client
            if self.client_type == "mock":
                return self.client.add_documents(collection_name, documents)
            
            # Ensure collection exists
            if not self.create_collection(collection_name):
                return False
            
            collection = self.client.get_collection(collection_name)
            
            # Prepare data for ChromaDB
            ids = []
            embeddings = []
            metadatas = []
            documents_text = []
            
            for i, doc in enumerate(documents):
                # Generate ID if not provided
                doc_id = doc.get('id', f"{collection_name}_{int(time.time())}_{i}")
                ids.append(doc_id)
                
                # Extract embedding
                embedding = doc.get('embedding', [])
                if not embedding:
                    self.logger.warning(f"Document {doc_id} has no embedding, skipping")
                    continue
                embeddings.append(embedding)
                
                # Extract metadata
                metadata = doc.get('metadata', {})
                # ChromaDB requires all metadata values to be strings, ints, floats, or bools
                clean_metadata = self._clean_metadata(metadata)
                metadatas.append(clean_metadata)
                
                # Extract document text
                documents_text.append(doc.get('content', ''))
            
            if not embeddings:
                self.logger.warning("No valid embeddings found in documents")
                return False
            
            # Add to ChromaDB
            collection.add(
                embeddings=embeddings,
                documents=documents_text,
                metadatas=metadatas,
                ids=ids
            )
            
            self.stats['documents_added'] += len(embeddings)
            self.logger.info(f"Added {len(embeddings)} documents to collection '{collection_name}'")
            return True
            
        except Exception as e:
            self.logger.error(f"Error adding documents to {collection_name}: {str(e)}")
            return False
    
    def search(self, collection_name: str, query_embedding: List[float], 
               limit: int = 5, filter_dict: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """
        Search for similar documents using embedding similarity.
        
        Args:
            collection_name: Name of the collection to search
            query_embedding: Query embedding vector
            limit: Maximum number of results to return
            filter_dict: Optional metadata filters
            
        Returns:
            List of search results with 'id', 'score', 'metadata', and 'content'
        """
        start_time = time.time()
        
        try:
            # Handle mock client
            if self.client_type == "mock":
                return self.client.search(collection_name, query_embedding, limit, filter_dict)
            
            # Get collection
            try:
                collection = self.client.get_collection(collection_name)
            except Exception:
                self.logger.warning(f"Collection '{collection_name}' not found")
                return []
            
            # Perform search
            where_filter = self._build_where_filter(filter_dict) if filter_dict else None
            
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=limit,
                where=where_filter
            )
            
            # Format results
            formatted_results = []
            if results and results['ids'] and results['ids'][0]:
                for i in range(len(results['ids'][0])):
                    result = {
                        'id': results['ids'][0][i],
                        'score': 1.0 - results['distances'][0][i],  # Convert distance to similarity
                        'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                        'content': results['documents'][0][i] if results['documents'] else ''
                    }
                    formatted_results.append(result)
            
            # Update statistics
            search_time = time.time() - start_time
            self.stats['searches_performed'] += 1
            self.stats['average_search_time'] = (
                (self.stats['average_search_time'] * (self.stats['searches_performed'] - 1) + search_time) 
                / self.stats['searches_performed']
            )
            
            self.logger.debug(f"Search completed in {search_time:.3f}s, found {len(formatted_results)} results")
            return formatted_results
            
        except Exception as e:
            self.logger.error(f"Error searching collection {collection_name}: {str(e)}")
            return []
    
    def search_by_text(self, collection_name: str, query_text: str, 
                       embedding_service, limit: int = 5, 
                       filter_dict: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """
        Search using text query (generates embedding internally).
        
        Args:
            collection_name: Name of the collection to search
            query_text: Text query to search for
            embedding_service: EmbeddingService instance to generate query embedding
            limit: Maximum number of results to return
            filter_dict: Optional metadata filters
            
        Returns:
            List of search results
        """
        try:
            # Generate query embedding
            query_embedding = embedding_service.generate_embedding(query_text)
            
            # Perform search
            return self.search(collection_name, query_embedding, limit, filter_dict)
            
        except Exception as e:
            self.logger.error(f"Error in text search: {str(e)}")
            return []
    
    def get_collection_info(self, collection_name: str) -> Dict[str, Any]:
        """Get information about a collection"""
        try:
            if self.client_type == "mock":
                return self.client.get_collection_info(collection_name)
            
            collection = self.client.get_collection(collection_name)
            count = collection.count()
            
            return {
                'name': collection_name,
                'count': count,
                'metadata': collection.metadata
            }
            
        except Exception as e:
            self.logger.error(f"Error getting collection info for {collection_name}: {str(e)}")
            return {'error': str(e)}
    
    def list_collections(self) -> List[Dict[str, Any]]:
        """List all collections"""
        try:
            if self.client_type == "mock":
                return [{'name': name, 'count': len(data)} for name, data in self.client.data.items()]
            
            collections = self.client.list_collections()
            return [{'name': col.name, 'metadata': col.metadata} for col in collections]
            
        except Exception as e:
            self.logger.error(f"Error listing collections: {str(e)}")
            return []
    
    def delete_collection(self, collection_name: str) -> bool:
        """Delete a collection"""
        try:
            if self.client_type == "mock":
                if collection_name in self.client.data:
                    del self.client.data[collection_name]
                return True
            
            self.client.delete_collection(collection_name)
            self.logger.info(f"Deleted collection '{collection_name}'")
            return True
            
        except Exception as e:
            self.logger.error(f"Error deleting collection {collection_name}: {str(e)}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get performance statistics"""
        return self.stats.copy()
    
    def _clean_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Clean metadata to ensure ChromaDB compatibility"""
        clean = {}
        
        for key, value in metadata.items():
            # ChromaDB supports: str, int, float, bool
            if isinstance(value, (str, int, float, bool)):
                clean[key] = value
            elif isinstance(value, (list, dict)):
                # Convert complex types to JSON strings
                clean[key] = json.dumps(value)
            else:
                # Convert other types to strings
                clean[key] = str(value)
        
        return clean
    
    def _build_where_filter(self, filter_dict: Dict) -> Dict:
        """Build ChromaDB where filter from simple dict"""
        # For now, support simple equality filters
        # ChromaDB uses {"field": {"$eq": "value"}} format
        where = {}
        
        for key, value in filter_dict.items():
            where[key] = {"$eq": value}
        
        return where