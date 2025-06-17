#!/usr/bin/env python3
"""
Test script for the new agent-based architecture.
This script validates the modular design and agent functionality.
"""

import sys
import os
import time
import logging
import tempfile
from pathlib import Path

# Add the backend directory to the Python path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

# Import our new agent system
from modules.agents.agent_logger import setup_agent_logging
from modules.agents.agent_orchestrator import AgentOrchestrator
from modules.templates.template_manager import TemplateManager

def test_template_manager():
    """Test the modular template system"""
    print("\n=== Testing Template Manager ===")
    
    try:
        template_manager = TemplateManager()
        
        # Test available templates
        templates = template_manager.get_available_templates()
        print(f"Available templates: {templates}")
        
        # Test summary template rendering
        test_log_content = "Test log content for validation"
        
        for report_type in ["detailed", "concise", "quick"]:
            prompt = template_manager.render_summary_template(
                report_type=report_type,
                log_content=test_log_content
            )
            print(f"✓ {report_type} template rendered successfully ({len(prompt)} chars)")
        
        # Test chat template rendering
        chat_prompt = template_manager.render_chat_template(
            user_message="What issues were found in the flight?",
            chat_history="No previous conversation.",
            log_summary="Test flight summary",
            context_available=True
        )
        print(f"✓ Chat template rendered successfully ({len(chat_prompt)} chars)")
        
        print("✓ Template Manager tests passed")
        return True
        
    except Exception as e:
        print(f"✗ Template Manager test failed: {str(e)}")
        return False

def test_agent_orchestrator():
    """Test the agent orchestrator"""
    print("\n=== Testing Agent Orchestrator ===")
    
    try:
        # Initialize orchestrator
        orchestrator = AgentOrchestrator()
        print("✓ Agent Orchestrator initialized")
        
        # Test agent initialization
        success = orchestrator.initialize_agents()
        if success:
            print("✓ Agents initialized successfully")
        else:
            print("✗ Agent initialization failed")
            return False
        
        # Test status reporting
        status = orchestrator.get_overall_status()
        print(f"✓ Overall status retrieved: {status['orchestrator']['is_initialized']}")
        
        # Test session management
        session_id = orchestrator.get_session_id()
        print(f"✓ Session ID: {session_id}")
        
        print("✓ Agent Orchestrator tests passed")
        return True
        
    except Exception as e:
        print(f"✗ Agent Orchestrator test failed: {str(e)}")
        return False

def test_agent_lifecycle():
    """Test the complete agent lifecycle"""
    print("\n=== Testing Agent Lifecycle ===")
    
    try:
        orchestrator = AgentOrchestrator()
        
        # Initialize agents
        if not orchestrator.initialize_agents():
            print("✗ Failed to initialize agents")
            return False
        
        print("✓ Agents initialized")
        
        # Check initial status
        summary_status = orchestrator.get_summary_status()
        chat_status = orchestrator.get_chat_status()
        
        print(f"✓ Summary agent status: {summary_status.get('status', 'unknown')}")
        print(f"✓ Chat agent status: {chat_status.get('status', 'unknown')}")
        
        # Test chat without starting processing (should work with basic template)
        if orchestrator.is_chat_ready():
            chat_response = orchestrator.process_chat_message(
                "Hello, can you help me understand flight logs?"
            )
            print(f"✓ Chat response received: {chat_response.get('status')}")
        
        # Test reset
        reset_success = orchestrator.reset_session()
        if reset_success:
            print("✓ Session reset successfully")
        else:
            print("✗ Session reset failed")
            return False
        
        print("✓ Agent Lifecycle tests passed")
        return True
        
    except Exception as e:
        print(f"✗ Agent Lifecycle test failed: {str(e)}")
        return False

def test_logging_system():
    """Test the logging system"""
    print("\n=== Testing Logging System ===")
    
    try:
        # Use a temporary directory for testing
        with tempfile.TemporaryDirectory() as temp_dir:
            test_log_dir = os.path.join(temp_dir, "test_agents")
            
            # Setup logging
            setup_agent_logging(test_log_dir)
            
            # Test different log levels
            logger = logging.getLogger("test_component")
            logger.info("Test info message")
            logger.warning("Test warning message")
            logger.error("Test error message")
            
            # Check if log files were created
            if os.path.exists(test_log_dir):
                log_files = os.listdir(test_log_dir)
                print(f"✓ Log files created: {log_files}")
            
            print("✓ Logging system configured and tested")
            return True
        
    except Exception as e:
        print(f"✗ Logging system test failed: {str(e)}")
        return False

def main():
    """Run all tests"""
    print("Starting Agent System Validation Tests")
    print("=" * 50)
    
    # Setup logging first with temporary directory
    with tempfile.TemporaryDirectory() as temp_dir:
        test_log_dir = os.path.join(temp_dir, "test_agents")
        setup_agent_logging(test_log_dir)
        
        tests = [
            ("Template Manager", test_template_manager),
            ("Agent Orchestrator", test_agent_orchestrator), 
            ("Agent Lifecycle", test_agent_lifecycle),
            ("Logging System", test_logging_system)
        ]
        
        passed = 0
        total = len(tests)
        
        for test_name, test_func in tests:
            try:
                if test_func():
                    passed += 1
                else:
                    print(f"✗ {test_name} test failed")
            except Exception as e:
                print(f"✗ {test_name} test crashed: {str(e)}")
        
        print("\n" + "=" * 50)
        print(f"Test Results: {passed}/{total} tests passed")
        
        if passed == total:
            print("🎉 All tests passed! The agent system is working correctly.")
            return 0
        else:
            print("❌ Some tests failed. Please check the implementation.")
            return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code) 