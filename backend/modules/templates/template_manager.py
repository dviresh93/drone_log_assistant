import logging
from typing import Dict, Optional, Any
from .base_template import BaseTemplate
from .summary_templates import (
    DetailedSummaryTemplate, 
    ConciseSummaryTemplate, 
    QuickSummaryTemplate, 
    BatchSummaryTemplate
)
from .chat_templates import (
    ChatWithContextTemplate,
    ChatWaitingForContextTemplate,
    ChatBasicTemplate,
    ChatWithToolsTemplate,
    ToolSelectionTemplate
)

class TemplateManager:
    """
    Manages all prompt templates in a centralized, modular way.
    Replaces the monolithic PromptBuilder with a more maintainable approach.
    """
    
    def __init__(self):
        """Initialize the template manager with all available templates"""
        import hashlib
        import time
        
        self.logger = logging.getLogger(__name__)
        self._templates: Dict[str, BaseTemplate] = {}
        
        # OPTIMIZATION: Add template rendering cache
        self._render_cache = {}
        self._cache_timestamps = {}
        self._cache_ttl = 300  # 5 minutes for template cache
        
        # Register all templates
        self._register_templates()
        
        self.logger.info(f"TemplateManager initialized with {len(self._templates)} templates")
    
    def _register_templates(self):
        """Register all available templates"""
        # Summary templates
        self._register_template(DetailedSummaryTemplate())
        self._register_template(ConciseSummaryTemplate())
        self._register_template(QuickSummaryTemplate())
        self._register_template(BatchSummaryTemplate())
        
        # Chat templates
        self._register_template(ChatWithContextTemplate())
        self._register_template(ChatWaitingForContextTemplate())
        self._register_template(ChatBasicTemplate())
        self._register_template(ChatWithToolsTemplate())
        self._register_template(ToolSelectionTemplate())
    
    def _register_template(self, template: BaseTemplate):
        """Register a single template"""
        self._templates[template.template_name] = template
        self.logger.debug(f"Registered template: {template.template_name}")
    
    def get_template(self, template_name: str) -> Optional[BaseTemplate]:
        """
        Get a template by name.
        
        Args:
            template_name: Name of the template to retrieve
            
        Returns:
            BaseTemplate: The requested template or None if not found
        """
        template = self._templates.get(template_name)
        if not template:
            self.logger.error(f"Template not found: {template_name}")
        return template
    
    def render_template(self, template_name: str, **kwargs) -> str:
        """
        Render a template with the provided context. Uses caching for performance.
        
        Args:
            template_name: Name of the template to render
            **kwargs: Template context variables
            
        Returns:
            str: The rendered template string or error message
        """
        # OPTIMIZATION: Check cache first
        cache_key = self._generate_cache_key(template_name, **kwargs)
        cached_result = self._get_cached_render(cache_key)
        if cached_result is not None:
            return cached_result
        
        template = self.get_template(template_name)
        if not template:
            return f"Error: Template '{template_name}' not found"
        
        # Render the template
        result = template.safe_render(**kwargs)
        
        # OPTIMIZATION: Store in cache
        self._store_cached_render(cache_key, result)
        
        return result
    
    def _generate_cache_key(self, template_name: str, **kwargs) -> str:
        """Generate a cache key from template name and parameters"""
        import hashlib
        import json
        
        try:
            # Create a stable string representation of the parameters
            param_str = json.dumps(kwargs, sort_keys=True, default=str)
            content = f"{template_name}:{param_str}"
            return hashlib.md5(content.encode()).hexdigest()
        except Exception as e:
            self.logger.warning(f"Error generating cache key: {e}")
            return f"{template_name}_{hash(str(kwargs))}"
    
    def _get_cached_render(self, cache_key: str) -> Optional[str]:
        """Get cached template render if available and not expired"""
        try:
            if cache_key not in self._render_cache:
                return None
            
            import time
            cache_time = self._cache_timestamps.get(cache_key, 0)
            if time.time() - cache_time > self._cache_ttl:
                # Remove expired entry
                del self._render_cache[cache_key]
                del self._cache_timestamps[cache_key]
                return None
            
            self.logger.debug(f"[TEMPLATE CACHE HIT] Using cached render for key: {cache_key[:8]}...")
            return self._render_cache[cache_key]
            
        except Exception as e:
            self.logger.warning(f"Error retrieving cached render: {e}")
            return None
    
    def _store_cached_render(self, cache_key: str, result: str):
        """Store rendered template in cache"""
        try:
            import time
            self._render_cache[cache_key] = result
            self._cache_timestamps[cache_key] = time.time()
            self.logger.debug(f"[TEMPLATE CACHE STORE] Cached render for key: {cache_key[:8]}...")
        except Exception as e:
            self.logger.warning(f"Error storing cached render: {e}")
    
    def get_available_templates(self) -> list:
        """Get list of all available template names"""
        return list(self._templates.keys())
    
    def get_template_info(self, template_name: str) -> Optional[Dict[str, Any]]:
        """
        Get information about a specific template.
        
        Args:
            template_name: Name of the template
            
        Returns:
            dict: Template information or None if not found
        """
        template = self.get_template(template_name)
        return template.get_template_info() if template else None
    
    def get_all_templates_info(self) -> Dict[str, Dict[str, Any]]:
        """Get information about all registered templates"""
        return {
            name: template.get_template_info() 
            for name, template in self._templates.items()
        }
    
    # Convenience methods for common template types
    def render_summary_template(self, report_type: str, log_content: str, is_batch: bool = False) -> str:
        """
        Render a summary template based on report type.
        
        Args:
            report_type: Type of report ("detailed", "concise", "quick")
            log_content: The log content to analyze
            is_batch: Whether this is a batch analysis
            
        Returns:
            str: The rendered template
        """
        if is_batch:
            template_name = "batch_summary"
        else:
            template_map = {
                "detailed": "detailed_summary",
                "concise": "concise_summary", 
                "quick": "quick_summary",
                "summary": "quick_summary"  # Alias
            }
            template_name = template_map.get(report_type, "detailed_summary")
        
        return self.render_template(template_name, log_content=log_content)
    
    def render_chat_template(self, user_message: str, chat_history: str = "", 
                           log_summary: Optional[str] = None, 
                           context_available: bool = True) -> str:
        """
        Render a chat template based on context availability.
        
        Args:
            user_message: The user's message
            chat_history: Previous chat history
            log_summary: AI-generated log summary (if available)
            context_available: Whether full context is available
            
        Returns:
            str: The rendered template
        """
        if not context_available:
            return self.render_template("chat_waiting_context", user_message=user_message)
        elif log_summary:
            return self.render_template("chat_with_context", 
                                      user_message=user_message,
                                      chat_history=chat_history,
                                      log_summary=log_summary)
        else:
            return self.render_template("chat_basic",
                                      user_message=user_message,
                                      chat_history=chat_history)
    
    def validate_template_context(self, template_name: str, **kwargs) -> bool:
        """
        Validate that all required variables are present for a template.
        
        Args:
            template_name: Name of the template
            **kwargs: Template context variables
            
        Returns:
            bool: True if valid, False otherwise
        """
        template = self.get_template(template_name)
        if not template:
            return False
        
        return template.validate_context(**kwargs)
    
    def __str__(self) -> str:
        return f"TemplateManager({len(self._templates)} templates)"
    
    def __repr__(self) -> str:
        return f"<TemplateManager: {list(self._templates.keys())}>" 