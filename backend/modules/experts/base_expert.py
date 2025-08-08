"""
Base expert interface for the expert orchestration system.

All experts must inherit from this base class and implement the required methods.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any
import asyncio


class BaseExpert(ABC):
    """Base class that all experts must inherit from"""
    
    @abstractmethod
    def get_capabilities(self) -> Dict[str, Any]:
        """
        Return expert's name, description, and what it handles.
        
        Returns:
            Dict containing:
                - name: Expert's display name
                - description: What this expert does
                - query_types: List of query types this expert handles
                - keywords: List of keywords that indicate this expert should be used
        """
        pass
    
    @abstractmethod 
    def is_available(self) -> bool:
        """
        Check if this expert is ready to answer questions.
        
        Returns:
            True if expert is available and ready to consult
        """
        pass
    
    @abstractmethod
    async def consult(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Answer a question using this expert's knowledge.
        
        Args:
            query: The user's question
            context: Additional context (flight data, parameters, etc.)
            
        Returns:
            Dict containing:
                - success: Whether consultation was successful
                - data: Expert's response data
                - response: Human-readable response text
                - error: Error message if consultation failed
                - user_message: User-friendly error message
                - error_type: Type of error for handling
                - debug_info: Additional debug information
        """
        pass
    
    def get_timeout(self) -> int:
        """
        How long to wait for this expert (default 30 seconds).
        
        Returns:
            Timeout in seconds
        """
        return 30
    
    def get_priority(self) -> int:
        """
        Expert priority for selection (lower number = higher priority).
        
        Returns:
            Priority level (default 1)
        """
        return 1
    
    def can_handle_query(self, query: str) -> bool:
        """
        Check if this expert can handle the given query.
        
        Args:
            query: The user's query
            
        Returns:
            True if this expert should handle this query
        """
        capabilities = self.get_capabilities()
        keywords = capabilities.get('keywords', [])
        query_lower = query.lower()
        
        # Check if any keywords match the query
        return any(keyword.lower() in query_lower for keyword in keywords) 