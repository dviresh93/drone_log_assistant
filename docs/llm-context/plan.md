# Implementation Plan: Confidence-Based Agentic Expert System

*Plan Date: January 2025*  
*Based on: Agentic architecture analysis and confidence-based routing strategy*

## 🎯 **Objective**

Replace completeness analysis hardcoding with truly agentic confidence-based expert system where experts self-assess knowledge boundaries and route unknowns intelligently.

## 📋 **Three-Phase Implementation**

---

## **PHASE 1: Confidence-Based Expert Response Protocol** 
*Priority: HIGH | Duration: 3-5 days*

### **Current Problem**
- **Over-engineered completeness analysis**: LLM second-guesses expert responses
- **Hardcoded classification**: "Factual" vs "Diagnostic" query types
- **Loss of expert authority**: Perfect expert answers get "analyzed" for completeness
- **Poor scalability**: Every new expert type requires new hardcoded logic

### **Agentic Solution Architecture**
```
User Query → Expert Consultation → Confidence-Based Response Handling:
    ├─ High Confidence (≥90%) → Direct Expert Response (Trust Authority)
    ├─ Mixed Confidence → Structured Knowledge Map + Unknown Routing
    └─ Low Confidence → Clarification Questions + Context Requests

For Mixed Confidence:
Unknown Aspects → Contextual Routing → Other Experts → Synthesis → Complete Response
```

### **Technical Implementation**

#### **1.1 Confidence-Based Expert Response Protocol**
**File:** `backend/modules/experts/expert_interface.py` (NEW)

```python
@dataclass
class KnowledgeItem:
    """Individual piece of knowledge with confidence"""
    topic: str
    answer: str
    confidence: float  # 0.0-1.0
    sources: List[str] = None

@dataclass
class UnknownItem:
    """Knowledge gap that needs routing to other experts"""
    topic: str
    question: str
    context_hint: str  # Help route to appropriate expert
    urgency: float = 0.5  # How critical this is for complete answer

@dataclass
class ConfidenceBasedResponse:
    """Expert's self-assessed response with knowledge boundaries"""
    overall_confidence: float  # 0.0-1.0 for entire query
    
    # High confidence: Direct answer
    direct_answer: Optional[str] = None
    
    # Mixed confidence: Structured breakdown
    knowledge_map: Dict[str, KnowledgeItem] = None
    unknowns: Dict[str, UnknownItem] = None
    clarifications_needed: List[str] = None
    
    expert_name: str = "unknown"
    response_time: float = 0.0
    
    def is_direct_response(self) -> bool:
        """Should this be returned directly without further processing?"""
        return self.overall_confidence >= 0.9
    
    def needs_routing(self) -> bool:
        """Does this have unknowns that need routing to other experts?"""
        return bool(self.unknowns and len(self.unknowns) > 0)
    
    def needs_clarification(self) -> bool:
        """Does this need clarification from the user?"""
        return bool(self.clarifications_needed and len(self.clarifications_needed) > 0)

class ConfidenceBasedExpert(ABC):
    """Enhanced expert interface with confidence-based responses"""
    
    @abstractmethod
    async def process_query_with_confidence(self, query: str, context: Dict) -> ConfidenceBasedResponse:
        """
        Process query and return confidence-based response that includes:
        1. Overall confidence in ability to answer
        2. Direct answer if confident
        3. Knowledge breakdown with per-item confidence if mixed
        4. Unknowns that need routing to other experts
        5. Clarifications needed from user
        """
        pass
    
    @abstractmethod
    def get_expert_domain(self) -> str:
        """Return expert's domain (px4, ardupilot, navigation, etc.)"""
        pass
    
    @abstractmethod
    def can_handle_unknown(self, unknown: UnknownItem) -> float:
        """Return confidence (0-1) in handling this unknown from another expert"""
        pass
```

#### **1.2 Agentic Consultation Manager**
**File:** `backend/modules/experts/agentic_consultation_manager.py` (NEW)

