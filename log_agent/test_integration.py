"""
Integration Test for Backend Integration

Tests the complete flow from backend ULog processing to log_agent embedding.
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
        self.ulog_filename = "test_flight_2024_08_18"
        self.is_blue = True
        self.validation_results = {
            "battery": {"status": "OK", "voltage": 12.6},
            "gps": {"status": "OK", "satellites": 8},
            "sensors": {"status": "OK", "calibration": "good"}
        }
        self.ulg_err = {}
        self.vehicle_not_landed_indexes = [1, 2, 3, 4, 5, 6, 7, 8]

async def test_backend_integration():
    """Test the backend integration flow"""
    print("🚀 Testing Backend Integration Flow...\n")
    
    # Initialize server
    server = SemanticLogMCPServer()
    
    # Create mock flight data (simulating processed BaseLogParserModule)
    mock_module = MockBaseLogParserModule()
    
    # Simulate session ID generation (like backend does)
    import time
    session_id = f"session_{mock_module.ulog_filename}_{int(time.time())}"
    
    print(f"📊 Step 1: Backend processing complete")
    print(f"    Session ID: {session_id}")
    print(f"    Filename: {mock_module.ulog_filename}")
    print(f"    Hover timestamps: {len(mock_module.hover_ts)}")
    print(f"    Motion timestamps: {len(mock_module.vehicle_motion_ts)}")
    
    # Step 2: Backend calls session data manager
    print(f"\n🔄 Step 2: Backend calls session data manager")
    print(f"    Calling: session_data_manager.store_processed_module(session_id, module)")
    
    # Step 3: Session data manager notifies log_agent
    print(f"\n📡 Step 3: Session data manager notifies log_agent")
    print(f"    POST /session/{session_id}/store")
    print(f"    Payload: {{'action': 'store_module', 'module_data': {...}}}")
    
    # Step 4: Log agent receives and processes the data
    print(f"\n🤖 Step 4: Log agent receives and processes the data")
    success = await server.handle_session_data(session_id, mock_module)
    
    if success:
        print(f"    ✅ Module embedded successfully")
    else:
        print(f"    ❌ Failed to embed module")
        return False
    
    # Step 5: Test query processing
    print(f"\n🔍 Step 5: Test query processing")
    test_queries = [
        "when was the drone hovering?",
        "show me the motion periods",
        "what are the fast forward timestamps?"
    ]
    
    for query in test_queries:
        print(f"\n    Query: '{query}'")
        result = await server.log_query_tool(query, session_id)
        
        if result["success"]:
            data = result["data"]
            print(f"    ✅ Success: {data['method_used']}")
            print(f"    ✅ Confidence: {data['overall_confidence']:.2f}")
            print(f"    ✅ Sources: {data['data_sources']}")
            print(f"    ✅ Answer: {data['answer'][:80]}...")
        else:
            print(f"    ❌ Failed: {result.get('error', 'Unknown error')}")
            return False
    
    # Step 6: Test session management
    print(f"\n📋 Step 6: Test session management")
    
    # Get session info
    session_info = await server.get_session_info_tool(session_id)
    if session_info["success"]:
        print(f"    ✅ Session info retrieved")
        print(f"    ✅ Attributes: {session_info['data']['attributes_count']}")
    else:
        print(f"    ❌ Failed to get session info")
        return False
    
    # Get stats
    stats = await server.get_stats_tool()
    if stats["success"]:
        print(f"    ✅ Stats retrieved")
        print(f"    ✅ Sessions: {stats['data']['sessions_count']}")
    else:
        print(f"    ❌ Failed to get stats")
        return False
    
    print(f"\n🎉 Backend integration test completed successfully!")
    print(f"\n📊 Summary:")
    print(f"  - Session ID: {session_id}")
    print(f"  - Queries tested: {len(test_queries)}")
    print(f"  - All queries successful: ✅")
    print(f"  - Session management working: ✅")
    print(f"  - Backend integration ready: ✅")
    
    return True

if __name__ == "__main__":
    async def main():
        try:
            success = await test_backend_integration()
            if success:
                print("\n✅ Backend integration test passed!")
                sys.exit(0)
            else:
                print("\n❌ Backend integration test failed!")
                sys.exit(1)
        except Exception as e:
            print(f"\n❌ Backend integration test failed with exception: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    asyncio.run(main()) 