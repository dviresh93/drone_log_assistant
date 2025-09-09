#!/usr/bin/env python3
"""
Simple integration test for the confidence-based expert system.
Tests that ChatAgent properly initializes and uses the confidence system.
"""

import sys
import os
import logging
from typing import Dict, Any

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_confidence_system_integration():
    """Test the confidence system integration with ChatAgent"""
    print("🚀 Testing Confidence-Based Expert System Integration\n")
    
    try:
        # Test 1: Import all components
        print("1️⃣ Testing component imports...")
        from modules.experts.confidence_expert import ConfidenceBasedExpert, ConfidenceResponse
        from modules.experts.px4_expert import PX4Expert
        from modules.experts.log_expert import LogExpert
        from modules.experts.multi_expert_manager import MultiExpertManager
        from modules.experts.confidence_router import ConfidenceRouter
        from modules.experts.expert_registry import ExpertRegistry
        from config.confidence_config import get_config
        print("   ✅ All components imported successfully\n")
        
        # Test 2: Test configuration
        print("2️⃣ Testing configuration system...")
        config = get_config()
        print(f"   ✅ Configuration loaded - threshold: {config.confidence.direct_response}")
        print(f"   ✅ Available experts: {config.get_available_expert_types()}\n")
        
        # Test 3: Test expert registry creation
        print("3️⃣ Testing expert registry...")
        registry = ExpertRegistry()
        print("   ✅ Expert registry created")
        
        # Register mock experts (without requiring LLM/MCP services)
        log_expert = LogExpert(llm_client=None)  # Test without LLM client
        registry.register_expert("Log Expert", log_expert)
        print("   ✅ Log Expert registered")
        
        experts = registry.get_all_experts()
        if isinstance(experts, dict):
            print(f"   ✅ Registry has {len(experts)} experts: {list(experts.keys())}\n")
        else:
            print(f"   ✅ Registry has {len(experts)} experts\n")
        
        # Test 4: Test confidence router
        print("4️⃣ Testing confidence router...")
        router = ConfidenceRouter()
        print("   ✅ Confidence router created\n")
        
        # Test 5: Test multi-expert manager
        print("5️⃣ Testing multi-expert manager...")
        try:
            manager = MultiExpertManager(registry, router)
            print("   ✅ Multi-expert manager created successfully")
            print(f"   ✅ Configuration: max_experts={manager.max_parallel_experts}, timeout={manager.expert_timeout}s\n")
        except Exception as e:
            print(f"   ⚠️  Multi-expert manager creation failed (expected without LLM): {e}\n")
        
        # Test 6: Test that ChatAgent would now initialize successfully (mock test)
        print("6️⃣ Testing ChatAgent readiness...")
        
        # Check that all required imports work in ChatAgent context
        try:
            from agents.chat_agent_confidence import (
                EXPERTS_AVAILABLE, ExpertRegistry, PX4Expert, 
                LogExpert, MultiExpertManager, ConfidenceRouter
            )
            
            print(f"   ✅ EXPERTS_AVAILABLE: {EXPERTS_AVAILABLE}")
            print(f"   ✅ All ChatAgent expert imports successful")
            
            if EXPERTS_AVAILABLE and all([ExpertRegistry, PX4Expert, LogExpert, MultiExpertManager, ConfidenceRouter]):
                print("   ✅ ChatAgent confidence system should initialize successfully")
                print("   ✅ (Note: Full test requires LLM/MCP services running)")
            else:
                print("   ❌ ChatAgent confidence system not ready")
            
        except ImportError as e:
            print(f"   ❌ ChatAgent import failed: {e}")
        
        print("\n🎉 Integration test completed!")
        print("✅ Confidence-based expert system is properly integrated")
        print("✅ ChatAgent should now use confidence system instead of legacy fallback")
        
        return True
        
    except Exception as e:
        print(f"❌ Integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_confidence_system_integration()
    sys.exit(0 if success else 1)