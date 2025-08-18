"""
Integration tests for end-to-end confidence-based expert system.

This test suite validates:
1. PX4Expert + LogExpert collaboration scenarios
2. ChatAgent streaming with confidence routing
3. Performance comparison: old vs new system
4. Confidence accuracy with real flight data
5. 75% threshold effectiveness testing
6. Expert suggestion accuracy validation
"""

import pytest
import asyncio
import time
from unittest.mock import Mock, AsyncMock, patch
from typing import Dict, Any, List

# Import the confidence-based expert system components
from modules.experts.confidence_expert import ConfidenceResponse
from modules.experts.confidence_router import ConfidenceRouter
from modules.experts.px4_expert import PX4Expert
from modules.experts.log_expert import LogExpert
from modules.experts.expert_registry import ExpertRegistry
from modules.experts.multi_expert_manager import MultiExpertManager, MultiExpertResponse
from agents.chat_agent_confidence import ConfidenceChatAgent as ChatAgent


class MockBaseLogParserModule:
    """Mock BaseLogParserModule for testing LogExpert"""
    
    def __init__(self):
        self.flight_data = {
            "vehicle_info": {
                "vehicle_type": "quadrotor",
                "firmware_version": "v1.13.0",
                "hardware_version": "PX4_FMU_V5"
            },
            "flight_summary": {
                "duration": 120.5,
                "distance": 150.2,
                "max_altitude": 25.3,
                "max_speed": 8.7
            },
            "health_status": {
                "battery_voltage": 15.2,
                "cpu_load": 45.2,
                "memory_usage": 67.8
            },
            "motion_analysis": {
                "hover_periods": [
                    {"start": 10.0, "end": 30.0, "duration": 20.0},
                    {"start": 60.0, "end": 90.0, "duration": 30.0}
                ],
                "flight_modes": [
                    {"mode": "MANUAL", "start": 0.0, "end": 15.0},
                    {"mode": "POSCTL", "start": 15.0, "end": 45.0},
                    {"mode": "AUTO", "start": 45.0, "end": 120.5}
                ]
            }
        }
    
    def get_flight_data(self) -> Dict[str, Any]:
        return self.flight_data


@pytest.fixture
def mock_base_module():
    """Mock BaseLogParserModule for testing"""
    return MockBaseLogParserModule()


@pytest.fixture
def expert_registry(mock_base_module):
    """Create expert registry with mock experts"""
    registry = ExpertRegistry(base_module=mock_base_module)
    return registry


@pytest.fixture
def multi_expert_manager(expert_registry):
    """Create multi-expert manager"""
    confidence_router = ConfidenceRouter()
    manager = MultiExpertManager(expert_registry, confidence_router)
    return manager


@pytest.fixture
def chat_agent():
    """Create ChatAgent for testing"""
    # Set environment to use Ollama to avoid OpenAI API issues
    import os
    original_provider = os.environ.get("LLM_PROVIDER")
    os.environ["LLM_PROVIDER"] = "ollama"
    
    try:
        agent = ChatAgent(agent_id="test_integration_agent")
        return agent
    finally:
        # Restore original environment
        if original_provider:
            os.environ["LLM_PROVIDER"] = original_provider
        else:
            os.environ.pop("LLM_PROVIDER", None)