```python
class AgenticConsultationManager:
    """
    Handles confidence-based expert consultation with intelligent routing.
    NO hardcoded completeness analysis - experts self-assess knowledge boundaries.
    """
    
    def __init__(self, expert_registry: ExpertRegistry):
        self.expert_registry = expert_registry
        self.contextual_router = ContextualRouter()
        self.confidence_calibrator = ConfidenceCalibrator()
        
    async def consult_with_confidence(self, query: str, context: Dict) -> AgenticConsultationResult:
        """
        Agentic consultation that trusts expert self-assessment and routes unknowns intelligently.
        """
        # Find primary expert for this query
        primary_expert = self.expert_registry.find_primary_expert(query)
        if not primary_expert:
            return self._handle_no_expert_available(query)
        
        # Get expert's confidence-based response
        expert_response = await primary_expert.process_query_with_confidence(query, context)
        
        # Calibrate confidence based on expert's historical performance
        calibrated_confidence = self.confidence_calibrator.calibrate(
            primary_expert.get_expert_domain(), expert_response.overall_confidence
        )
        expert_response.overall_confidence = calibrated_confidence
        
        # Route based on expert's self-assessment
        if expert_response.is_direct_response():
            # Expert is confident - trust their authority
            return AgenticConsultationResult(
                response_type="direct",
                final_answer=expert_response.direct_answer,
                confidence=expert_response.overall_confidence,
                expert_sources=[primary_expert.get_expert_domain()]
            )
            
        elif expert_response.needs_routing():
            # Expert has unknowns - route to other experts
            return await self._handle_multi_expert_routing(expert_response, query, context)
            
        elif expert_response.needs_clarification():
            # Expert needs more context from user
            return AgenticConsultationResult(
                response_type="clarification_needed",
                partial_answer=self._format_knowledge_map(expert_response.knowledge_map),
                clarifications=expert_response.clarifications_needed,
                confidence=expert_response.overall_confidence
            )
        
        else:
            # Mixed confidence - present what expert knows
            return AgenticConsultationResult(
                response_type="partial_knowledge",
                partial_answer=self._format_knowledge_map(expert_response.knowledge_map),
                confidence=expert_response.overall_confidence,
                expert_sources=[primary_expert.get_expert_domain()]
            )
    
    async def _handle_multi_expert_routing(self, primary_response: ConfidenceBasedResponse, 
                                         original_query: str, context: Dict) -> AgenticConsultationResult:
        """
        Route unknowns to appropriate experts while preserving context.
        """
        routed_responses = {}
        dependency_tracker = DependencyTracker()
        
        for unknown_key, unknown_item in primary_response.unknowns.items():
            # Find expert capable of handling this unknown
            capable_expert = self.expert_registry.find_expert_for_unknown(unknown_item)
            
            if capable_expert and not dependency_tracker.would_create_loop(
                primary_response.expert_name, capable_expert.get_expert_domain(), original_query
            ):
                # Route with preserved context
                contextualized_query = f"""
                Original user query: {original_query}
                Specific aspect I need help with: {unknown_item.question}
                Context from {primary_response.expert_name}: {unknown_item.context_hint}
                """
                
                routed_response = await capable_expert.process_query_with_confidence(
                    contextualized_query, context
                )
                routed_responses[unknown_key] = routed_response
        
        # Synthesize primary knowledge + routed responses
        synthesized_answer = self._synthesize_multi_expert_response(
            primary_response, routed_responses, original_query
        )
        
        return AgenticConsultationResult(
            response_type="multi_expert_synthesis",
            final_answer=synthesized_answer,
            confidence=self._calculate_combined_confidence(primary_response, routed_responses),
            expert_sources=[primary_response.expert_name] + [
                resp.expert_name for resp in routed_responses.values()
            ]
        )
```

#### **1.3 Confidence Calibration & Loop Prevention**
**File:** `backend/modules/experts/confidence_calibrator.py` (NEW)

