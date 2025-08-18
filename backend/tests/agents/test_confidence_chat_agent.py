"""
Test file for ConfidenceChatAgent.

This file contains tests to verify the ConfidenceChatAgent works correctly
with the confidence-based expert system.
"""

import asyncio
import json
from unittest.mock import Mock, AsyncMock
from .chat_agent_confidence import ConfidenceChatAgent


class MockMultiExpertManager:
    """Mock Multi-Expert Manager for testing"""
    
    def __init__(self):
        self.mock_process_query = AsyncMock()
    
    async def process_query(self, query: str, context: dict):
        """Mock process_query method"""
        return await self.mock_process_query(query, context)
    
    def get_manager_status(self):
        """Mock get_manager_status method"""
        return {
            "max_parallel_experts": 3,
            "expert_timeout": 30,
            "synthesis_timeout": 60
        }


class MockExpertRegistry:
    """Mock Expert Registry for testing"""
    
    def __init__(self):
        self.experts = {}
    
    def get_expert_names(self):
        """Mock get_expert_names method"""
        return ["Test Expert", "Log Expert"]


class MockConfidenceRouter:
    """Mock Confidence Router for testing"""
    
    def __init__(self):
        pass


async def test_confidence_chat_agent_initialization():
    """Test ConfidenceChatAgent initialization"""
    print("🧪 Testing ConfidenceChatAgent initialization...")
    
    agent = ConfidenceChatAgent(agent_id="test_agent")
    
    assert agent.agent_id == "test_agent"
    assert agent.agent_type == "ConfidenceChatAgent"
    assert hasattr(agent, 'multi_expert_manager')
    assert hasattr(agent, 'expert_registry')
    print("✅ Initialization test passed")


async def test_confidence_chat_agent_message_processing():
    """Test message processing with confidence-based expert system"""
    print("🧪 Testing message processing...")
    
    agent = ConfidenceChatAgent(agent_id="test_agent")
    
    # Mock the multi-expert manager
    mock_manager = MockMultiExpertManager()
    agent.multi_expert_manager = mock_manager
    
    # Setup mock response
    from modules.experts.multi_expert_manager import MultiExpertResponse, ExpertConsultationResult
    
    mock_response = MultiExpertResponse(
        primary_response="This is a test response from the confidence-based expert system.",
        expert_contributions=[
            ExpertConsultationResult(
                expert_name="Test Expert",
                response="Test response",
                confidence=0.85,
                knowledge_gaps=[],
                suggested_experts=[],
                reasoning="High confidence response",
                success=True,
                consultation_time=1.0
            )
        ],
        overall_confidence=0.85,
        knowledge_gaps=[],
        synthesis_notes="Single expert consultation",
        total_consultation_time=1.0,
        experts_consulted=["Test Expert"]
    )
    
    mock_manager.mock_process_query.return_value = mock_response
    
    # Test message processing
    chunks = []
    async for chunk in agent.process_message_stream("test query", "test_flight"):
        chunks.append(chunk)
    
    # Verify chunks
    assert len(chunks) > 0
    assert any("🤖 **Confidence: 85.0%**" in chunk.get("chunk", "") for chunk in chunks)
    assert any("This is a test response" in chunk.get("chunk", "") for chunk in chunks)
    assert any(chunk.get("complete", False) for chunk in chunks)
    
    print("✅ Message processing test passed")


async def test_confidence_chat_agent_context_preparation():
    """Test context preparation"""
    print("🧪 Testing context preparation...")
    
    agent = ConfidenceChatAgent(agent_id="test_agent")
    
    # Test context preparation
    context = agent._prepare_context("test_flight")
    
    assert context["flight_id"] == "test_flight"
    assert context["agent_id"] == "test_agent"
    assert "timestamp" in context
    assert "flight_data_available" in context
    assert "processed_results_available" in context
    assert "summary_available" in context
    
    print("✅ Context preparation test passed")


