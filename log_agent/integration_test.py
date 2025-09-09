"""
Integration Test for Log Agent

Tests the complete flow from user query to response.
"""

import asyncio
import json
import sys
import os
from typing import Dict, Any

# Add current directory to path
sys.path.append(os.path.dirname(__file__))

from log_mcp_server import SemanticLogMCPServer

class MockBaseLogParserModule:
    """Mock BaseLogParserModule for integration testing"""
    
    def __init__(self):
        # Realistic flight data
        self.hover_ts = [10.5, 25.3, 42.1, 58.7, 75.2]
        self.vehicle_motion_ts = [5.2, 18.9, 32.4, 48.6, 62.3, 78.9]
        self.fastforward_ts = [15.1, 35.8, 55.2]
        self.hover_ts_window = [(10.5, 15.1), (25.3, 35.8), (42.1, 55.2), (58.7, 62.3), (75.2, 78.9)]
        self.movement_ts_window = [(5.2, 10.5), (18.9, 25.3), (32.4, 42.1), (48.6, 58.7), (62.3, 75.2)]
        self.ulog_filename = "test_flight_2024_08_18.ulg"
        self.is_blue = True
        self.validation_results = {
            "battery": {"status": "OK", "voltage": 12.6},
            "gps": {"status": "OK", "satellites": 8},
            "sensors": {"status": "OK", "calibration": "good"}
        }
        self.ulg_err = {}
        self.vehicle_not_landed_indexes = [1, 2, 3, 4, 5, 6, 7, 8]

async def test_complete_flow():
    """Test the complete user query flow"""
    print("🚀 Testing Complete Log Agent Flow...\n")
    
    # Initialize server
    server = SemanticLogMCPServer()
    
    # Create mock flight data
    mock_module = MockBaseLogParserModule()
    session_id = "integration_test_session"
    
    # Step 1: Store and embed flight data
    print("📊 Step 1: Storing and embedding flight data...")
    success = await server.handle_session_data(session_id, mock_module)
    assert success == True
    print("✅ Flight data embedded successfully")
    
    # Step 2: Test various user queries
    test_queries = [
        {
            "query": "when was the drone hovering?",
            "expected_attributes": ["hover_ts"],
            "description": "Hover timestamp query"
        },
        {
            "query": "show me the motion periods",
            "expected_attributes": ["vehicle_motion_ts", "movement_ts_window"],
            "description": "Motion data query"
        },
        {
            "query": "what are the fast forward timestamps?",
            "expected_attributes": ["fastforward_ts"],
            "description": "Fast forward query"
        },
        {
            "query": "are there any errors in the flight?",
            "expected_attributes": ["ulg_err"],
            "description": "Error query"
        },
        {
            "query": "what's the health status?",
            "expected_attributes": ["validation_results"],
            "description": "Health status query"
        }
    ]
    
    print("\n🔍 Step 2: Testing user queries...")
    
    for i, test_case in enumerate(test_queries, 1):
        print(f"\n  Test {i}: {test_case['description']}")
        print(f"    Query: '{test_case['query']}'")
        
        # Process query
        result = await server.log_query_tool(test_case['query'], session_id)
        
        # Verify response
        assert result["success"] == True, f"Query failed: {test_case['query']}"
        assert "data" in result, "No data in response"
        
        data = result["data"]
        assert data["overall_confidence"] > 0.0, "Zero confidence score"
        assert len(data["answer"]) > 0, "Empty answer"
        
        # Check that expected attributes are found
        found_attributes = set(data["data_sources"])
        expected_attributes = set(test_case["expected_attributes"])
        
        # At least one expected attribute should be found
        intersection = found_attributes.intersection(expected_attributes)
        assert len(intersection) > 0, f"Expected attributes {expected_attributes} not found. Found: {found_attributes}"
        
        print(f"    ✅ Found attributes: {list(found_attributes)}")
        print(f"    ✅ Confidence: {data['overall_confidence']:.2f}")
        print(f"    ✅ Method: {data['method_used']}")
        print(f"    ✅ Answer: {data['answer'][:100]}{'...' if len(data['answer']) > 100 else ''}")
    
    # Step 3: Test MCP protocol
    print("\n🔌 Step 3: Testing MCP protocol...")
    
    mcp_request = {
        "name": "log_query",
        "arguments": {
            "query": "when was the drone hovering?",
            "session_id": session_id
        }
    }
    
    response = await server.handle_mcp_request(mcp_request)
    assert "content" in response
    assert len(response["content"]) > 0
    
    # Parse MCP response
    result_text = response["content"][0]["text"]
    result = json.loads(result_text)
    assert result["success"] == True
    
    print("✅ MCP protocol working correctly")
    
    # Step 4: Test session management
    print("\n📋 Step 4: Testing session management...")
    
    # Get session info
    session_info = await server.get_session_info_tool(session_id)
    assert session_info["success"] == True
    assert session_info["data"]["session_id"] == session_id
    
    # Get stats
    stats = await server.get_stats_tool()
    assert stats["success"] == True
    assert stats["data"]["sessions_count"] > 0
    
    print("✅ Session management working correctly")
    
    print("\n🎉 All integration tests passed!")
    print("\n📊 Summary:")
    print(f"  - Session ID: {session_id}")
    print(f"  - Queries tested: {len(test_queries)}")
    print(f"  - Attributes discovered: {len(mock_module.__dict__)}")
    print(f"  - MCP protocol: ✅ Working")
    print(f"  - Session management: ✅ Working")
    
    return True

async def test_performance():
    """Test performance characteristics"""
    print("\n⚡ Testing Performance...")
    
    server = SemanticLogMCPServer()
    mock_module = MockBaseLogParserModule()
    session_id = "performance_test_session"
    
    # Measure embedding time
    import time
    start_time = time.time()
    success = await server.handle_session_data(session_id, mock_module)
    embedding_time = time.time() - start_time
    
    assert success == True
    print(f"✅ Embedding time: {embedding_time:.2f}s")
    
    # Measure query time
    start_time = time.time()
    result = await server.log_query_tool("when was the drone hovering?", session_id)
    query_time = time.time() - start_time
    
    assert result["success"] == True
    print(f"✅ Query time: {query_time:.2f}s")
    
    # Performance targets
    assert embedding_time < 5.0, f"Embedding too slow: {embedding_time:.2f}s"
    assert query_time < 0.5, f"Query too slow: {query_time:.2f}s"
    
    print("✅ Performance targets met!")

if __name__ == "__main__":
    async def main():
        try:
            await test_complete_flow()
            await test_performance()
            print("\n🎉 Integration test completed successfully!")
            sys.exit(0)
        except Exception as e:
            print(f"\n❌ Integration test failed: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    asyncio.run(main()) 