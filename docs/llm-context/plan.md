# Implementation Plan: Single-Pass Expert Self-Assessment

**PURPOSE**: [ARCHIVED] Detailed implementation planning with phase breakdowns and technical requirements  
**USAGE**: Historical reference for implementation methodology and technical specifications  
**AUDIENCE**: Developers implementing similar expert systems or understanding this project's approach  
**STATUS**: Archive - Read only, planning phase completed  

*Updated: January 2025 - Ready for Development*  
*Based on: Completed smart consultation system and MCP architecture*

## 🎯 **OBJECTIVE**

Implement confidence-based expert self-assessment system where experts evaluate their own responses and intelligently route knowledge gaps to other experts.

## 📋 **REMAINING IMPLEMENTATION PHASES**

---

## **PHASE 1: Confidence-Based Expert Foundation** 
*Priority: HIGH | Duration: 1 week*

### **1.1 Create ConfidenceBasedExpert Base Class**
**File**: `backend/modules/experts/confidence_expert.py` (NEW)

```python
@dataclass
class ConfidenceResponse:
    answer: str
    overall_confidence: float  # 0.0-1.0
    knowledge_gaps: List[str]
    suggested_experts: List[str]
    reasoning: str
    expert_name: str

class ConfidenceBasedExpert(ABC):
    @abstractmethod
    async def answer_with_confidence(self, query: str, context: dict) -> ConfidenceResponse:
        """Expert provides answer + self-assessment in single LLM call"""
        pass
    
    def _build_confidence_prompt(self, query: str, context: dict) -> str:
        """Build prompt that includes self-assessment instructions"""
        pass
    
    def _parse_confidence_response(self, llm_response: str) -> ConfidenceResponse:
        """Parse LLM response to extract confidence metrics"""
        pass
```

### **1.2 Create Confidence Router**
**File**: `backend/modules/experts/confidence_router.py` (NEW)

```python
@dataclass 
class RoutingDecision:
    decision_type: str  # "direct", "multi_expert", "partial"
    response: str
    additional_experts: List[str] = None
    confidence: float = 0.0

class ConfidenceRouter:
    def route_response(self, response: ConfidenceResponse, query: str) -> RoutingDecision:
        if response.overall_confidence >= 0.75:
            return RoutingDecision("direct", response.answer, confidence=response.overall_confidence)
        elif response.suggested_experts:
            return RoutingDecision("multi_expert", response.answer, 
                                 additional_experts=response.suggested_experts,
                                 confidence=response.overall_confidence)
        else:
            return RoutingDecision("partial", response.answer, confidence=response.overall_confidence)
```

### **1.3 Update PX4Expert**
**File**: `backend/modules/experts/px4_expert.py` (UPDATE)

```python
class PX4Expert(ConfidenceBasedExpert):
    async def answer_with_confidence(self, query: str, context: dict) -> ConfidenceResponse:
        # Build prompt with confidence assessment instructions
        prompt = self._build_px4_confidence_prompt(query, context)
        
        # Get LLM response with self-assessment
        llm_response = await self.llm_client.generate_response(prompt)
        
        # Parse confidence metrics
        return self._parse_confidence_response(llm_response)
```

---

## **PHASE 2: Log Expert Implementation**
*Priority: HIGH | Duration: 1 week*

### **2.1 Create LogExpert Class**
**File**: `backend/modules/experts/log_expert.py` (NEW)

```python
class LogExpert(ConfidenceBasedExpert):
    def __init__(self, base_module: BaseLogParserModule):
        self.base_module = base_module
        self.llm_client = OllamaClient()
        self.expert_name = "log_expert"
    
    async def answer_with_confidence(self, query: str, context: dict) -> ConfidenceResponse:
        # Extract flight context from BaseLogParserModule
        flight_context = self._extract_flight_context()
        
        # Build log-specific prompt with flight data
        prompt = self._build_log_confidence_prompt(query, flight_context)
        
        # Generate response with self-assessment
        llm_response = await self.llm_client.generate_response(prompt)
        
        return self._parse_confidence_response(llm_response)
    
    def _extract_flight_context(self) -> dict:
        """Extract comprehensive flight data from BaseLogParserModule"""
        return {
            'vehicle_info': {
                'firmware_version': self.base_module.ulog_config.get('firmware_version'),
                'vehicle_type': self.base_module.ulog_config.get('vehicle_type'),
                'is_blue': self.base_module.is_blue
            },
            'motion_analysis': {
                'hover_timestamps': self.base_module.hover_ts,
                'movement_timestamps': self.base_module.vehicle_motion_ts,
                'fast_forward_periods': self.base_module.fastforward_ts
            },
            'health_status': self.base_module.process_log_review_result,
            'validation_results': self.base_module.validation_results
        }
```

### **2.2 Update Expert Registry**
**File**: `backend/modules/experts/expert_registry.py` (UPDATE)

```python
class ExpertRegistry:
    def __init__(self, base_module: BaseLogParserModule = None):
        self.experts = {
            'px4_expert': PX4Expert(),
            'log_expert': LogExpert(base_module) if base_module else None
        }
    
    def get_expert(self, expert_name: str) -> ConfidenceBasedExpert:
        return self.experts.get(expert_name)
    
    def route_to_experts(self, expert_names: List[str]) -> List[ConfidenceBasedExpert]:
        return [self.experts[name] for name in expert_names if name in self.experts]
```