async def test_confidence_chat_agent_chat_history():
    """Test chat history management"""
    print("🧪 Testing chat history management...")
    
    agent = ConfidenceChatAgent(agent_id="test_agent")
    
    # Test adding to history
    agent._add_to_history("user", "test message")
    agent._add_to_history("assistant", "test response")
    
    history = agent.get_chat_history()
    assert len(history) == 2
    assert history[0]["role"] == "user"
    assert history[0]["content"] == "test message"
    assert history[1]["role"] == "assistant"
    assert history[1]["content"] == "test response"
    
    # Test clearing history
    agent.clear_chat_history()
    history = agent.get_chat_history()
    assert len(history) == 0
    
    print("✅ Chat history test passed")


async def test_confidence_chat_agent_status():
    """Test agent status reporting"""
    print("🧪 Testing agent status...")
    
    agent = ConfidenceChatAgent(agent_id="test_agent")
    
    # Mock the multi-expert manager
    mock_manager = MockMultiExpertManager()
    agent.multi_expert_manager = mock_manager
    
    status = agent.get_agent_status()
    
    assert status["agent_id"] == "test_agent"
    assert status["agent_type"] == "ConfidenceChatAgent"
    assert "confidence_expert_system_available" in status
    assert "llm_client_available" in status
    assert "chat_history_length" in status
    assert "multi_expert_manager_status" in status
    
    print("✅ Agent status test passed")


async def test_confidence_chat_agent_error_handling():
    """Test error handling"""
    print("🧪 Testing error handling...")
    
    agent = ConfidenceChatAgent(agent_id="test_agent")
    
    # Test with no multi-expert manager
    agent.multi_expert_manager = None
    
    chunks = []
    async for chunk in agent.process_message_stream("test query", "test_flight"):
        chunks.append(chunk)
    
    # Should get error response
    assert len(chunks) == 1
    assert "unavailable" in chunks[0].get("chunk", "").lower()
    assert chunks[0].get("status") == "error"
    
    print("✅ Error handling test passed")


async def test_confidence_chat_agent_streaming():
    """Test response streaming"""
    print("🧪 Testing response streaming...")
    
    agent = ConfidenceChatAgent(agent_id="test_agent")
    
    # Mock the multi-expert manager
    mock_manager = MockMultiExpertManager()
    agent.multi_expert_manager = mock_manager
    
    # Setup mock response with knowledge gaps
    from modules.experts.multi_expert_manager import MultiExpertResponse, ExpertConsultationResult
    
    mock_response = MultiExpertResponse(
        primary_response="This is a response with some knowledge gaps.",
        expert_contributions=[
            ExpertConsultationResult(
                expert_name="Test Expert",
                response="Test response",
                confidence=0.6,
                knowledge_gaps=["Limited knowledge"],
                suggested_experts=["Log Expert"],
                reasoning="Medium confidence with gaps",
                success=True,
                consultation_time=1.0
            )
        ],
        overall_confidence=0.6,
        knowledge_gaps=["Limited knowledge"],
        synthesis_notes="Expert consultation with gaps",
        total_consultation_time=1.0,
        experts_consulted=["Test Expert"]
    )
    
    mock_manager.mock_process_query.return_value = mock_response
    
    # Test streaming
    chunks = []
    async for chunk in agent.process_message_stream("test query", "test_flight"):
        chunks.append(chunk)
    
    # Verify streaming components
    confidence_chunks = [c for c in chunks if "🤖 **Confidence:" in c.get("chunk", "")]
    knowledge_gap_chunks = [c for c in chunks if "⚠️ **Knowledge Gaps:" in c.get("chunk", "")]
    time_chunks = [c for c in chunks if "⏱️ **Response Time:" in c.get("chunk", "")]
    
    assert len(confidence_chunks) > 0
    assert len(knowledge_gap_chunks) > 0
    assert len(time_chunks) > 0
    
    print("✅ Response streaming test passed")


async def main():
    """Run all tests"""
    print("🚀 Starting ConfidenceChatAgent tests...\n")
    
    await test_confidence_chat_agent_initialization()
    print()
    await test_confidence_chat_agent_message_processing()
    print()
    await test_confidence_chat_agent_context_preparation()
    print()
    await test_confidence_chat_agent_chat_history()
    print()
    await test_confidence_chat_agent_status()
    print()
    await test_confidence_chat_agent_error_handling()
    print()
    await test_confidence_chat_agent_streaming()
    
    print("\n🎉 All ConfidenceChatAgent tests passed!")


if __name__ == "__main__":
    asyncio.run(main()) 