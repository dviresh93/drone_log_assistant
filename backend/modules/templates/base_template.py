from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import logging

class BaseTemplate(ABC):
    """
    Base class for all prompt templates.
    Provides a common interface for template rendering and validation.
    """
    
    def __init__(self, template_name: str):
        """
        Initialize the base template.
        
        Args:
            template_name: Name identifier for this template
        """
        self.template_name = template_name
        self.logger = logging.getLogger(f"{__name__}.{template_name}")
        
    @abstractmethod
    def render(self, **kwargs) -> str:
        """
        Render the template with the provided context.
        
        Args:
            **kwargs: Template context variables
            
        Returns:
            str: The rendered template string
        """
        pass
    
    @abstractmethod
    def get_required_variables(self) -> list:
        """
        Get the list of required variables for this template.
        
        Returns:
            list: List of required variable names
        """
        pass
    
    def validate_context(self, **kwargs) -> bool:
        """
        Validate that all required variables are present in the context.
        
        Args:
            **kwargs: Template context variables
            
        Returns:
            bool: True if all required variables are present, False otherwise
        """
        required_vars = self.get_required_variables()
        missing_vars = [var for var in required_vars if var not in kwargs]
        
        if missing_vars:
            self.logger.error(f"Missing required variables for template {self.template_name}: {missing_vars}")
            return False
        
        return True
    
    def safe_render(self, **kwargs) -> str:
        """
        Safely render the template with validation.
        
        Args:
            **kwargs: Template context variables
            
        Returns:
            str: The rendered template string or error message
        """
        try:
            if not self.validate_context(**kwargs):
                return f"Error: Missing required variables for template {self.template_name}"
            
            return self.render(**kwargs)
            
        except Exception as e:
            self.logger.error(f"Error rendering template {self.template_name}: {str(e)}", exc_info=True)
            return f"Error rendering template {self.template_name}: {str(e)}"
    
    def get_template_info(self) -> Dict[str, Any]:
        """
        Get information about this template.
        
        Returns:
            dict: Template information including name and required variables
        """
        return {
            "name": self.template_name,
            "required_variables": self.get_required_variables(),
            "class": self.__class__.__name__
        }
    
    def __str__(self) -> str:
        return f"{self.__class__.__name__}({self.template_name})"
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}: {self.template_name}>" 