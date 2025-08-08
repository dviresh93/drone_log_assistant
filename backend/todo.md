# TODO: Smart Conversational Retries & MCP Implementation

*Generated from: plan.md*  
*Updated: January 2025*

---

## 🚀 **PHASE 1: Smart Conversational Retries** (HIGH Priority)
*Duration: 2-3 days*

### **Task 1.1: Response Completeness Analyzer**
**File**: `backend/modules/experts/response_analyzer.py` (NEW)

**Implementation Details:**
```python
@dataclass
class ResponseCompleteness:
    complete: bool
    missing_aspects: List[str]
    partial_info: str
    confidence: float

class LLMResponseAnalyzer:
    def __init__(self, llm_client):
        self.llm_client = llm_client
        
    async def analyze_completeness(self, expert_response: str, user_query: str) -> ResponseCompleteness
    async def generate_follow_up_questions(self, partial_response: str, user_query: str) -> List[str]
    def parse_analysis(self, llm_analysis: str) -> ResponseCompleteness
    def parse_questions(self, llm_questions: str) -> List[str]
```

**Expected Output:**
- [ ] `LLMResponseAnalyzer` using your existing Ollama LLM client
- [ ] LLM-based completeness analysis (not hardcoded rules)
- [ ] Intelligent follow-up question generation using LLM
- [ ] JSON parsing utilities for LLM responses
- [ ] Unit tests with mock LLM responses covering aviation query types

**Acceptance Criteria:**
- Uses LLM to determine response completeness (no hardcoded rules)
- Generates contextually relevant follow-up questions
- Aviation domain-specific question generation
- Integrates with existing Ollama client in your architecture

---

### **Task 1.2: Smart Consultation Manager**
**File**: `backend/modules/experts/smart_consultation_manager.py` (NEW)

**Implementation Details:**
```python
class SmartConsultationManager:
    async def consult_with_intelligence(self, expert, query: str, context: Dict) -> ConsultationResult
    def handle_expert_failure(self, result: Dict) -> ConsultationResult

@dataclass
class CompleteConsultationResult:
    response: str
    complete: bool = True
    confidence: float

@dataclass  
class PartialConsultationResult:
    partial_response: str
    follow_up_questions: List[str]
    missing_aspects: List[str]
    complete: bool = False
```

**Expected Output:**
- [ ] Single intelligent consultation (no blind retries)
- [ ] Completeness analysis integration
- [ ] Two result types: Complete vs Partial
- [ ] Error handling for expert failures
- [ ] Integration tests with mock expert responses

**Acceptance Criteria:**
- Single expert call instead of 3 retry attempts
- Returns appropriate result type based on completeness analysis
- Handles expert unavailability gracefully

---

### **Task 1.3: Conversational Response Templates** 
**File**: `backend/modules/templates/conversational_templates.py` (NEW)

**Implementation Details:**
```python
class ConversationalTemplate:
    @staticmethod
    def format_partial_response(partial_result: PartialConsultationResult) -> str
    
    @staticmethod
    def format_questions(questions: List[str]) -> str
    
    @staticmethod
    def format_complete_response(result: CompleteConsultationResult) -> str
```

**Expected Output:**
- [ ] Template for partial responses with follow-up questions
- [ ] Professional formatting for aviation users
- [ ] Clear indication of what expert found vs what's needed
- [ ] Examples for each template type

**Acceptance Criteria:**
- Templates are professional and aviation-appropriate
- Clear distinction between found information and missing aspects
- User-friendly question formatting with bullet points

---

### **Task 1.4: Chat Agent Integration**
**File**: `backend/modules/agents/chat_agent.py` (UPDATE existing)