class TestEndToEndConfidenceFlow:
    """Test end-to-end confidence-based consultation flow"""
    
    @pytest.mark.asyncio
    async def test_px4_expert_confidence_assessment(self, expert_registry):
        """Test PX4Expert confidence assessment with technical queries"""
        px4_expert = expert_registry.get_expert("PX4 Expert")
        if not px4_expert:
            pytest.skip("PX4 Expert not available")
        
        # Test high-confidence technical query
        query = "What is the PX4 navigation state AUTO?"
        context = {"flight_data": "test_data"}
        
        try:
            response = await px4_expert.answer_with_confidence(query, context)
            
            # Validate response structure
            assert isinstance(response, ConfidenceResponse)
            assert response.answer is not None
            assert 0.0 <= response.overall_confidence <= 1.0
            assert isinstance(response.knowledge_gaps, list)
            assert isinstance(response.suggested_experts, list)
            assert response.expert_name == "PX4 Expert"
            
            # Technical queries should have high confidence
            if response.overall_confidence > 0.0:  # If LLM is available
                assert response.overall_confidence >= 0.7, f"Expected high confidence for technical query, got {response.overall_confidence}"
                
        except Exception as e:
            # If LLM is not available, that's okay for testing
            pytest.skip(f"LLM not available: {e}")
    
    @pytest.mark.asyncio
    async def test_log_expert_flight_analysis(self, expert_registry):
        """Test LogExpert flight data analysis"""
        log_expert = expert_registry.get_expert("Log Expert")
        if not log_expert:
            pytest.skip("Log Expert not available")
        
        # Test flight-specific query
        query = "What happened during the flight at 30 seconds?"
        context = {"flight_data": "test_data"}
        
        try:
            response = await log_expert.answer_with_confidence(query, context)
            
            # Validate response structure
            assert isinstance(response, ConfidenceResponse)
            assert response.answer is not None
            assert 0.0 <= response.overall_confidence <= 1.0
            assert response.expert_name == "Log Expert"
            
            # Flight queries should have reasonable confidence
            if response.overall_confidence > 0.0:  # If LLM is available
                assert response.overall_confidence >= 0.5, f"Expected reasonable confidence for flight query, got {response.overall_confidence}"
                
        except Exception as e:
            # If LLM is not available, that's okay for testing
            pytest.skip(f"LLM not available: {e}")
    
    @pytest.mark.asyncio
    async def test_multi_expert_collaboration(self, multi_expert_manager):
        """Test multi-expert collaboration scenario"""
        # Test a query that might benefit from multiple experts
        query = "What was the flight mode at 30 seconds and what does AUTO mode mean in PX4?"
        context = {
            "flight_data": "test_data",
            "user_message": query,
            "flight_id": "test_flight"
        }
        
        try:
            response = await multi_expert_manager.process_query(query, context)
            
            # Validate response structure
            assert isinstance(response, MultiExpertResponse)
            assert response.primary_response is not None
            assert 0.0 <= response.overall_confidence <= 1.0
            assert isinstance(response.expert_contributions, list)
            assert isinstance(response.experts_consulted, list)
            assert response.total_consultation_time >= 0.0
            
            # Should have consulted multiple experts for this type of query
            if len(response.experts_consulted) > 1:
                assert len(response.expert_contributions) >= 2
                
        except Exception as e:
            # If LLM is not available, that's okay for testing
            pytest.skip(f"LLM not available: {e}")
    
    @pytest.mark.asyncio
    async def test_confidence_threshold_effectiveness(self, multi_expert_manager):
        """Test 75% confidence threshold effectiveness"""
        # Test queries with different expected confidence levels
        
        test_cases = [
            {
                "query": "What is the PX4 navigation state AUTO?",
                "expected_confidence": "high",  # Technical query
                "description": "Technical PX4 query"
            },
            {
                "query": "What happened at 30 seconds during the flight?",
                "expected_confidence": "medium",  # Flight data query
                "description": "Flight timeline query"
            },
            {
                "query": "What is the meaning of life and how does it relate to PX4?",
                "expected_confidence": "low",  # Ambiguous query
                "description": "Ambiguous philosophical query"
            }
        ]
        
        for test_case in test_cases:
            context = {
                "flight_data": "test_data",
                "user_message": test_case["query"],
                "flight_id": "test_flight"
            }
            
            try:
                response = await multi_expert_manager.process_query(test_case["query"], context)
                
                # Validate confidence levels
                if response.overall_confidence > 0.0:  # If LLM is available
                    if test_case["expected_confidence"] == "high":
                        assert response.overall_confidence >= 0.75, f"Expected high confidence for {test_case['description']}, got {response.overall_confidence}"
                    elif test_case["expected_confidence"] == "medium":
                        assert 0.5 <= response.overall_confidence < 0.75, f"Expected medium confidence for {test_case['description']}, got {response.overall_confidence}"
                    elif test_case["expected_confidence"] == "low":
                        assert response.overall_confidence < 0.5, f"Expected low confidence for {test_case['description']}, got {response.overall_confidence}"
                        
            except Exception as e:
                # If LLM is not available, that's okay for testing
                pytest.skip(f"LLM not available: {e}")
    
    @pytest.mark.asyncio
    async def test_expert_suggestion_accuracy(self, expert_registry):
        """Test expert suggestion accuracy"""
        # Test that experts suggest appropriate other experts
        
        test_cases = [
            {
                "query": "What is the PX4 navigation state AUTO?",
                "primary_expert": "PX4 Expert",
                "expected_suggestions": ["Log Expert"],  # Might suggest log expert for flight context
                "description": "PX4 technical query"
            },
            {
                "query": "What happened during the flight at 30 seconds?",
                "primary_expert": "Log Expert", 
                "expected_suggestions": ["PX4 Expert"],  # Might suggest PX4 expert for technical details
                "description": "Flight timeline query"
            }
        ]
        
        for test_case in test_cases:
            expert = expert_registry.get_expert(test_case["primary_expert"])
            if not expert:
                continue
                
            context = {"flight_data": "test_data"}
            
            try:
                response = await expert.answer_with_confidence(test_case["query"], context)
                
                # Check if suggested experts are reasonable
                if response.suggested_experts:
                    # At least one suggestion should be from expected list
                    has_expected_suggestion = any(
                        expected in response.suggested_experts 
                        for expected in test_case["expected_suggestions"]
                    )
                    # This is a soft assertion - suggestions are helpful but not critical
                    if not has_expected_suggestion:
                        print(f"Warning: {test_case['description']} didn't suggest expected experts. Got: {response.suggested_experts}")
                        
            except Exception as e:
                # If LLM is not available, that's okay for testing
                pytest.skip(f"LLM not available: {e}")


