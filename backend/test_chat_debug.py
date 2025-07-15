#!/usr/bin/env python3
"""
Debug script to test chat agent functionality
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules.agents.streaming_orchestrator import StreamingOrchestrator
from modules.agents.agent_orchestrator import AgentOrchestrator
from modules.agents.chat_agent import ChatAgent
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

def test_orchestration_with_processed_results():
    """Test orchestration with processed results injection"""
    print("\n=== Testing Orchestration with Processed Results ===")
    
    # Create streaming orchestrator
    streaming_orch = StreamingOrchestrator()
    
    # Create mock processed results
    mock_processed_results = {
        "flight_duration": 120.5,
        "battery_status": "good",
        "errors": ["GPS signal lost at 45s"],
        "summary": "Flight completed successfully with minor GPS issue"
    }
    
    # Create mock base log parser module
    class MockLogParser:
        def __init__(self):
            self.processed_data = mock_processed_results
    
    mock_base_log_parser = MockLogParser()
    
    # Simulate the full orchestration flow
    flight_id = "test-flight-with-results"
    
    # This simulates what happens during file upload
    orchestration_id = streaming_orch.start_orchestration(
        flight_id=flight_id,
        processed_results=mock_processed_results,
        base_log_parser_module=mock_base_log_parser
    )
    
    print(f"Created orchestration: {orchestration_id}")
    
    # Wait a moment for orchestration to initialize
    import time
    time.sleep(2)
    
    # Check orchestration data
    orch_data = streaming_orch.get_orchestration_status(orchestration_id)
    if orch_data:
        print(f"Orchestration data exists: {orch_data.keys()}")
        print(f"Has processed_results: {'processed_results' in orch_data}")
        print(f"Has base_log_parser_module: {'base_log_parser_module' in orch_data}")
        print(f"Has orchestrator: {'orchestrator' in orch_data}")
        
        orchestrator = orch_data.get("orchestrator")
        if orchestrator:
            print(f"Orchestrator type: {type(orchestrator)}")
            print(f"Orchestrator has processed_results: {hasattr(orchestrator, 'processed_results')}")
            print(f"Orchestrator has base_log_parser_module: {hasattr(orchestrator, 'base_log_parser_module')}")
            
            if hasattr(orchestrator, 'chat_agent') and orchestrator.chat_agent:
                chat_agent = orchestrator.chat_agent
                print(f"Chat agent has processed_results: {hasattr(chat_agent, 'processed_results')}")
                print(f"Chat agent has base_log_parser_module: {hasattr(chat_agent, 'base_log_parser_module')}")
                
                if hasattr(chat_agent, 'processed_results'):
                    print(f"Chat agent processed_results: {chat_agent.processed_results}")
                if hasattr(chat_agent, 'base_log_parser_module'):
                    print(f"Chat agent base_log_parser_module: {chat_agent.base_log_parser_module}")
    else:
        print("No orchestration data found")
    
    # Test chat message
    test_message = "what is going on in this log"
    print(f"\nTesting message: {test_message}")
    
    response = streaming_orch.process_chat_message(orchestration_id, test_message)
    print(f"Response: {response}")

def test_chat_agent():
    """Test chat agent functionality"""
    print("=== Testing Chat Agent ===")
    
    # Create a simple orchestrator
    orchestrator = AgentOrchestrator(None)
    
    # Initialize agents
    flight_id = "test-flight-123"
    success = orchestrator.initialize_agents(flight_id)
    print(f"Agents initialized: {success}")
    
    # Check chat agent status
    if orchestrator.chat_agent:
        print(f"Chat agent status: {orchestrator.chat_agent.get_status()}")
        print(f"Chat agent has base_log_parser_module: {hasattr(orchestrator.chat_agent, 'base_log_parser_module')}")
        print(f"Chat agent has processed_results: {hasattr(orchestrator.chat_agent, 'processed_results')}")
    
    # Test a simple message
    test_message = "what is going on in this log"
    print(f"\nTesting message: {test_message}")
    
    response = orchestrator.process_chat_message(test_message, flight_id)
    print(f"Response: {response}")

def test_streaming_orchestrator():
    """Test streaming orchestrator functionality"""
    print("\n=== Testing Streaming Orchestrator ===")
    
    # Create streaming orchestrator
    streaming_orch = StreamingOrchestrator()
    
    # Create a chat-only orchestration
    flight_id = "test-flight-456"
    orchestration_id = streaming_orch.create_chat_only_orchestration(flight_id)
    print(f"Created orchestration: {orchestration_id}")
    
    # Test chat message
    test_message = "what is going on in this log"
    print(f"\nTesting message: {test_message}")
    
    response = streaming_orch.process_chat_message(orchestration_id, test_message)
    print(f"Response: {response}")

if __name__ == "__main__":
    test_chat_agent()
    test_streaming_orchestrator()
    test_orchestration_with_processed_results() 