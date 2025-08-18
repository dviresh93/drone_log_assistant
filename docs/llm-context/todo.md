# TODO: Next Implementation Phase - Confidence-Based Expert System

*Updated: January 2025 - Ready for Development*

---

## 🎯 **HIGH PRIORITY TASKS**

### **WEEK 1: Confidence-Based Expert Foundation**

#### **Task 1.1: Create ConfidenceBasedExpert Base Class** ⚠️ **CRITICAL**
**File**: `backend/modules/experts/confidence_expert.py` (NEW)
**Estimated Time**: 2-3 days

**What to implement**:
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
    async def answer_with_confidence(self, query: str, context: dict) -> ConfidenceResponse
    
    def _build_confidence_prompt(self, query: str, context: dict) -> str
    def _parse_confidence_response(self, llm_response: str) -> ConfidenceResponse
```

**Key Requirements**:
- [ ] LLM prompt includes self-assessment instructions
- [ ] Parse confidence scores, knowledge gaps, and expert suggestions from LLM response
- [ ] Handle parsing errors gracefully with fallback confidence scores
- [ ] Include example prompt templates for PX4 and flight data domains

**Integration Point**: Uses existing `OllamaClient` from current system

---

#### **Task 1.2: Create ConfidenceRouter** ⚠️ **CRITICAL**
**File**: `backend/modules/experts/confidence_router.py` (NEW)
**Estimated Time**: 1 day

**What to implement**:
```python
@dataclass
class RoutingDecision:
    decision_type: str  # "direct", "multi_expert", "partial"
    response: str
    additional_experts: List[str] = None
    confidence: float = 0.0

class ConfidenceRouter:
    def route_response(self, response: ConfidenceResponse, query: str) -> RoutingDecision
```

**Decision Logic**:
- [ ] **≥75% confidence**: Return direct response
- [ ] **<75% confidence + suggested experts**: Route to multi-expert consultation  
- [ ] **<75% confidence + no suggestions**: Return partial response with knowledge gaps
- [ ] **Error handling**: Fallback to partial response on routing failures

---

#### **Task 1.3: Update PX4Expert to Use Confidence Protocol** ⚠️ **CRITICAL**
**File**: `backend/modules/experts/px4_expert.py` (UPDATE)
**Estimated Time**: 1-2 days

**What to implement**:
```python
class PX4Expert(ConfidenceBasedExpert):
    async def answer_with_confidence(self, query: str, context: dict) -> ConfidenceResponse:
        prompt = self._build_px4_confidence_prompt(query, context)
        llm_response = await self.llm_client.generate_response(prompt)
        return self._parse_confidence_response(llm_response)
```

**Requirements**:
- [ ] Replace existing `process_query` method with `answer_with_confidence`
- [ ] Create PX4-specific confidence prompt template
- [ ] Test with existing PX4 queries to ensure backward compatibility
- [ ] Update any code that calls `PX4Expert.process_query()` 

**Test Cases**:
- [ ] Technical queries (nav_state, parameters) should have >90% confidence
- [ ] Flight-specific queries should suggest log_expert
- [ ] Ambiguous queries should have <75% confidence with knowledge gaps

---

### **WEEK 2: Log Expert Implementation**

#### **Task 2.1: Create LogExpert Class** 🔧 **HIGH**
**File**: `backend/modules/experts/log_expert.py` (NEW)
**Estimated Time**: 3-4 days

**What to implement**:
```python
class LogExpert(ConfidenceBasedExpert):
    def __init__(self, base_module: BaseLogParserModule):
        self.base_module = base_module
        self.llm_client = OllamaClient()
    
    async def answer_with_confidence(self, query: str, context: dict) -> ConfidenceResponse:
        flight_context = self._extract_flight_context()
        prompt = self._build_log_confidence_prompt(query, flight_context)
        response = await self.llm_client.generate_response(prompt)
        return self._parse_confidence_response(response)
    
    def _extract_flight_context(self) -> dict:
        # Extract from BaseLogParserModule: vehicle info, motion analysis, health status
```

**Key Integration**:
- [ ] Extract flight data from existing `BaseLogParserModule`
- [ ] Access hover timestamps, vehicle motion data, health check results
- [ ] Handle cases where flight data is not available
- [ ] Create flight-specific prompt templates

**Test Cases**:
- [ ] Flight timeline queries ("What happened at 5:30?") should have >85% confidence
- [ ] Technical PX4 questions should suggest px4_expert
- [ ] Combined queries should have medium confidence with expert suggestions

---

#### **Task 2.2: Update Expert Registry** 🔧 **HIGH**
**File**: `backend/modules/experts/expert_registry.py` (UPDATE)
**Estimated Time**: 1 day

**What to implement**:
```python
class ExpertRegistry:
    def __init__(self, base_module: BaseLogParserModule = None):
        self.experts = {
            'px4_expert': PX4Expert(),
            'log_expert': LogExpert(base_module) if base_module else None
        }
    
    def get_expert(self, expert_name: str) -> ConfidenceBasedExpert
    def route_to_experts(self, expert_names: List[str]) -> List[ConfidenceBasedExpert]