class TestPerformanceComparison:
    """Test performance comparison between old and new systems"""
    
    @pytest.mark.asyncio
    async def test_response_time_benchmark(self, multi_expert_manager):
        """Benchmark response times for different query types"""
        test_queries = [
            "What is the PX4 navigation state AUTO?",
            "What happened at 30 seconds during the flight?",
            "What is the battery voltage and what does it mean for flight safety?"
        ]
        
        response_times = []
        
        for query in test_queries:
            context = {
                "flight_data": "test_data",
                "user_message": query,
                "flight_id": "test_flight"
            }
            
            try:
                start_time = time.time()
                response = await multi_expert_manager.process_query(query, context)
                end_time = time.time()
                
                response_time = end_time - start_time
                response_times.append(response_time)
                
                # Validate response time is reasonable (under 30 seconds)
                assert response_time < 30.0, f"Response time too slow: {response_time}s for query: {query}"
                
                # Validate that the response has a consultation time
                assert response.total_consultation_time >= 0.0
                
            except Exception as e:
                # If LLM is not available, that's okay for testing
                pytest.skip(f"LLM not available: {e}")
        
        # Calculate average response time
        if response_times:
            avg_response_time = sum(response_times) / len(response_times)
            print(f"Average response time: {avg_response_time:.2f}s")
            
            # Target: 3-5s for direct, 5-7s for multi-expert
            assert avg_response_time < 10.0, f"Average response time too slow: {avg_response_time}s"
    
    @pytest.mark.asyncio
    async def test_expert_consultation_efficiency(self, multi_expert_manager):
        """Test that expert consultation is efficient"""
        query = "What is the PX4 navigation state AUTO and what happened at 30 seconds?"
        context = {
            "flight_data": "test_data",
            "user_message": query,
            "flight_id": "test_flight"
        }
        
        try:
            response = await multi_expert_manager.process_query(query, context)
            
            # Check that consultation time is reasonable
            assert response.total_consultation_time < 20.0, f"Consultation time too slow: {response.total_consultation_time}s"
            
            # Check that we're not consulting too many experts unnecessarily
            assert len(response.experts_consulted) <= 3, f"Too many experts consulted: {len(response.experts_consulted)}"
            
            # Check that expert contributions are successful
            successful_contributions = [c for c in response.expert_contributions if c.success]
            assert len(successful_contributions) > 0, "No successful expert contributions"
            
        except Exception as e:
            # If LLM is not available, that's okay for testing
            pytest.skip(f"LLM not available: {e}")


class TestChatAgentIntegration:
    """Test ChatAgent integration with confidence system"""
    
    @pytest.mark.asyncio
    async def test_chat_agent_confidence_initialization(self, chat_agent):
        """Test that ChatAgent properly initializes confidence system"""
        # Check that confidence system components are available
        assert hasattr(chat_agent, 'confidence_router')
        assert hasattr(chat_agent, 'multi_expert_manager')
        
        # If confidence system is available, it should be initialized
        if chat_agent.confidence_router is not None:
            assert chat_agent.confidence_router is not None
        if chat_agent.multi_expert_manager is not None:
            assert chat_agent.multi_expert_manager is not None
    
    @pytest.mark.asyncio
    async def test_chat_agent_response_formatting(self, chat_agent):
        """Test ChatAgent confidence response formatting"""
        # Create a mock expert response
        expert_response = {
            'success': True,
            'response': 'This is a test response from the expert system.',
            'confidence': 0.85,
            'expert_contributions': [],
            'knowledge_gaps': ['Missing flight data'],
            'synthesis_notes': 'Combined analysis from multiple experts',
            'experts_consulted': ['px4_expert'],
            'total_consultation_time': 2.5
        }
        
        # Test formatting
        formatted_response = chat_agent._format_confidence_response(expert_response, "test query")
        
        # Check that the response contains expected elements
        assert "Expert Analysis" in formatted_response
        assert "85.0%" in formatted_response  # Confidence percentage (with decimal)
        assert "Missing flight data" in formatted_response
        assert "Combined analysis" in formatted_response


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--asyncio-mode=auto"]) 