```python
class ConfidenceCalibrator:
    """
    Calibrates expert confidence scores based on historical performance.
    Prevents over-confident or under-confident experts from skewing routing decisions.
    """
    
    def __init__(self):
        # Expert-specific calibration factors based on historical performance
        self.expert_calibration = {
            "px4_expert": {
                "conservative_factor": 1.15,  # PX4 expert tends to be conservative
                "accuracy_history": 0.92,     # 92% historical accuracy
                "domain_confidence": {
                    "nav_state": 0.98,         # Very confident in nav_state queries
                    "parameters": 0.95,        # Very confident in parameter queries
                    "failsafe": 0.90,         # Good confidence in failsafe
                    "mission": 0.85           # Moderate confidence in mission logic
                }
            }
        }
    
    def calibrate_confidence(self, expert_domain: str, raw_confidence: float, 
                           query_topic: Optional[str] = None) -> float:
        """
        Calibrate expert confidence based on historical performance and query topic.
        """
        if expert_domain not in self.expert_calibration:
            return raw_confidence  # No calibration data available
        
        calibration_data = self.expert_calibration[expert_domain]
        
        # Apply conservative/optimistic factor
        adjusted_confidence = raw_confidence * calibration_data.get("conservative_factor", 1.0)
        
        # Apply topic-specific calibration if available
        if query_topic and query_topic in calibration_data.get("domain_confidence", {}):
            topic_factor = calibration_data["domain_confidence"][query_topic]
            adjusted_confidence = adjusted_confidence * topic_factor
        
        # Apply historical accuracy factor
        accuracy_factor = calibration_data.get("accuracy_history", 1.0)
        final_confidence = adjusted_confidence * accuracy_factor
        
        return min(1.0, max(0.0, final_confidence))  # Clamp to [0,1]

class DependencyTracker:
    """
    Prevents circular dependencies in expert routing.
    Tracks routing paths to detect potential loops.
    """
    
    def __init__(self):
        self.routing_graph = {}  # query_hash -> routing_path
        self.active_routings = set()  # Currently active routing chains
    
    def would_create_loop(self, from_expert: str, to_expert: str, query_hash: str) -> bool:
        """
        Check if routing from_expert -> to_expert would create a circular dependency.
        """
        routing_key = f"{query_hash}:{from_expert}->{to_expert}"
        
        if routing_key in self.active_routings:
            return True  # Direct loop detected
        
        # Check for indirect loops in routing graph
        return self._has_indirect_path(to_expert, from_expert, query_hash)
    
    def _has_indirect_path(self, start_expert: str, target_expert: str, query_hash: str) -> bool:
        """Check if there's an indirect path that would create a loop."""
        if query_hash not in self.routing_graph:
            return False
        
        visited = set()
        return self._dfs_path_exists(start_expert, target_expert, query_hash, visited)
    
    def record_routing(self, from_expert: str, to_expert: str, query_hash: str):
        """Record a routing decision for loop detection."""
        routing_key = f"{query_hash}:{from_expert}->{to_expert}"
        self.active_routings.add(routing_key)
        
        if query_hash not in self.routing_graph:
            self.routing_graph[query_hash] = []
        self.routing_graph[query_hash].append((from_expert, to_expert))
```

#### **1.4 Agentic Chat Agent Integration**
**File:** `backend/modules/agents/chat_agent.py` - UPDATE existing