**Implementation Details:**
```python
# REMOVE old imports
# from modules.experts.consultation_manager import ConsultationManager

# ADD new imports
from modules.experts.smart_consultation_manager import SmartConsultationManager
from modules.templates.conversational_templates import ConversationalTemplate

class ChatAgent:
    def __init__(self):
        # REPLACE: self.consultation_manager = ConsultationManager()
        self.smart_consultation = SmartConsultationManager()
    
    # UPDATE: _consult_expert method
    async def _consult_expert(self, query: str, context: Dict) -> Dict
```

**Expected Output:**
- [ ] Removed `ConsultationManager` usage
- [ ] Integrated `SmartConsultationManager`  
- [ ] Updated expert consultation flow in `process_message_stream`
- [ ] Conversational template integration
- [ ] Backward compatibility maintained

**Acceptance Criteria:**
- Chat agent uses new smart consultation approach
- Streaming responses work with new templates
- No breaking changes to existing API
- Integration tests pass

---

### **Task 1.5: Remove Old Consultation Logic**
**Files**: Multiple files to clean up

**Implementation Details:**
- [ ] **DELETE**: `backend/modules/experts/consultation_manager.py` 
- [ ] **UPDATE**: Remove imports in `px4_expert.py`
- [ ] **UPDATE**: Remove consultation_manager references in `chat_agent.py`
- [ ] **TEST**: Ensure no broken imports

**Expected Output:**
- [ ] Old blind retry system completely removed
- [ ] No unused imports or references
- [ ] All tests pass after cleanup
- [ ] Code coverage maintained

**Acceptance Criteria:**
- No trace of old 3-attempt retry logic
- Clean codebase without unused files
- All existing functionality preserved

---

## 📊 **PHASE 1 SUCCESS METRICS**

| Metric | Current | Target | Test Method |
|--------|---------|---------|-------------|
| **Response Time** | 9-15 seconds | 3-5 seconds | Performance testing |
| **User Wait Time** | 3 failed attempts | 1 smart attempt | User experience testing |
| **Success Rate** | ~30% | 80% | Query success analysis |
| **Transparency** | Hidden failures | Clear communication | User feedback |

---

## 🔬 **PHASE 2: Proper MCP Implementation** (MEDIUM Priority)
*Duration: 1-2 weeks | Dependencies: Phase 1 complete*

### **Task 2.1: Real MCP Server Implementation**
**File**: `px4_agent/px4_mcp_server.py` (COMPLETE REWRITE)

**Implementation Details:**
```python
# Install MCP SDK: pip install mcp-sdk
from mcp.server import MCPServer, Tool, ToolResult
from mcp.types import TextContent, ImageContent

class PX4MCPServer(MCPServer):
    async def list_tools(self) -> List[Tool]
    async def call_tool(self, name: str, arguments: dict) -> ToolResult
```

**Expected Output:**
- [ ] Real MCP protocol implementation (not HTTP wrapper)
- [ ] Tool schema definitions with input/output validation
- [ ] Integration with existing `EnhancedPX4ChatBot`
- [ ] Health check endpoints
- [ ] MCP protocol compliance testing

**Acceptance Criteria:**
- Passes MCP protocol validation tests
- Dynamic tool discovery works
- Schema validation for all inputs/outputs
- Compatible with standard MCP clients

---

### **Task 2.2: MCP Client Upgrade**
**File**: `backend/modules/mcp/mcp_client.py` (MAJOR UPDATE)

**Implementation Details:**
```python
# Use real MCP client library
from mcp.client import MCPClient as BaseMCPClient

class MCPClient(BaseMCPClient):
    async def discover_tools(self) -> List[Tool]
    async def call_tool_with_validation(self, tool_name: str, arguments: dict) -> ToolResult
    def validate_input(self, arguments: dict, schema: dict)
    def validate_output(self, result: ToolResult, schema: dict)
```

**Expected Output:**
- [ ] Real MCP protocol client (replace HTTP client)
- [ ] Dynamic tool discovery capability
- [ ] Input/output schema validation
- [ ] Connection health monitoring
- [ ] Retry logic with exponential backoff

