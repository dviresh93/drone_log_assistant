"""
Test script for Log Agent implementation

Tests the core components and MCP server functionality.
"""

import asyncio
import json
import sys
import os
from typing import Dict, Any

# Add current directory to path
sys.path.append(os.path.dirname(__file__))

from schema_introspector import BaseModuleSchemaIntrospector
from semantic_store import FlightDataSemanticStore
from query_processor import HybridQueryProcessor
from log_mcp_server import SemanticLogMCPServer

class MockBaseLogParserModule:
    """Mock BaseLogParserModule for testing"""
    
    def __init__(self):
        self.hover_ts = [10.0, 20.0, 30.0, 45.0, 60.0]
        self.vehicle_motion_ts = [5.0, 15.0, 25.0, 35.0, 50.0]
        self.fastforward_ts = [12.0, 22.0, 32.0]
        self.hover_ts_window = [(10.0, 15.0), (20.0, 25.0), (30.0, 35.0)]
        self.movement_ts_window = [(5.0, 10.0), (15.0, 20.0), (25.0, 30.0)]
        self.ulog_filename = "test_flight.ulg"
        self.is_blue = True
        self.validation_results = {"battery": "OK", "gps": "OK", "sensors": "OK"}
        self.ulg_err = {"parse_error": "None"}
        self.vehicle_not_landed_indexes = [1, 2, 3, 4, 5]

async def test_schema_introspector():
    """Test schema introspection functionality"""
    print("Testing Schema Introspector...")
    
    introspector = BaseModuleSchemaIntrospector()
    
    # Test schema building
    schema = introspector.build_complete_schema()
    print(f"Discovered {len(schema)} attributes")
    
    # Test specific attributes
    assert "hover_ts" in schema
    assert "vehicle_motion_ts" in schema
    assert schema["hover_ts"]["type"] == "List[float]"
    assert schema["hover_ts"]["data_category"] == "timestamp"
    
    print("✅ Schema introspector tests passed")

async def test_semantic_store():
    """Test semantic store functionality"""
    print("Testing Semantic Store...")
    
    introspector = BaseModuleSchemaIntrospector()
    store = FlightDataSemanticStore(introspector)
    
    # Create mock module
    mock_module = MockBaseLogParserModule()
    
    # Test embedding
    success = store.embed_module_attributes(mock_module, "test_session")
    assert success == True
    
    # Test semantic search
    results = store.semantic_search("when was drone hovering", "test_session", k=3)
    assert len(results) > 0
    
    # Check that hover_ts is found
    hover_found = any(r["attribute"] == "hover_ts" for r in results)
    assert hover_found == True
    
    print("✅ Semantic store tests passed")

async def test_query_processor():
    """Test query processor functionality"""
    print("Testing Query Processor...")
    
    introspector = BaseModuleSchemaIntrospector()
    store = FlightDataSemanticStore(introspector)
    processor = HybridQueryProcessor(introspector, store)
    
    # Create mock module
    mock_module = MockBaseLogParserModule()
    
    # Store module in processor
    processor.store_module_for_session("test_session", mock_module)
    
    # Embed module data in semantic store
    store.embed_module_attributes(mock_module, "test_session")
    
    # Test query processing
    result = await processor.process_query("when was drone hovering", "test_session")
    
    assert result["overall_confidence"] > 0.0
    assert "hover_ts" in result["data_sources"]
    assert len(result["answer"]) > 0
    
    print("✅ Query processor tests passed")

async def test_mcp_server():
    """Test MCP server functionality"""
    print("Testing MCP Server...")
    
    server = SemanticLogMCPServer()
    
    # Create mock module
    mock_module = MockBaseLogParserModule()
    
    # Test session data handling
    success = await server.handle_session_data("test_session", mock_module)
    assert success == True
    
    # Test query tool
    result = await server.log_query_tool("when was drone hovering", "test_session")
    assert result["success"] == True
    assert "data" in result
    
    # Test session info
    session_info = await server.get_session_info_tool("test_session")
    assert session_info["success"] == True
    
    # Test stats
    stats = await server.get_stats_tool()
    assert stats["success"] == True
    
    print("✅ MCP server tests passed")

async def test_mcp_request_handling():
    """Test MCP request handling"""
    print("Testing MCP Request Handling...")
    
    server = SemanticLogMCPServer()
    
    # Create mock module
    mock_module = MockBaseLogParserModule()
    await server.handle_session_data("test_session", mock_module)
    
    # Test MCP request
    mcp_request = {
        "name": "log_query",
        "arguments": {
            "query": "when was drone hovering",
            "session_id": "test_session"
        }
    }
    
    response = await server.handle_mcp_request(mcp_request)
    assert "content" in response
    assert len(response["content"]) > 0
    
    # Parse response
    result_text = response["content"][0]["text"]
    result = json.loads(result_text)
    assert result["success"] == True
    
    print("✅ MCP request handling tests passed")

async def run_all_tests():
    """Run all tests"""
    print("🚀 Starting Log Agent Tests...\n")
    
    try:
        await test_schema_introspector()
        print()
        
        await test_semantic_store()
        print()
        
        await test_query_processor()
        print()
        
        await test_mcp_server()
        print()
        
        await test_mcp_request_handling()
        print()
        
        print("🎉 All tests passed! Log Agent is working correctly.")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

if __name__ == "__main__":
    # Run tests
    success = asyncio.run(run_all_tests())
    
    if success:
        print("\n✅ Log Agent implementation is ready!")
        sys.exit(0)
    else:
        print("\n❌ Log Agent implementation has issues!")
        sys.exit(1) 