```python
from modules.experts.agentic_consultation_manager import AgenticConsultationManager

class ChatAgent:
    def __init__(self):
        # Replace completeness analysis with confidence-based routing
        self.agentic_consultation = AgenticConsultationManager(self.expert_registry)
        
    async def process_message_stream(self, user_message: str, flight_id: Optional[str] = None):
        """
        Process user message with confidence-based expert routing.
        NO hardcoded query classification - let experts self-assess.
        """
        
        # Prepare flight context
        flight_context = self._prepare_flight_context(user_message, flight_id)
        
        # Use agentic consultation - experts determine their own boundaries
        consultation_result = await self.agentic_consultation.consult_with_confidence(
            user_message, flight_context
        )
        
        # Handle different response types based on expert confidence
        if consultation_result.response_type == "direct":
            # Expert was confident - trust their authority completely
            yield {
                "chunk": consultation_result.final_answer,
                "status": "direct_expert_response", 
                "confidence": consultation_result.confidence,
                "expert_sources": consultation_result.expert_sources,
                "complete": True,
                "optimization": "trusted_expert_authority"
            }
            
        elif consultation_result.response_type == "multi_expert_synthesis":
            # Multiple experts contributed - show synthesized response
            yield {
                "chunk": consultation_result.final_answer,
                "status": "multi_expert_synthesis",
                "confidence": consultation_result.confidence,
                "expert_sources": consultation_result.expert_sources,
                "complete": True,
                "optimization": "intelligent_expert_routing"
            }
            
        elif consultation_result.response_type == "clarification_needed":
            # Expert needs more context - ask user for specifics
            clarification_response = self._format_clarification_request(
                consultation_result.partial_answer,
                consultation_result.clarifications
            )
            yield {
                "chunk": clarification_response,
                "status": "clarification_needed",
                "confidence": consultation_result.confidence,
                "clarifications": consultation_result.clarifications,
                "complete": True,
                "optimization": "expert_guided_clarification"
            }
            
        elif consultation_result.response_type == "partial_knowledge":
            # Expert knows some things but not others
            partial_response = self._format_partial_knowledge(
                consultation_result.partial_answer,
                consultation_result.confidence
            )
            yield {
                "chunk": partial_response,
                "status": "partial_expert_knowledge",
                "confidence": consultation_result.confidence,
                "complete": True,
                "optimization": "transparent_knowledge_boundaries"
            }
            
        else:
            # Fallback to standard chat response
            for chunk in self._generate_standard_response(user_message, flight_context):
                yield chunk
    
    def _format_clarification_request(self, partial_answer: str, clarifications: List[str]) -> str:
        """Format expert's request for clarification in user-friendly way."""
        parts = [partial_answer, "", "To provide a more complete answer, could you clarify:"]
        for i, clarification in enumerate(clarifications, 1):
            parts.append(f"{i}. {clarification}")
        return "\n".join(parts)
    
    def _format_partial_knowledge(self, partial_answer: str, confidence: float) -> str:
        """Format expert's partial knowledge with transparency about limitations."""
        confidence_level = "High" if confidence >= 0.8 else "Medium" if confidence >= 0.5 else "Low"
        return f"{partial_answer}\n\n*Confidence Level: {confidence_level} ({confidence:.1%})*"
```

### **Expected Outputs - Phase 1**
- **Agentic Responses**: Experts self-determine knowledge boundaries (no hardcoding)
- **Expert Authority**: High-confidence responses (≥90%) returned directly without LLM analysis
- **Intelligent Routing**: Mixed-confidence responses route unknowns to appropriate experts  
- **Context Preservation**: Original query context maintained through expert routing chains
- **Loop Prevention**: Circular dependency detection prevents infinite expert routing
- **Performance**: 2-4 second responses for direct expert answers (vs 8-15 seconds with analysis)
- **Scalability**: New experts integrate without changing orchestration logic
- **User Experience**: Seamless single-bot experience with transparent knowledge boundaries

---

## **PHASE 2: Proper MCP Implementation**
*Priority: MEDIUM | Duration: 1-2 weeks*

### **Current Problem**
- HTTP JSON calls instead of MCP protocol
- Static tool registration 
- No schema validation
- Not scalable for multiple experts

### **Solution Architecture**
```
Chat Agent → MCP Client → [MCP Protocol] → MCP Server → Expert Dispatcher → 
    ├─ PX4 Expert
    ├─ ArduPilot Expert (future)
    └─ DroneCAN Expert (future)
```

### **Technical Implementation**

#### **2.1 Real MCP Server**
**File:** `px4_agent/px4_mcp_server.py` - COMPLETE REWRITE

```python
from mcp.server import MCPServer, Tool, ToolResult
from mcp.types import TextContent

class PX4MCPServer(MCPServer):
    def __init__(self):
        super().__init__("px4-agent", "1.0.0")
        self.px4_expert = self.initialize_px4_expert()
        
    async def list_tools(self) -> List[Tool]:
        return [
            Tool(
                name="px4_query",
                description="Query PX4 firmware and implementation details",
                input_schema={
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "PX4 technical question"},
                        "context": {"type": "object", "description": "Flight data context", "optional": True}
                    },
                    "required": ["query"]
                }
            )
        ]
        
    async def call_tool(self, name: str, arguments: dict) -> ToolResult:
        if name == "px4_query":
            response = await self.px4_expert.process_query(arguments["query"], arguments.get("context"))
            return ToolResult(
                content=[TextContent(text=response.response)],
                isError=False
            )
```

