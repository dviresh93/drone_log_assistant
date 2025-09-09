"""
Expert orchestration system for intelligent query routing.

This module provides a framework for dynamic expert selection and consultation.
Experts are automatically discovered and can be consulted based on query analysis.

Core Architecture:
- BaseExpert: Abstract base for all experts
- ConfidenceBasedExpert: Base for confidence-aware experts  
- ExpertRegistry: Auto-discovery and registration
- MultiExpertManager: Parallel expert consultation
- ConfidenceRouter: Expert selection logic

Production Experts:
- PX4Expert: MCP-based PX4 knowledge
- LogExpert: Flight log analysis
"""

from .base_expert import BaseExpert
from .confidence_expert import ConfidenceBasedExpert, ConfidenceResponse
from .expert_registry import ExpertRegistry
from .multi_expert_manager import MultiExpertManager
from .confidence_router import ConfidenceRouter
from .px4_expert import PX4Expert
from .log_expert import LogExpert

__all__ = [
    'BaseExpert', 
    'ConfidenceBasedExpert', 
    'ConfidenceResponse',
    'ExpertRegistry', 
    'MultiExpertManager',
    'ConfidenceRouter',
    'PX4Expert',
    'LogExpert'
] 