**Acceptance Criteria:**
- Communicates using MCP protocol (not HTTP JSON)
- Automatic tool discovery from server
- Schema validation prevents invalid requests
- Robust error handling and recovery

---

### **Task 2.3: Tool Registry Enhancement**
**File**: `backend/modules/mcp/tool_registry.py` (UPDATE existing)

**Implementation Details:**
```python
class ToolRegistry:
    async def discover_and_register_tools(self, mcp_client: MCPClient)
    def get_tools_for_llm(self) -> str
    def validate_tool_availability(self) -> Dict[str, bool]
```

**Expected Output:**
- [ ] Dynamic tool registration from MCP discovery
- [ ] LLM-formatted tool descriptions
- [ ] Tool availability monitoring
- [ ] Tool capability caching
- [ ] Multiple server support

**Acceptance Criteria:**
- Automatically discovers new tools when servers start
- Provides rich tool descriptions for LLM selection
- Monitors tool health and availability
- Supports multiple MCP servers

---

### **Task 2.4: Docker Configuration Update**
**File**: `docker-compose.yml` (UPDATE)

**Implementation Details:**
```yaml
px4-agent:
  build: ./px4_agent
  command: ["python", "px4_mcp_server.py"]  # Use real MCP server
  environment:
    - MCP_PROTOCOL=true
    - MCP_PORT=8080
```

**Expected Output:**
- [ ] Container runs real MCP server (not HTTP API)
- [ ] Environment variables for MCP configuration
- [ ] Health check updates for MCP protocol
- [ ] Network configuration for MCP communication

**Acceptance Criteria:**
- px4-agent container runs MCP protocol server
- Backend can connect using MCP client
- Health checks work with new protocol
- No breaking changes to existing deployment

---

## 🌐 **PHASE 3: Multi-Expert Architecture** (LOW Priority)  
*Duration: 2-3 weeks | Dependencies: Phase 2 complete*

### **Task 3.1: Expert Interface Specification**
**File**: `backend/modules/experts/expert_interface.py` (NEW)

**Implementation Details:**
```python
from abc import ABC, abstractmethod

class ExpertInterface(ABC):
    @abstractmethod
    async def process_query(self, query: str, context: Dict) -> ExpertResult
    
    @abstractmethod
    def get_capabilities(self) -> List[str]
    
    @abstractmethod  
    def can_handle_query(self, query: str) -> float  # Confidence 0-1

@dataclass
class ExpertResult:
    response: str
    confidence: float
    sources: List[str]
    expert_name: str
```

**Expected Output:**
- [ ] Standard interface for all experts
- [ ] Result format specification
- [ ] Capability definition structure
- [ ] Query confidence scoring
- [ ] Documentation with examples

**Acceptance Criteria:**
- All experts implement common interface
- Consistent result format across experts
- Clear capability definitions
- Confidence scoring works reliably

---

### **Task 3.2: ArduPilot Expert Implementation**
**File**: `ardupilot_agent/ardupilot_mcp_server.py` (NEW)

**Implementation Details:**
```python
class ArduPilotMCPServer(MCPServer):
    def __init__(self):
        super().__init__("ardupilot-agent", "1.0.0")
        self.ardupilot_expert = ArduPilotExpert()
    
    async def list_tools(self) -> List[Tool]:
        return [
            Tool(name="ardupilot_query", description="ArduPilot firmware expert", ...)
        ]
```

**Expected Output:**
- [ ] Complete ArduPilot expert MCP server
- [ ] ArduPilot knowledge base
- [ ] Vector database for ArduPilot codebase
- [ ] Integration with existing architecture
- [ ] Docker container configuration

**Acceptance Criteria:**
- ArduPilot expert provides accurate technical responses
- Properly identifies ArduPilot-specific queries
- Integrates seamlessly with existing chat agent
- Docker deployment works correctly

---

### **Task 3.3: Multi-Expert Manager**
**File**: `backend/modules/experts/multi_expert_manager.py` (NEW)

