"""
Configuration Manager for Confidence-Based Expert System

This module provides centralized configuration management to eliminate hardcoded
values throughout the confidence-based expert system.
"""

import os
import yaml
import logging
from typing import Dict, Any, List, Optional
from pathlib import Path
from dataclasses import dataclass


@dataclass
class ConfidenceThresholds:
    """Confidence threshold configuration"""
    direct_response: float
    high_min: float
    high_max: float
    medium_min: float
    medium_max: float
    low_min: float
    low_max: float
    legacy_default: float


@dataclass
class ExpertTimeouts:
    """Expert timeout configuration"""
    default: int
    px4_expert: int
    log_expert: int
    multi_expert_consultation: int


@dataclass
class MultiExpertSettings:
    """Multi-expert system configuration"""
    max_parallel_experts: int
    synthesis_timeout: int


@dataclass
class PerformanceSettings:
    """Performance configuration"""
    chunk_size: int
    chunk_delay_ms: int
    context_ttl_seconds: int
    max_retries: int
    retry_delay_seconds: int


class ConfidenceConfig:
    """
    Configuration manager for confidence-based expert system.
    
    Loads configuration from YAML files and provides typed access to settings.
    Eliminates hardcoded values throughout the system.
    """
    
    def __init__(self, config_file: Optional[str] = None):
        """
        Initialize configuration manager.
        
        Args:
            config_file: Path to configuration file. If None, uses default location.
        """
        self.logger = logging.getLogger(__name__)
        
        # Determine config file path
        if config_file is None:
            config_dir = Path(__file__).parent
            config_file = config_dir / "confidence_system.yaml"
        
        self.config_file = Path(config_file)
        self._config = {}
        
        # Load configuration
        self._load_config()
        
        # Create typed configuration objects
        self.confidence = self._create_confidence_thresholds()
        self.timeouts = self._create_expert_timeouts()
        self.multi_expert = self._create_multi_expert_settings()
        self.performance = self._create_performance_settings()
        
        self.logger.info(f"[CONFIDENCE_CONFIG] Loaded configuration from {self.config_file}")
    
    def _load_config(self):
        """Load configuration from YAML file."""
        try:
            if not self.config_file.exists():
                raise FileNotFoundError(f"Configuration file not found: {self.config_file}")
            
            with open(self.config_file, 'r') as f:
                self._config = yaml.safe_load(f)
            
            self.logger.info(f"[CONFIDENCE_CONFIG] Successfully loaded configuration")
            
        except Exception as e:
            self.logger.error(f"[CONFIDENCE_CONFIG] Error loading configuration: {e}")
            raise RuntimeError(
                f"CRITICAL: Failed to load confidence system configuration from {self.config_file}. "
                f"Error: {e}. No fallback configuration allowed - fix configuration file first."
            )
    
    def _create_confidence_thresholds(self) -> ConfidenceThresholds:
        """Create confidence thresholds configuration."""
        confidence_config = self._config.get('confidence', {})
        
        return ConfidenceThresholds(
            direct_response=confidence_config.get('direct_response_threshold', 0.75),
            high_min=confidence_config.get('high_confidence_min', 0.75),
            high_max=confidence_config.get('high_confidence_max', 1.0),
            medium_min=confidence_config.get('medium_confidence_min', 0.5),
            medium_max=confidence_config.get('medium_confidence_max', 0.74),
            low_min=confidence_config.get('low_confidence_min', 0.0),
            low_max=confidence_config.get('low_confidence_max', 0.49),
            legacy_default=confidence_config.get('legacy_expert_default', 0.7)
        )
    
    def _create_expert_timeouts(self) -> ExpertTimeouts:
        """Create expert timeouts configuration."""
        timeout_config = self._config.get('experts', {}).get('timeout', {})
        
        return ExpertTimeouts(
            default=timeout_config.get('default', 30),
            px4_expert=timeout_config.get('px4_expert', 30),
            log_expert=timeout_config.get('log_expert', 30),
            multi_expert_consultation=timeout_config.get('multi_expert_consultation', 60)
        )
    
    def _create_multi_expert_settings(self) -> MultiExpertSettings:
        """Create multi-expert settings configuration."""
        multi_expert_config = self._config.get('experts', {}).get('multi_expert', {})
        
        return MultiExpertSettings(
            max_parallel_experts=multi_expert_config.get('max_parallel_experts', 3),
            synthesis_timeout=multi_expert_config.get('synthesis_timeout', 60)
        )
    
    def _create_performance_settings(self) -> PerformanceSettings:
        """Create performance settings configuration."""
        perf_config = self._config.get('performance', {})
        streaming_config = perf_config.get('streaming', {})
        retry_config = perf_config.get('retry', {})
        cache_config = perf_config.get('cache', {})
        
        return PerformanceSettings(
            chunk_size=streaming_config.get('chunk_size', 100),
            chunk_delay_ms=streaming_config.get('chunk_delay_ms', 10),
            context_ttl_seconds=cache_config.get('context_ttl_seconds', 1800),
            max_retries=retry_config.get('max_retries', 3),
            retry_delay_seconds=retry_config.get('retry_delay_seconds', 1)
        )
    
    def get_available_expert_types(self) -> List[str]:
        """Get list of available expert types."""
        return self._config.get('experts', {}).get('available_types', [
            "PX4 Expert", "Log Expert", "Flight Analysis Expert", 
            "Health Check Expert", "Parameter Expert"
        ])
    
    def get_expert_priority(self, expert_name: str) -> int:
        """Get priority for specific expert."""
        priority_config = self._config.get('experts', {}).get('priority', {})
        expert_key = expert_name.lower().replace(' ', '_')
        return priority_config.get(expert_key, 3)  # Default to medium priority
    
    def get_confidence_prompt_guidelines(self) -> str:
        """Get confidence assessment prompt guidelines."""
        prompts = self._config.get('prompts', {})
        confidence_prompts = prompts.get('confidence_assessment', {})
        guidelines = confidence_prompts.get('guidelines')
        
        if not guidelines:
            raise RuntimeError(
                "CRITICAL: Missing 'prompts.confidence_assessment.guidelines' in configuration. "
                "This is required for proper confidence assessment. No fallback allowed."
            )
        
        return guidelines
    
    def get_confidence_format_instructions(self) -> str:
        """Get confidence response format instructions."""
        prompts = self._config.get('prompts', {})
        confidence_prompts = prompts.get('confidence_assessment', {})
        format_instructions = confidence_prompts.get('format_instructions')
        
        if not format_instructions:
            raise RuntimeError(
                "CRITICAL: Missing 'prompts.confidence_assessment.format_instructions' in configuration. "
                "This is required for proper confidence assessment. No fallback allowed."
            )
        
        return format_instructions
    
    def is_production_mode(self) -> bool:
        """Check if running in production mode."""
        return os.getenv('ENVIRONMENT', 'development').lower() == 'production'
    
    def get_fallback_enabled(self) -> bool:
        """Check if fallback to legacy system is enabled."""
        production_config = self._config.get('production', {})
        error_handling = production_config.get('error_handling', {})
        return error_handling.get('fallback_to_legacy', True)
    
    def get_monitoring_settings(self) -> Dict[str, bool]:
        """Get monitoring settings."""
        production_config = self._config.get('production', {})
        monitoring = production_config.get('monitoring', {})
        
        return {
            'log_confidence_scores': monitoring.get('log_confidence_scores', True),
            'log_expert_usage': monitoring.get('log_expert_usage', True),
            'log_response_times': monitoring.get('log_response_times', True)
        }
    
    
    def reload_config(self):
        """Reload configuration from file."""
        self._load_config()
        self.confidence = self._create_confidence_thresholds()
        self.timeouts = self._create_expert_timeouts()
        self.multi_expert = self._create_multi_expert_settings()
        self.performance = self._create_performance_settings()
        self.logger.info("[CONFIDENCE_CONFIG] Configuration reloaded")
    
    def validate_config(self) -> List[str]:
        """Validate configuration and return list of issues."""
        issues = []
        
        # Validate confidence thresholds
        if not (0.0 <= self.confidence.direct_response <= 1.0):
            issues.append("direct_response_threshold must be between 0.0 and 1.0")
        
        if self.confidence.high_min >= self.confidence.high_max:
            issues.append("high_confidence_min must be less than high_confidence_max")
        
        # Validate timeouts
        if self.timeouts.default <= 0:
            issues.append("default timeout must be positive")
        
        # Validate multi-expert settings
        if self.multi_expert.max_parallel_experts <= 0:
            issues.append("max_parallel_experts must be positive")
        
        return issues


# Global configuration instance
_config_instance = None


def get_config() -> ConfidenceConfig:
    """Get global configuration instance."""
    global _config_instance
    
    if _config_instance is None:
        _config_instance = ConfidenceConfig()
    
    return _config_instance


def reload_config():
    """Reload global configuration."""
    global _config_instance
    
    if _config_instance is not None:
        _config_instance.reload_config()
    else:
        _config_instance = ConfidenceConfig()