#### **2.2 MCP Client Upgrade**
**File:** `backend/modules/mcp/mcp_client.py` - MAJOR UPDATE

```python
from mcp.client import MCPClient as BaseMCPClient

class MCPClient(BaseMCPClient):
    def __init__(self, server_url: str):
        super().__init__()
        self.server_url = server_url
        
    async def discover_tools(self) -> List[Tool]:
        """Dynamic tool discovery using MCP protocol"""
        return await self.list_tools()
        
    async def call_tool_with_validation(self, tool_name: str, arguments: dict) -> ToolResult:
        """Call tool with schema validation"""
        tool = await self.get_tool(tool_name)
        
        # Validate input against schema
        self.validate_input(arguments, tool.input_schema)
        
        # Call tool
        result = await self.call_tool(tool_name, arguments)
        
        # Validate output
        self.validate_output(result, tool.output_schema)
        
        return result
```

#### **2.3 Tool Registry Enhancement**  
**File:** `backend/modules/mcp/tool_registry.py` - UPDATE

```python
class ToolRegistry:
    def __init__(self):
        self.tools: Dict[str, Tool] = {}
        
    async def discover_and_register_tools(self, mcp_client: MCPClient):
        """Dynamic tool discovery and registration"""
        discovered_tools = await mcp_client.discover_tools()
        
        for tool in discovered_tools:
            self.register_tool(tool)
            self.logger.info(f"Discovered and registered tool: {tool.name}")
            
    def get_tools_for_llm(self) -> str:
        """Format tools for LLM prompt"""
        tool_descriptions = []
        for tool in self.tools.values():
            tool_descriptions.append(f"- {tool.name}: {tool.description}")
        return "\n".join(tool_descriptions)
```

### **Expected Outputs - Phase 2**
- **Protocol Compliance**: Real MCP server with schema validation
- **Tool Discovery**: Automatic detection of available experts
- **Scalability**: Easy addition of new expert tools
- **Standardization**: Consistent interface across all experts

---

## **PHASE 3: Multi-Expert Architecture**
*Priority: LOW | Duration: 2-3 weeks*

### **Solution Architecture**
```
User Query → Chat Agent → LLM Tool Selection → Multiple Expert Consultation → Response Synthesis → User

Expert Pool:
├─ PX4 Expert (existing)
├─ ArduPilot Expert (new) 
├─ DroneCAN Expert (new)
└─ MAVLink Analyzer (new)
```

### **Technical Implementation**

#### **3.1 Expert Interface Specification**
**File:** `backend/modules/experts/expert_interface.py` (NEW)

```python
from abc import ABC, abstractmethod

class ExpertInterface(ABC):
    @abstractmethod
    async def process_query(self, query: str, context: Dict) -> ExpertResult:
        pass
        
    @abstractmethod
    def get_capabilities(self) -> List[str]:
        pass
        
    @abstractmethod
    def can_handle_query(self, query: str) -> float:  # Confidence 0-1
        pass

class ExpertResult:
    response: str
    confidence: float
    sources: List[str]
    expert_name: str
```

#### **3.2 Multi-Expert Consultation**
**File:** `backend/modules/experts/multi_expert_manager.py` (NEW)

```python
class MultiExpertManager:
    def __init__(self, expert_registry: ExpertRegistry):
        self.expert_registry = expert_registry
        self.llm_selector = ExpertSelector()
        
    async def consult_best_experts(self, query: str, context: Dict) -> MultiExpertResult:
        """Consult multiple experts and synthesize responses."""
        
        # LLM selects best experts for query
        selected_experts = await self.llm_selector.select_experts(query, self.expert_registry.get_all())
        
        # Parallel consultation
        expert_results = await asyncio.gather(*[
            expert.process_query(query, context) 
            for expert in selected_experts
        ])
        
        # Synthesize responses
        synthesized = self.synthesize_responses(expert_results, query)
        
        return MultiExpertResult(
            primary_response=synthesized.primary,
            supporting_evidence=synthesized.evidence,
            expert_sources=expert_results,
            confidence=synthesized.confidence
        )
```

