"""
Configuration loader for the application.
Handles loading configuration from YAML files with support for local overrides.
"""

import os
import yaml
from typing import Dict, Any, Optional
from pathlib import Path

class ConfigLoader:
    """Loads configuration from YAML files with local overrides."""
    
    def __init__(self, config_dir: str = "config"):
        """
        Initialize the configuration loader.
        
        Args:
            config_dir: Directory containing configuration files
        """
        self.config_dir = Path(config_dir)
        self.config = {}
        self._load_config()
    
    def _load_config(self):
        """Load configuration from template and local files."""
        # Load template configuration
        template_config = self._load_yaml_file("app_config.yaml")
        if template_config:
            self.config.update(template_config)
        
        # Load local configuration (overrides template)
        local_config = self._load_yaml_file("app_config_local.yaml")
        if local_config:
            self._deep_merge(self.config, local_config)
        
        # Load environment variables (highest priority)
        self._load_environment_variables()
    
    def _load_yaml_file(self, filename: str) -> Optional[Dict[str, Any]]:
        """Load a YAML configuration file."""
        file_path = self.config_dir / filename
        if file_path.exists():
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    return yaml.safe_load(f)
            except Exception as e:
                print(f"Warning: Could not load {filename}: {e}")
        return None
    
    def _deep_merge(self, base: Dict[str, Any], override: Dict[str, Any]):
        """Deep merge two dictionaries."""
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value
    
    def _load_environment_variables(self):
        """Load configuration from environment variables."""
        # LLM Provider
        if os.getenv("LLM_PROVIDER"):
            self.config["llm"]["provider"] = os.getenv("LLM_PROVIDER")
        
        # OpenAI Configuration
        if os.getenv("OPENAI_API_KEY"):
            self.config["security"]["openai_api_key"] = os.getenv("OPENAI_API_KEY")
        if os.getenv("OPENAI_MODEL"):
            self.config["llm"]["openai"]["model"] = os.getenv("OPENAI_MODEL")
        
        # Ollama Configuration
        if os.getenv("OLLAMA_BASE_URL"):
            self.config["llm"]["ollama"]["base_url"] = os.getenv("OLLAMA_BASE_URL")
        if os.getenv("OLLAMA_MODEL"):
            self.config["llm"]["ollama"]["model"] = os.getenv("OLLAMA_MODEL")
        if os.getenv("OLLAMA_NUM_CTX"):
            self.config["llm"]["ollama"]["num_ctx"] = int(os.getenv("OLLAMA_NUM_CTX"))
        if os.getenv("OLLAMA_NUM_THREAD"):
            self.config["llm"]["ollama"]["num_thread"] = int(os.getenv("OLLAMA_NUM_THREAD"))
        if os.getenv("OLLAMA_NUM_GPU"):
            self.config["llm"]["ollama"]["num_gpu"] = int(os.getenv("OLLAMA_NUM_GPU"))
        
        # MCP Configuration
        if os.getenv("PX4_AGENT_URL"):
            self.config["mcp"]["px4_agent_url"] = os.getenv("PX4_AGENT_URL")
        if os.getenv("MCP_RETRY_ATTEMPTS"):
            self.config["mcp"]["retry_attempts"] = int(os.getenv("MCP_RETRY_ATTEMPTS"))
        
        # Database Configuration
        if os.getenv("CHROMADB_HOST"):
            self.config["database"]["chromadb_host"] = os.getenv("CHROMADB_HOST")
        if os.getenv("CHROMADB_PORT"):
            self.config["database"]["chromadb_port"] = int(os.getenv("CHROMADB_PORT"))
        
        # Logging Configuration
        if os.getenv("LOGGING_LEVEL"):
            self.config["logging"]["level"] = os.getenv("LOGGING_LEVEL")
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """
        Get a configuration value using dot notation.
        
        Args:
            key_path: Configuration key path (e.g., "llm.provider")
            default: Default value if key not found
            
        Returns:
            Configuration value
        """
        keys = key_path.split('.')
        value = self.config
        
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        
        return value
    
    def get_llm_config(self) -> Dict[str, Any]:
        """Get LLM configuration."""
        return self.config.get("llm", {})
    
    def get_mcp_config(self) -> Dict[str, Any]:
        """Get MCP configuration."""
        return self.config.get("mcp", {})
    
    def get_database_config(self) -> Dict[str, Any]:
        """Get database configuration."""
        return self.config.get("database", {})
    
    def get_logging_config(self) -> Dict[str, Any]:
        """Get logging configuration."""
        return self.config.get("logging", {})
    
    def get_security_config(self) -> Dict[str, Any]:
        """Get security configuration."""
        return self.config.get("security", {})
    
    def get_performance_config(self) -> Dict[str, Any]:
        """Get performance configuration."""
        return self.config.get("performance", {})
    
    def get_response_synthesis_config(self) -> Dict[str, Any]:
        """Get response synthesis configuration."""
        return self.config.get("response_synthesis", {})
    
    def is_openai_configured(self) -> bool:
        """Check if OpenAI is properly configured."""
        api_key = self.get("security.openai_api_key")
        return bool(api_key and api_key.strip())
    
    def is_ollama_configured(self) -> bool:
        """Check if Ollama is properly configured."""
        base_url = self.get("llm.ollama.base_url")
        model = self.get("llm.ollama.model")
        return bool(base_url and model)
    
    def get_llm_provider(self) -> str:
        """Get the configured LLM provider."""
        return self.get("llm.provider", "ollama")
    
    def print_config_summary(self):
        """Print a summary of the current configuration."""
        print("🔧 Configuration Summary:")
        print(f"  LLM Provider: {self.get_llm_provider()}")
        print(f"  OpenAI Configured: {self.is_openai_configured()}")
        print(f"  Ollama Configured: {self.is_ollama_configured()}")
        print(f"  MCP Server URL: {self.get('mcp.px4_agent_url')}")
        print(f"  Logging Level: {self.get('logging.level')}")
        print(f"  Database Host: {self.get('database.chromadb_host')}")

# Global configuration instance
config = ConfigLoader() 