```

**Requirements**:
- [ ] Support both PX4 and Log experts
- [ ] Handle cases where LogExpert is not available (no flight data loaded)
- [ ] Provide fallback when requested expert doesn't exist
- [ ] Thread-safe expert access for concurrent requests

---

### **WEEK 3: Multi-Expert Collaboration**

#### **Task 3.1: Create Multi-Expert Manager** 🔧 **MEDIUM**
**File**: `backend/modules/experts/multi_expert_manager.py` (NEW)
**Estimated Time**: 2-3 days

**What to implement**:
```python
class MultiExpertManager:
    async def consult_multiple_experts(self, primary_response: ConfidenceResponse, 
                                     query: str, context: dict) -> str:
        # Parallel consultation with additional experts
        # Response synthesis combining multiple expert insights
```

**Requirements**:
- [ ] Parallel expert consultation using asyncio.gather
- [ ] Intelligent response synthesis (not just concatenation)
- [ ] Context preservation across expert consultations
- [ ] Timeout handling for slow expert responses

---

#### **Task 3.2: Integrate with ChatAgent** ⚠️ **CRITICAL**
**File**: `backend/modules/agents/chat_agent.py` (UPDATE)
**Estimated Time**: 2-3 days

**What to implement**:
```python
class ChatAgent:
    def __init__(self):
        self.expert_registry = ExpertRegistry()
        self.confidence_router = ConfidenceRouter()
        self.multi_expert_manager = MultiExpertManager()
    
    async def process_message_stream(self, user_message: str, flight_id: Optional[str] = None):
        # Replace existing consultation flow with confidence-based routing
```

**Requirements**:
- [ ] Replace current `SmartConsultationManager` usage with confidence-based system
- [ ] Determine primary expert based on query type and flight data availability
- [ ] Stream responses with confidence indicators
- [ ] Maintain backward compatibility with existing WebSocket interface
- [ ] Update any integration tests that depend on old consultation flow

---

## 🧪 **TESTING REQUIREMENTS**

### **Unit Tests** (Create alongside each component)
- [ ] `test_confidence_expert.py` - Test base class and response parsing
- [ ] `test_confidence_router.py` - Test routing decision logic 
- [ ] `test_px4_expert.py` - Test PX4Expert confidence assessment
- [ ] `test_log_expert.py` - Test LogExpert flight context extraction
- [ ] `test_multi_expert_manager.py` - Test expert collaboration

### **Integration Tests** (Week 4)
- [ ] End-to-end confidence-based consultation flow
- [ ] PX4Expert + LogExpert collaboration scenarios
- [ ] ChatAgent streaming with confidence routing
- [ ] Performance comparison: old vs new system

### **Validation Tests** (Week 4)
- [ ] Confidence accuracy with real flight data
- [ ] 75% threshold effectiveness testing  
- [ ] Expert suggestion accuracy validation

---

## 🔧 **TECHNICAL NOTES**

### **Existing Components to Use**
- `OllamaClient` - LLM interface (already async-compatible)
- `BaseLogParserModule` - Flight data access
- `SmartConsultationManager` - Reference for integration patterns
- `ConversationalTemplate` - Response formatting

### **Existing Components to Replace**
- Hardcoded confidence thresholds in current consultation flow
- External completeness analysis (replaced by expert self-assessment)
- Rule-based expert selection (replaced by expert suggestions)

### **Critical Integration Points**
- [ ] **ChatAgent**: Replace consultation flow in `process_message_stream`
- [ ] **Expert Registry**: Update initialization in ChatAgent and any other consumers
- [ ] **Streaming Interface**: Maintain WebSocket compatibility for frontend
- [ ] **Error Handling**: Graceful fallback when confidence system fails

---

## 📊 **SUCCESS CRITERIA**

### **Week 1 Completion**
- [ ] PX4Expert returns confidence-based responses
- [ ] ConfidenceRouter makes correct routing decisions
- [ ] Integration tests pass for confidence protocol

### **Week 2 Completion**  
- [ ] LogExpert answers flight-specific queries with confidence
- [ ] Expert registry supports both expert types
- [ ] Cross-expert suggestions work correctly

### **Week 3 Completion**
- [ ] Multi-expert collaboration produces coherent responses
- [ ] ChatAgent uses confidence-based routing
- [ ] End-to-end system works with real flight data

### **Final Validation**
- [ ] Response times: 3-5s for direct, 5-7s for multi-expert
- [ ] 75%+ queries get direct responses (high confidence)
- [ ] User experience shows transparent confidence levels
- [ ] System handles all existing query types successfully

---

## 🚨 **RISKS & MITIGATION**

### **High Risk**
- **LLM confidence accuracy**: Test extensively with domain-specific queries
- **Response parsing errors**: Implement robust fallback parsing with regex patterns
- **Integration complexity**: Maintain backward compatibility throughout implementation

### **Medium Risk**  
- **Performance degradation**: Monitor response times during multi-expert consultation
- **Expert suggestion accuracy**: Validate expert routing decisions with test scenarios

### **Mitigation Strategies**
- [ ] Implement feature flags for gradual rollout
- [ ] Maintain existing consultation as fallback
- [ ] Add comprehensive logging for debugging confidence decisions
- [ ] Create rollback plan if performance degrades