### **Expected Outputs - Phase 3**
- **Multi-Expert Support**: ArduPilot, DroneCAN, MAVLink experts
- **Intelligent Routing**: LLM selects best experts for each query
- **Response Synthesis**: Combined insights from multiple experts
- **Conflict Resolution**: Handle disagreements between experts

---

## 🔄 **Implementation Timeline**

| Phase | Duration | Dependencies | Key Deliverables |
|-------|----------|--------------|------------------|
| **Phase 1** | 2-3 days | None | Smart conversational retries, better UX |
| **Phase 2** | 1-2 weeks | Phase 1 complete | Real MCP protocol, tool discovery |
| **Phase 3** | 2-3 weeks | Phase 2 complete | Multi-expert architecture |

## 🧪 **Testing Strategy**

### **Phase 1 Testing**
- **Unit Tests**: Response analyzer, question generation
- **Integration Tests**: Chat agent with smart consultation
- **User Testing**: Compare conversational vs blind retries

### **Phase 2 Testing**  
- **Protocol Tests**: MCP compliance validation
- **Schema Tests**: Input/output validation
- **Discovery Tests**: Dynamic tool registration

### **Phase 3 Testing**
- **Multi-Expert Tests**: Parallel consultation
- **Synthesis Tests**: Response combination logic
- **Conflict Tests**: Expert disagreement handling

## 📊 **Success Metrics**

| Metric | Current | Phase 1 Target | Phase 2 Target | Phase 3 Target |
|--------|---------|----------------|----------------|----------------|
| **Response Time** | 8-15s | 2-4s (direct), 4-6s (routed) | 2-4s | 3-5s |
| **Expert Authority** | LLM second-guesses | Trusted for high confidence | Full trust | Multi-expert synthesis |
| **Hardcoding Level** | High (query classification) | Zero (confidence-based) | Zero | Zero |
| **Routing Intelligence** | None | Context-preserving | Advanced | Predictive |
| **Expert Scalability** | 1 expert | 1+ experts | N experts | N experts |
| **Loop Prevention** | N/A | Implemented | Enhanced | Predictive |
| **User Experience** | Poor (blind retries) | Excellent (transparent) | Excellent | Outstanding |

## 🔧 **Risk Mitigation**

### **Phase 1 Risks**
- **Risk**: Expert confidence calibration inaccuracy across different experts
- **Mitigation**: Historical performance tracking and expert-specific calibration factors
- **Risk**: Circular dependency loops in expert routing causing infinite recursion  
- **Mitigation**: Dependency tracking with graph-based loop detection algorithms
- **Risk**: Context loss during multi-expert routing making responses incoherent
- **Mitigation**: Contextual routing that preserves original query and expert context in routing chains
- **Risk**: Over-fragmentation of complex queries leading to poor user experience
- **Mitigation**: Query complexity detection and intelligent synthesis of multi-expert responses

### **Phase 2 Risks**  
- **Risk**: MCP protocol complexity
- **Mitigation**: Use existing MCP libraries, reference implementations

### **Phase 3 Risks**
- **Risk**: Expert conflicts hard to resolve
- **Mitigation**: Clear expert specialization boundaries, confidence scoring

---

## 🎯 **Next Steps**

1. **Immediate**: Begin confidence-based expert protocol implementation
2. **Week 1**: Complete agentic consultation manager with routing intelligence
3. **Week 2**: Implement confidence calibration and loop prevention systems  
4. **Week 3**: Integrate with chat agent and remove hardcoded completeness analysis
5. **Week 4**: Testing and validation of expert authority and routing accuracy

## 🚀 **Revolutionary Change**

This plan **eliminates hardcoding** and creates a truly **agentic expert system** where:

- **Experts self-assess** their knowledge boundaries instead of LLM second-guessing
- **Confidence drives routing** instead of hardcoded query classification  
- **Context preservation** maintains coherence through expert routing chains
- **Loop prevention** ensures stable multi-expert interactions
- **Expert authority** is respected for high-confidence domain responses

**Result**: A scalable, intelligent system that trusts domain expertise while routing knowledge gaps intelligently - exactly what an agentic architecture should be.*