---

## **PHASE 3: Multi-Expert Collaboration**
*Priority: MEDIUM | Duration: 1 week*

### **3.1 Create Multi-Expert Manager**
**File**: `backend/modules/experts/multi_expert_manager.py` (NEW)

```python
class MultiExpertManager:
    def __init__(self, expert_registry: ExpertRegistry, confidence_router: ConfidenceRouter):
        self.expert_registry = expert_registry
        self.confidence_router = confidence_router
    
    async def consult_multiple_experts(self, primary_response: ConfidenceResponse, 
                                     query: str, context: dict) -> str:
        """Consult additional experts based on primary expert's suggestions"""
        
        additional_experts = self.expert_registry.route_to_experts(
            primary_response.suggested_experts
        )
        
        # Parallel consultation with additional experts
        expert_responses = await asyncio.gather(*[
            expert.answer_with_confidence(query, context) 
            for expert in additional_experts
        ])
        
        # Synthesize responses
        return self._synthesize_responses(primary_response, expert_responses, query)
    
    def _synthesize_responses(self, primary: ConfidenceResponse, 
                            additional: List[ConfidenceResponse], query: str) -> str:
        """Combine insights from multiple experts"""
        # Implementation for response synthesis
        pass
```

### **3.2 Integrate with ChatAgent**
**File**: `backend/modules/agents/chat_agent.py` (UPDATE)

```python
class ChatAgent:
    def __init__(self):
        # Replace existing consultation with confidence-based system
        self.expert_registry = ExpertRegistry()
        self.confidence_router = ConfidenceRouter()
        self.multi_expert_manager = MultiExpertManager(
            self.expert_registry, self.confidence_router
        )
    
    async def process_message_stream(self, user_message: str, flight_id: Optional[str] = None):
        # Determine primary expert (PX4 vs Log based on query type)
        primary_expert = self._select_primary_expert(user_message, flight_id)
        
        # Get confidence-based response
        expert_response = await primary_expert.answer_with_confidence(
            user_message, context
        )
        
        # Route based on confidence
        routing_decision = self.confidence_router.route_response(expert_response, user_message)
        
        if routing_decision.decision_type == "direct":
            # High confidence - return directly
            yield {"chunk": routing_decision.response, "confidence": routing_decision.confidence}
            
        elif routing_decision.decision_type == "multi_expert":
            # Low confidence - consult additional experts
            synthesized_response = await self.multi_expert_manager.consult_multiple_experts(
                expert_response, user_message, context
            )
            yield {"chunk": synthesized_response, "confidence": routing_decision.confidence}
            
        else:
            # Partial response with knowledge gaps
            yield {"chunk": routing_decision.response, "confidence": routing_decision.confidence}
```

---

## **PHASE 4: Testing and Validation**
*Priority: HIGH | Duration: 3-5 days*

### **4.1 Unit Tests**
- `test_confidence_expert.py` - Test confidence response parsing
- `test_confidence_router.py` - Test routing decisions
- `test_log_expert.py` - Test flight context extraction
- `test_multi_expert_manager.py` - Test expert collaboration

### **4.2 Integration Tests**
- Test PX4Expert confidence assessment accuracy
- Test LogExpert with real flight data
- Test multi-expert collaboration scenarios
- Test ChatAgent integration end-to-end

### **4.3 Performance Testing**
- Compare response times: direct vs multi-expert
- Validate 75% confidence threshold effectiveness
- Test with various query complexity levels

---

## 🔄 **Implementation Timeline**

| Phase | Duration | Key Deliverables |
|-------|----------|------------------|
| **Phase 1** | 1 week | ConfidenceBasedExpert, ConfidenceRouter, Updated PX4Expert |
| **Phase 2** | 1 week | LogExpert with flight context, Expert registry updates |
| **Phase 3** | 1 week | Multi-expert collaboration, ChatAgent integration |
| **Phase 4** | 3-5 days | Testing, validation, performance optimization |

## 🎯 **Success Metrics**

| Metric | Current | Target |
|--------|---------|---------|
| **Response Time** | 5-8s | 3-5s (direct), 5-7s (multi-expert) |
| **Expert Authority** | External validation | Direct for >75% confidence |
| **Routing Intelligence** | Hardcoded rules | Expert-suggested routing |
| **User Experience** | Generic responses | Transparent confidence levels |

## 🔧 **Integration Points**

### **Use Existing Components**
- `OllamaClient` - LLM interface
- `BaseLogParserModule` - Flight data access
- `SmartConsultationManager` - Base consultation logic
- `MCP client/server` - Expert communication

### **Replace Components**
- Hardcoded confidence thresholds → Expert self-assessment
- External completeness analysis → Single-pass confidence evaluation
- Rule-based routing → Expert-suggested routing

### **Extend Components**
- Expert registry for multiple expert types
- Response templates for confidence-based responses
- Streaming interface for multi-expert collaboration
- CLEANUP COMPLETED: Context centralization done. NEXT FEATURE READY: Focus on specific fallback mechanism removal and LogExpert enhancements (not major overhaul) --target active

- Create additional specialized agents (PX4 agent, etc.) in backend/agents/ directory