**Implementation Details:**
```python
class MultiExpertManager:
    async def consult_best_experts(self, query: str, context: Dict) -> MultiExpertResult
    def synthesize_responses(self, expert_results: List[ExpertResult], query: str) -> SynthesizedResponse
    def resolve_conflicts(self, conflicting_results: List[ExpertResult]) -> ExpertResult

class ExpertSelector:
    async def select_experts(self, query: str, available_experts: List[Expert]) -> List[Expert]
```

**Expected Output:**
- [ ] Intelligent expert selection using LLM
- [ ] Parallel consultation capability
- [ ] Response synthesis algorithms
- [ ] Conflict resolution logic
- [ ] Performance optimization

**Acceptance Criteria:**
- LLM correctly selects relevant experts for queries
- Parallel consultations improve response time
- Synthesized responses are coherent and comprehensive
- Conflicts are resolved intelligently

---

## 🧪 **Testing Requirements**

### **Phase 1 Testing**
- [ ] **Unit Tests**: Response analyzer with 10+ test cases
- [ ] **Integration Tests**: Chat agent with smart consultation 
- [ ] **Performance Tests**: Response time improvement validation
- [ ] **User Tests**: A/B test conversational vs blind retries

### **Phase 2 Testing**
- [ ] **Protocol Tests**: MCP compliance validation
- [ ] **Schema Tests**: Input/output validation edge cases
- [ ] **Discovery Tests**: Dynamic tool registration scenarios
- [ ] **Health Tests**: Server availability monitoring

### **Phase 3 Testing**  
- [ ] **Multi-Expert Tests**: Parallel consultation accuracy
- [ ] **Synthesis Tests**: Response combination quality
- [ ] **Conflict Tests**: Expert disagreement handling
- [ ] **Performance Tests**: Multi-expert response times

---

## 📋 **Action Items by Priority**

### **Immediate (This Week)**
- [ ] Task 1.1: Implement `ResponseAnalyzer` with basic completeness logic
- [ ] Task 1.2: Create `SmartConsultationManager` with single-attempt consultation
- [ ] Task 1.3: Build conversational response templates

### **Short Term (Next Week)**  
- [ ] Task 1.4: Integrate smart consultation into `ChatAgent`
- [ ] Task 1.5: Remove old consultation manager and blind retry logic
- [ ] Phase 1 testing and validation

### **Medium Term (2-3 Weeks)**
- [ ] Task 2.1: Implement real MCP server protocol
- [ ] Task 2.2: Upgrade MCP client to use proper protocol  
- [ ] Task 2.3: Enhance tool registry for dynamic discovery

### **Long Term (1+ Month)**
- [ ] Task 3.1: Design multi-expert interface specification
- [ ] Task 3.2: Implement ArduPilot expert
- [ ] Task 3.3: Build multi-expert consultation manager

---

## 🎯 **Definition of Done**

### **Phase 1 Complete When:**
- [ ] Response time reduced from 9-15s to 3-5s
- [ ] Success rate improved from ~30% to 80%
- [ ] Users receive conversational follow-ups instead of failures
- [ ] All existing chat functionality preserved
- [ ] Performance metrics validate improvements

### **Phase 2 Complete When:**
- [ ] Real MCP protocol implementation passes compliance tests
- [ ] Dynamic tool discovery works reliably  
- [ ] Schema validation prevents invalid requests/responses
- [ ] Easy to add new expert servers

### **Phase 3 Complete When:**
- [ ] Multiple experts (PX4, ArduPilot) working together
- [ ] LLM intelligently routes queries to best experts
- [ ] Response synthesis provides coherent combined insights
- [ ] Conflict resolution handles expert disagreements

---

*This todo list provides concrete implementation details and expected outputs for transforming blind retries into intelligent conversational responses and building proper MCP architecture for multi-expert aviation platform.*