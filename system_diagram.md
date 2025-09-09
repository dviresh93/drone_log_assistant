# ULog Parser WebApp - System Architecture Documentation

## 🎯 System Overview

The ULog Parser WebApp is a sophisticated flight data analysis system that processes PX4 ULog files and provides AI-powered insights through an agentic architecture. The system combines real-time data processing, intelligent expert routing, and interactive chat capabilities to help users analyze drone flight data.

### Core Purpose
- **Flight Data Analysis**: Parse and analyze PX4 ULog files for drone flight data
- **Health Monitoring**: Perform 11+ automated health checks on flight data
- **AI-Powered Insights**: Provide intelligent analysis through confidence-based expert system
- **Interactive Chat**: Enable natural language queries about flight data
- **Real-time Processing**: Stream analysis results via WebSocket connections

---

## 🏗️ High-Level System Architecture

```mermaid
graph TB
    %% User Interface Layer
    subgraph "Frontend Layer (React)"
        UI[React App<br/>Port 3000]
        WS[WebSocket Client<br/>Socket.IO]
        Chat[Chat Interface<br/>Real-time Q&A]
        Upload[File Upload<br/>ULog Files]
        AI[AI Summary Display<br/>Streaming Results]
        Health[Health Check Tabs<br/>Pass/Fail Indicators]
    end
    
    %% API Gateway Layer
    subgraph "Backend Layer (Python Flask)"
        Gateway[ULog API Gateway<br/>Port 5000<br/>ulog_api_gateway.py]
        WSServer[Socket.IO Server<br/>Real-time Events]
        Routes[HTTP Routes<br/>REST API]
    end
    
    %% Session Management
    subgraph "Session Management"
        SSM[Simple Session Manager<br/>simple_session_manager.py]
        Executor[ThreadPool Executor<br/>Background Processing]
        Sessions[Flight Sessions<br/>State Management]
    end
    
    %% Agent System
    subgraph "Agent System (backend/agents/)"
        BaseAgent[Base Agent<br/>base_agent.py<br/>Lifecycle Management]
        SummaryAgent[Summary Agent<br/>AI Analysis Generation]
        ConfidenceChat[Confidence Chat Agent<br/>Expert Routing]
        AgenticChat[Agentic Chat Agent<br/>MCP Tool Discovery]
    end
    
    %% Expert System
    subgraph "Expert System (backend/modules/experts/)"
        ExpertRegistry[Expert Registry<br/>Auto-discovery]
        MultiExpert[Multi-Expert Manager<br/>Parallel Consultations]
        ConfidenceRouter[Confidence Router<br/>Expert Selection]
        PX4Expert[PX4 Expert<br/>MCP Integration]
        LogExpert[Log Expert<br/>Flight Data Analysis]
    end
    
    %% LLM Integration
    subgraph "LLM Integration"
        OllamaClient[Ollama Client<br/>Local LLM Interface]
        LLMLogger[LLM Logger<br/>Request Tracking]
        ThreadPoolMgr[Thread Pool Manager<br/>Concurrent Processing]
        Templates[Template Manager<br/>Prompt Templates]
    end
    
    %% Data Processing
    subgraph "Data Processing Pipeline"
        ULogParser[ULog Parser<br/>pyulog Integration]
        HealthChecks[Health Check System<br/>11+ Check Categories]
        ProcessCallback[Process ULog Callback<br/>Background Processing]
        BaseModule[Base Log Parser Module<br/>Data Container]
    end
    
    %% MCP Microservices
    subgraph "MCP Microservices"
        PX4Agent[PX4 Agent<br/>Port 8080<br/>Knowledge Base]
        LogAgent[Log Agent<br/>Port 8082<br/>Semantic Search]
        MCPServer[MCP Server<br/>Tool Discovery]
    end
    
    %% External Services
    subgraph "External Services"
        OllamaServer[Ollama Server<br/>Llama 3.2 Model]
        FileSystem[File System<br/>ULog Files & Logs]
    end
    
    %% Data Flow Connections
    UI -->|Upload ULog| Gateway
    Gateway -->|Create Session| SSM
    SSM -->|Process File| ProcessCallback
    ProcessCallback -->|Parse Data| ULogParser
    ULogParser -->|Health Analysis| HealthChecks
    HealthChecks -->|Results| BaseModule
    BaseModule -->|Store Results| SSM
    
    %% WebSocket Communication
    SSM <-->|Status Updates| WSServer
    WSServer <-->|Real-time Events| WS
    WS -->|Updates| UI
    
    %% AI Processing Flow
    SSM -->|Auto-trigger| SummaryAgent
    SummaryAgent -->|LLM Request| OllamaClient
    OllamaClient -->|API Call| OllamaServer
    OllamaServer -->|Streaming Response| OllamaClient
    OllamaClient -->|Stream Chunks| SummaryAgent
    SummaryAgent -->|WebSocket Events| WSServer
    
    %% Chat Flow
    Chat -->|User Message| Gateway
    Gateway -->|Route to Agent| ConfidenceChat
    ConfidenceChat -->|Expert Routing| MultiExpert
    MultiExpert -->|Consult Experts| PX4Expert
    MultiExpert -->|Consult Experts| LogExpert
    PX4Expert -->|MCP Call| PX4Agent
    LogExpert -->|MCP Call| LogAgent
    
    %% Template System
    Templates -->|Prompts| SummaryAgent
    Templates -->|Prompts| ConfidenceChat
    
    %% File Storage
    ULogParser <-->|Read/Write| FileSystem
    Gateway <-->|Logs| FileSystem
    
    %% Styling
    classDef frontend fill:#e1f5fe,stroke:#01579b,stroke-width:2px,color:#000000
    classDef backend fill:#f3e5f5,stroke:#4a148c,stroke-width:2px,color:#000000
    classDef agents fill:#e8f5e8,stroke:#1b5e20,stroke-width:2px,color:#000000
    classDef experts fill:#fff3e0,stroke:#e65100,stroke-width:2px,color:#000000
    classDef llm fill:#fce4ec,stroke:#880e4f,stroke-width:2px,color:#000000
    classDef mcp fill:#f1f8e9,stroke:#33691e,stroke-width:2px,color:#000000
    classDef external fill:#e0f2f1,stroke:#004d40,stroke-width:2px,color:#000000
    
    class UI,WS,Chat,Upload,AI,Health frontend
    class Gateway,WSServer,Routes,SSM,Executor,Sessions backend
    class BaseAgent,SummaryAgent,ConfidenceChat,AgenticChat agents
    class ExpertRegistry,MultiExpert,ConfidenceRouter,PX4Expert,LogExpert experts
    class OllamaClient,LLMLogger,ThreadPoolMgr,Templates llm
    class PX4Agent,LogAgent,MCPServer mcp
    class ULogParser,HealthChecks,ProcessCallback,BaseModule,OllamaServer,FileSystem external
```

---

## 🔄 Data Flow Architecture

### 1. File Upload and Processing Pipeline

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant Gateway
    participant SessionMgr
    participant ProcessCallback
    participant ULogParser
    participant HealthChecks
    participant WebSocket
    
    User->>Frontend: Upload ULog File
    Frontend->>Gateway: POST /api/upload
    Gateway->>SessionMgr: create_session(flight_id)
    SessionMgr->>SessionMgr: Store session state
    Gateway->>ProcessCallback: start_processing(flight_id, file_path)
    ProcessCallback->>ULogParser: parse_ulog_file()
    ULogParser->>ULogParser: Extract topics & data
    ULogParser->>HealthChecks: run_health_checks()
    
    loop For each health check
        HealthChecks->>HealthChecks: validate_data()
        HealthChecks->>HealthChecks: analyze_metrics()
        HealthChecks->>HealthChecks: generate_results()
    end
    
    HealthChecks->>SessionMgr: store_results()
    SessionMgr->>WebSocket: emit('processing_complete')
    WebSocket->>Frontend: Real-time update
    Frontend->>User: Display results
```

### 2. AI Analysis Pipeline

```mermaid
sequenceDiagram
    participant SessionMgr
    participant SummaryAgent
    participant OllamaClient
    participant OllamaServer
    participant WebSocket
    participant Frontend
    
    SessionMgr->>SummaryAgent: auto_trigger_summary()
    SummaryAgent->>SummaryAgent: prepare_context()
    SummaryAgent->>OllamaClient: generate_summary()
    OllamaClient->>OllamaServer: streaming_request()
    
    loop Streaming Response
        OllamaServer->>OllamaClient: response_chunk
        OllamaClient->>SummaryAgent: stream_chunk
        SummaryAgent->>WebSocket: emit('summary_stream')
        WebSocket->>Frontend: Real-time chunk
        Frontend->>Frontend: Append to display
    end
    
    OllamaServer->>OllamaClient: response_complete
    OllamaClient->>SummaryAgent: finalize_summary()
    SummaryAgent->>WebSocket: emit('summary_complete')
    WebSocket->>Frontend: Final update
```

### 3. Chat Interaction Flow

```mermaid
sequenceDiagram
    participant User
    participant Chat
    participant Gateway
    participant ConfidenceChat
    participant MultiExpert
    participant PX4Expert
    participant LogExpert
    participant MCPAgents
    
    User->>Chat: Ask question
    Chat->>Gateway: POST /api/chat
    Gateway->>ConfidenceChat: process_message()
    ConfidenceChat->>MultiExpert: process_query()
    MultiExpert->>ConfidenceRouter: route_query()
    ConfidenceRouter->>MultiExpert: routing_decision
    
    alt Direct Response
        MultiExpert->>PX4Expert: consult()
        PX4Expert->>MCPAgents: px4_query()
        MCPAgents->>PX4Expert: response
        PX4Expert->>MultiExpert: confidence_response
    else Multi-Expert Consultation
        MultiExpert->>PX4Expert: consult()
        MultiExpert->>LogExpert: consult()
        PX4Expert->>MCPAgents: px4_query()
        LogExpert->>MCPAgents: log_query()
        MCPAgents->>MultiExpert: combined_responses
    end
    
    MultiExpert->>ConfidenceChat: synthesized_response
    ConfidenceChat->>Chat: stream_response()
    Chat->>User: Display answer
```

---

## 🤖 Agentic System Architecture

### Agent Hierarchy and Responsibilities

```mermaid
graph TD
    BaseAgent[Base Agent<br/>base_agent.py<br/>- Lifecycle Management<br/>- Status Tracking<br/>- Error Handling<br/>- Threading Support]
    
    BaseAgent --> SummaryAgent[Summary Agent<br/>summary_agent.py<br/>- AI Summary Generation<br/>- Streaming Responses<br/>- Context Preparation<br/>- Template Integration]
    
    BaseAgent --> ConfidenceChat[Confidence Chat Agent<br/>chat_agent_confidence.py<br/>- Expert Routing<br/>- Confidence Assessment<br/>- Multi-Expert Coordination<br/>- Context Management]
    
    BaseAgent --> AgenticChat[Agentic Chat Agent<br/>agentic_chat_agent.py<br/>- MCP Tool Discovery<br/>- Direct Tool Calls<br/>- Advanced Routing<br/>- Tool Synthesis]
    
    %% Expert System
    ConfidenceChat --> ExpertRegistry[Expert Registry<br/>expert_registry.py<br/>- Auto-discovery<br/>- Expert Management<br/>- Capability Assessment]
    
    ExpertRegistry --> MultiExpert[Multi-Expert Manager<br/>multi_expert_manager.py<br/>- Parallel Consultations<br/>- Response Synthesis<br/>- Timeout Handling]
    
    MultiExpert --> ConfidenceRouter[Confidence Router<br/>confidence_router.py<br/>- Expert Selection<br/>- Routing Decisions<br/>- Confidence Thresholds]
    
    MultiExpert --> PX4Expert[PX4 Expert<br/>px4_expert.py<br/>- PX4 Knowledge<br/>- MCP Integration<br/>- Parameter Analysis]
    
    MultiExpert --> LogExpert[Log Expert<br/>log_expert.py<br/>- Flight Data Analysis<br/>- Timeline Analysis<br/>- Motion Patterns]
    
    %% MCP Integration
    PX4Expert --> PX4Agent[PX4 Agent MCP<br/>Port 8080<br/>- Knowledge Base<br/>- Parameter Queries<br/>- Message Analysis]
    
    LogExpert --> LogAgent[Log Agent MCP<br/>Port 8082<br/>- Semantic Search<br/>- Schema Introspection<br/>- Dynamic Queries]
    
    %% Styling
    classDef baseAgent fill:#e8f5e8,stroke:#1b5e20,stroke-width:2px,color:#000000
    classDef chatAgent fill:#e1f5fe,stroke:#01579b,stroke-width:2px,color:#000000
    classDef expert fill:#fff3e0,stroke:#e65100,stroke-width:2px,color:#000000
    classDef mcp fill:#f1f8e9,stroke:#33691e,stroke-width:2px,color:#000000
    
    class BaseAgent,SummaryAgent baseAgent
    class ConfidenceChat,AgenticChat chatAgent
    class ExpertRegistry,MultiExpert,ConfidenceRouter,PX4Expert,LogExpert expert
    class PX4Agent,LogAgent mcp
```

### Expert System Confidence Flow

```mermaid
flowchart TD
    UserQuery[User Query] --> InitialExpert[Initial Expert Selection]
    InitialExpert --> ConfidenceAssessment[Confidence Assessment]
    
    ConfidenceAssessment --> HighConfidence{Confidence > 0.8?}
    HighConfidence -->|Yes| DirectResponse[Direct Response]
    
    HighConfidence -->|No| MediumConfidence{Confidence > 0.5?}
    MediumConfidence -->|Yes| MultiExpert[Multi-Expert Consultation]
    MediumConfidence -->|No| LowConfidence[Low Confidence Response]
    
    MultiExpert --> Expert1[PX4 Expert]
    MultiExpert --> Expert2[Log Expert]
    MultiExpert --> Expert3[Additional Experts]
    
    Expert1 --> MCP1[PX4 Agent MCP]
    Expert2 --> MCP2[Log Agent MCP]
    Expert3 --> MCP3[Other MCP Services]
    
    MCP1 --> Response1[Expert Response 1]
    MCP2 --> Response2[Expert Response 2]
    MCP3 --> Response3[Expert Response 3]
    
    Response1 --> Synthesis[Response Synthesis]
    Response2 --> Synthesis
    Response3 --> Synthesis
    
    Synthesis --> FinalResponse[Final Response with Confidence]
    DirectResponse --> FinalResponse
    LowConfidence --> FinalResponse
    
    FinalResponse --> User[User Receives Answer]
    
    %% Styling
    classDef process fill:#e3f2fd,stroke:#0277bd,stroke-width:2px,color:#000000
    classDef decision fill:#fff3e0,stroke:#f57c00,stroke-width:2px,color:#000000
    classDef expert fill:#e8f5e8,stroke:#2e7d32,stroke-width:2px,color:#000000
    classDef mcp fill:#f1f8e9,stroke:#558b2f,stroke-width:2px,color:#000000
    classDef response fill:#fce4ec,stroke:#c2185b,stroke-width:2px,color:#000000
    
    class UserQuery,InitialExpert,ConfidenceAssessment,Synthesis process
    class HighConfidence,MediumConfidence decision
    class Expert1,Expert2,Expert3 expert
    class MCP1,MCP2,MCP3 mcp
    class DirectResponse,Response1,Response2,Response3,FinalResponse,LowConfidence,User response
```

---

## 🔍 Health Check System

### Health Check Categories and Flow

```mermaid
graph TB
    subgraph "Health Check System (11+ Categories)"
        BaseHealth[Base Health Check<br/>base_health_check.py<br/>- Topic Validation<br/>- Data Loading<br/>- Error Handling]
        
        BaseHealth --> SensorStatus[Sensor Status<br/>sensor_status.py<br/>- IMU Data Validation<br/>- Sensor Health Checks]
        BaseHealth --> BatteryStatus[Battery Status<br/>battery_status.py<br/>- Voltage Monitoring<br/>- Current Analysis<br/>- Health Assessment]
        BaseHealth --> ActuatorStatus[Actuator Status<br/>actuator_status.py<br/>- Output Validation<br/>- Control Analysis<br/>- ESC Status]
        BaseHealth --> GPSStatus[GPS Status<br/>gps_status.py<br/>- Signal Quality<br/>- Position Accuracy<br/>- Fix Validation]
        BaseHealth --> CPUStatus[CPU Load Status<br/>cpuload_status.py<br/>- CPU Usage<br/>- RAM Usage<br/>- Performance Monitoring]
        BaseHealth --> EKFStatus[EKF Innovations<br/>ekf_innovations_status.py<br/>- Filter Performance<br/>- Innovation Analysis<br/>- Convergence Check]
        BaseHealth --> PosVelStatus[Position/Velocity<br/>pos_vel_alt_estimate_status.py<br/>- Estimation Quality<br/>- Tracking Performance<br/>- Altitude Validation]
        BaseHealth --> ManualControl[Manual Control<br/>manual_control_setpoints.py<br/>- RC Input Validation<br/>- Control Response<br/>- Setpoint Analysis]
        BaseHealth --> FirmwareStatus[Firmware Status<br/>check_firmware_status.py<br/>- Version Validation<br/>- Compatibility Check<br/>- Feature Support]
        BaseHealth --> LoggedMessages[Logged Messages<br/>parse_logged_messages.py<br/>- Error Detection<br/>- Warning Analysis<br/>- System Messages]
        BaseHealth --> ParamDiff[Parameter Diff<br/>param_diff.py<br/>- Configuration Changes<br/>- Critical Parameters<br/>- User Settings]
    end
    
    %% Data Flow
    ULogData[ULog Data] --> BaseHealth
    BaseHealth --> Validation[Topic Validation]
    Validation --> Processing[Data Processing]
    Processing --> Results[Health Check Results]
    Results --> PassFail[Pass/Fail Indicators]
    PassFail --> UI[Frontend Display]
    
    %% Styling
    classDef base fill:#e8f5e8,stroke:#1b5e20,stroke-width:2px,color:#000000
    classDef health fill:#e1f5fe,stroke:#01579b,stroke-width:2px,color:#000000
    classDef data fill:#fff3e0,stroke:#e65100,stroke-width:2px,color:#000000
    classDef result fill:#fce4ec,stroke:#880e4f,stroke-width:2px,color:#000000
    
    class BaseHealth base
    class SensorStatus,BatteryStatus,ActuatorStatus,GPSStatus,CPUStatus,EKFStatus,PosVelStatus,ManualControl,FirmwareStatus,LoggedMessages,ParamDiff health
    class ULogData,Validation,Processing data
    class Results,PassFail,UI result
```

---

## 🔌 MCP (Model Context Protocol) Integration

### MCP Architecture and Tool Discovery

```mermaid
graph TB
    subgraph "MCP Client (Backend)"
        MCPClient[MCP Client<br/>mcp_client_proper.py<br/>- Tool Discovery<br/>- Request Handling<br/>- Response Processing]
        
        MCPClient --> ToolDiscovery[Tool Discovery<br/>mcp_tool_discovery.py<br/>- Service Discovery<br/>- Tool Registration<br/>- Capability Assessment]
        
        ToolDiscovery --> ToolRegistry[Tool Registry<br/>tool_registry_enhanced.py<br/>- Tool Management<br/>- Schema Validation<br/>- Handler Registration]
    end
    
    subgraph "MCP Servers (Microservices)"
        PX4MCPServer[PX4 MCP Server<br/>Port 8080<br/>- Knowledge Base<br/>- Parameter Queries<br/>- Message Analysis<br/>- Error Codes]
        
        LogMCPServer[Log MCP Server<br/>Port 8082<br/>- Semantic Search<br/>- Schema Introspection<br/>- Flight Data Queries<br/>- Dynamic Analysis]
        
        MCPServer[MCP Server<br/>mcp_server_proper.py<br/>- Tool Registration<br/>- Request Routing<br/>- Response Formatting]
    end
    
    subgraph "PX4 Agent Components"
        PX4MCPServer --> PX4Knowledge[PX4 Knowledge Base<br/>- 100+ Parameters<br/>- 50+ Messages<br/>- Error Codes<br/>- Troubleshooting]
        
        PX4MCPServer --> PX4API[PX4 API Server<br/>- HTTP Endpoints<br/>- Tool Interface<br/>- Response Formatting]
    end
    
    subgraph "Log Agent Components"
        LogMCPServer --> SchemaIntrospector[Schema Introspector<br/>- Dynamic Discovery<br/>- Attribute Analysis<br/>- Type Inference]
        
        LogMCPServer --> SemanticStore[Semantic Store<br/>- Vector Embeddings<br/>- Similarity Search<br/>- Session Management]
        
        LogMCPServer --> QueryProcessor[Query Processor<br/>- Hybrid Processing<br/>- Confidence Scoring<br/>- Response Generation]
    end
    
    %% Connections
    MCPClient <-->|Tool Discovery| PX4MCPServer
    MCPClient <-->|Tool Discovery| LogMCPServer
    MCPClient <-->|Tool Discovery| MCPServer
    
    ToolDiscovery -->|Register Tools| ToolRegistry
    ToolRegistry -->|Route Requests| MCPClient
    
    %% Styling
    classDef client fill:#e3f2fd,stroke:#0277bd,stroke-width:2px,color:#000000
    classDef server fill:#e8f5e8,stroke:#2e7d32,stroke-width:2px,color:#000000
    classDef px4 fill:#fff3e0,stroke:#f57c00,stroke-width:2px,color:#000000
    classDef log fill:#f1f8e9,stroke:#558b2f,stroke-width:2px,color:#000000
    
    class MCPClient,ToolDiscovery,ToolRegistry client
    class PX4MCPServer,LogMCPServer,MCPServer server
    class PX4Knowledge,PX4API px4
    class SchemaIntrospector,SemanticStore,QueryProcessor log
```

---

## 📊 WebSocket Communication Architecture

### Real-time Event Flow

```mermaid
sequenceDiagram
    participant Frontend
    participant WebSocketClient
    participant SocketIOServer
    participant SessionManager
    participant Agents
    participant LLM
    
    Frontend->>WebSocketClient: Connect to flight room
    WebSocketClient->>SocketIOServer: join_flight(flight_id)
    SocketIOServer->>SocketIOServer: Add to room
    
    Note over SessionManager: File Processing Starts
    SessionManager->>SocketIOServer: emit('processing', status)
    SocketIOServer->>WebSocketClient: processing event
    WebSocketClient->>Frontend: Update UI
    
    Note over SessionManager: Processing Complete
    SessionManager->>SocketIOServer: emit('processing_complete', results)
    SocketIOServer->>WebSocketClient: processing_complete event
    WebSocketClient->>Frontend: Display results
    
    Note over Agents: AI Summary Generation
    Agents->>LLM: Start streaming
    LLM->>Agents: Stream chunk 1
    Agents->>SocketIOServer: emit('summary_stream', chunk)
    SocketIOServer->>WebSocketClient: summary_stream event
    WebSocketClient->>Frontend: Append chunk
    
    LLM->>Agents: Stream chunk 2
    Agents->>SocketIOServer: emit('summary_stream', chunk)
    SocketIOServer->>WebSocketClient: summary_stream event
    WebSocketClient->>Frontend: Append chunk
    
    LLM->>Agents: Stream complete
    Agents->>SocketIOServer: emit('summary_complete')
    SocketIOServer->>WebSocketClient: summary_complete event
    WebSocketClient->>Frontend: Finalize display
    
    Note over Frontend: Chat Interaction
    Frontend->>WebSocketClient: Send message
    WebSocketClient->>SocketIOServer: chat_message
    SocketIOServer->>Agents: Process query
    Agents->>SocketIOServer: emit('chat_response', response)
    SocketIOServer->>WebSocketClient: chat_response event
    WebSocketClient->>Frontend: Display response
```

---

## 🏛️ Code Flow Analysis

### 1. File Upload and Processing Flow

**Entry Point**: `backend/ulog_api_gateway.py` - `main_function()`

```python
# 1. File Upload Handling
def main_function(self):
    # Receive uploaded files
    files = request.files.getlist('files')
    
    # Create session for flight processing
    flight_id = self.session_manager.create_session()
    
    # Save files and start processing
    saved_files = self._save_uploaded_files(files)
    
    # Create ProcessUlogCallback for background processing
    process_ulog_data = ProcessUlogCallback(
        processing_mode="single" if len(saved_files) == 1 else "batch",
        ulog_files=saved_files
    )
    
    # Start processing through session manager
    self.session_manager.start_processing(
        flight_id=flight_id,
        file_path=saved_files[0],
        processor_instance=process_ulog_data
    )
```

**Processing Pipeline**: `backend/modules/process_ulog_callback.py`

```python
class ProcessUlogCallback(threading.Thread):
    def _process_ulg_and_get_result(self):
        # 1. Initialize BaseLogParserModule
        base_log_parser_module = self._initialize_baseclass_module(customer_log_file)
        
        # 2. Validate ULog file
        base_log_parser_module = self._validate_ulog_file(base_log_parser_module)
        
        # 3. Run health checks
        base_log_parser_module = self._run_health_checks(base_log_parser_module)
        
        # 4. Process flight analysis
        base_log_parser_module = self._process_flight_analysis(base_log_parser_module)
        
        return base_log_parser_module
```

### 2. Agent System Flow

**Base Agent**: `backend/agents/base_agent.py`

```python
class BaseAgent(ABC):
    def start(self, **kwargs) -> bool:
        # Create background thread
        self._thread = threading.Thread(
            target=self._run_wrapper,
            args=(kwargs,),
            name=f"{self.name}-{self.agent_id}"
        )
        self._thread.start()
        self._set_status(AgentStatus.RUNNING)
    
    def _run_wrapper(self, kwargs: Dict[str, Any]):
        try:
            result = self.run(**kwargs)
            self._result = result
            self._set_status(AgentStatus.COMPLETED)
        except Exception as e:
            self._error = e
            self._set_status(AgentStatus.ERROR)
```

**Confidence Chat Agent**: `backend/agents/chat_agent_confidence.py`

```python
class ConfidenceChatAgent(BaseAgent):
    async def process_message_stream(self, user_message: str, flight_id: Optional[str] = None):
        # 1. Prepare context
        context = self._prepare_context(flight_id)
        
        # 2. Process with multi-expert manager
        multi_expert_response = await self.multi_expert_manager.process_query(user_message, context)
        
        # 3. Stream response with confidence information
        async for chunk in self._stream_confidence_response(multi_expert_response, user_message):
            yield chunk
```

### 3. Expert System Flow

**Multi-Expert Manager**: `backend/modules/experts/multi_expert_manager.py`

```python
class MultiExpertManager:
    async def process_query(self, query: str, context: Dict[str, Any]) -> MultiExpertResponse:
        # 1. Get initial expert assessment
        initial_expert = self._get_initial_expert(query)
        
        # 2. Get confidence response
        confidence_response = await initial_expert.answer_with_confidence(query, context)
        
        # 3. Route based on confidence
        routing_decision = self.confidence_router.route_response(confidence_response, query)
        
        # 4. Execute routing decision
        if routing_decision.decision_type == "direct":
            return await self._handle_direct_response(confidence_response, start_time)
        elif routing_decision.decision_type == "multi_expert":
            return await self._handle_multi_expert_consultation(
                query, context, routing_decision.additional_experts, start_time
            )
```

**PX4 Expert**: `backend/modules/experts/px4_expert.py`

```python
class PX4Expert(ConfidenceBasedExpert):
    async def answer_with_confidence(self, query: str, context: Dict[str, Any]) -> ConfidenceResponse:
        # 1. Prepare query for MCP
        mcp_response = await self.mcp_client.call_tool("px4_query", query, context)
        
        # 2. Assess confidence
        confidence = self._assess_confidence(mcp_response, query)
        
        # 3. Generate response
        return ConfidenceResponse(
            answer=mcp_response.get("data", {}).get("response", ""),
            confidence=confidence,
            knowledge_gaps=self._identify_gaps(query, mcp_response),
            suggested_experts=self._suggest_experts(query, confidence)
        )
```

### 4. MCP Integration Flow

**MCP Client**: `backend/modules/mcp/mcp_client_proper.py`

```python
class ProperMCPClient:
    async def call_tool(self, tool_name: str, query: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        # 1. Discover tools if needed
        if not self._tools_cache:
            await self.discover_tools()
        
        # 2. Validate tool exists
        if tool_name not in self._tools_cache:
            raise ValueError(f"Tool {tool_name} not found")
        
        # 3. Make MCP request
        result = await self.call_tool_with_validation(tool_name, {"query": query, "context": context})
        
        # 4. Return legacy format
        return {"success": True, "data": {"response": result.content}}
```

**Log Agent MCP Server**: `log_agent/log_mcp_server.py`

```python
class SemanticLogMCPServer:
    async def handle_mcp_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        tool_name = request.get("name")
        arguments = request.get("arguments", {})
        
        if tool_name == "log_query":
            result = await self.log_query_tool(
                arguments.get("query", ""),
                arguments.get("session_id", "")
            )
        elif tool_name == "get_session_info":
            result = await self.get_session_info_tool(
                arguments.get("session_id", "")
            )
        
        return {"content": [{"type": "text", "text": json.dumps(result)}]}
```

---

## 🔧 Key Technologies and Dependencies

### Frontend Stack
- **React**: Component-based UI framework
- **Socket.IO Client**: Real-time WebSocket communication
- **CSS Grid Layout**: Responsive design system
- **JavaScript ES6+**: Modern JavaScript features

### Backend Stack
- **Python Flask**: Web framework and API gateway
- **Socket.IO Server**: WebSocket server for real-time communication
- **Threading**: Background processing and concurrent execution
- **PyULog**: PX4 ULog file parsing library
- **NumPy**: Numerical computing for data analysis

### AI/LLM Stack
- **Ollama**: Local LLM server and client
- **Llama 3.2**: Large language model for AI analysis
- **Sentence Transformers**: Vector embeddings for semantic search
- **Template System**: Structured prompt management

### Data Processing
- **Custom ULog Parsers**: Specialized flight data extraction
- **Health Check Algorithms**: Automated validation and analysis
- **Parameter Diff System**: Configuration comparison
- **Flight Analysis Modules**: Motion and behavior analysis

### Infrastructure
- **Docker Compose**: Multi-container orchestration
- **MCP Protocol**: Microservice communication
- **WebSocket**: Real-time bidirectional communication
- **File System**: Local storage for logs and results

---

## 📈 System Performance and Scalability

### Current Performance Metrics
- **File Processing**: ~2-5 seconds for typical ULog files
- **AI Summary Generation**: ~10-30 seconds depending on complexity
- **Chat Response Time**: ~1-3 seconds for expert queries
- **WebSocket Latency**: <100ms for real-time updates

### Scalability Considerations
- **Session Management**: In-memory storage (suitable for single-instance deployment)
- **Background Processing**: ThreadPoolExecutor with configurable worker count
- **MCP Microservices**: Independent scaling of knowledge services
- **WebSocket Connections**: Socket.IO handles multiple concurrent connections

### Optimization Opportunities
- **Caching**: Implement Redis for session and result caching
- **Database**: Add persistent storage for session management
- **Load Balancing**: Multiple backend instances with shared state
- **CDN**: Static asset delivery optimization

---

## 🚀 Deployment Architecture

### Docker Compose Services

```yaml
services:
  frontend:
    build: ./frontend
    ports: ["3000:3000"]
    depends_on: [backend]
  
  backend:
    build: ./backend
    ports: ["5000:5000"]
    depends_on: [ollama, px4-agent, log-agent]
    volumes: ["./backend/logs:/app/logs"]
  
  ollama:
    image: ollama/ollama
    ports: ["11434:11434"]
    volumes: ["./ollama:/root/.ollama"]
  
  px4-agent:
    build: ./px4-agent
    ports: ["8080:8080"]
  
  log-agent:
    build: ./log-agent
    ports: ["8082:8080"]
```

### Environment Configuration
- **Development**: Local Docker Compose with hot reloading
- **Production**: AWS EC2 with Docker Compose
- **Scaling**: Horizontal scaling with load balancer
- **Monitoring**: Log aggregation and health checks

---

## 🔍 Troubleshooting and Debugging

### Common Issues and Solutions

1. **WebSocket Connection Failures**
   - Check firewall settings and port accessibility
   - Verify Socket.IO client/server compatibility
   - Monitor network connectivity

2. **MCP Service Unavailability**
   - Verify microservice health endpoints
   - Check Docker container status
   - Validate service discovery configuration

3. **LLM Response Timeouts**
   - Monitor Ollama server performance
   - Check model loading status
   - Verify memory and CPU resources

4. **File Processing Errors**
   - Validate ULog file format and integrity
   - Check file permissions and disk space
   - Review health check configuration

### Debug Tools and Logging
- **Structured Logging**: JSON-formatted logs with correlation IDs
- **Health Endpoints**: Service status monitoring
- **Debug Mode**: Verbose logging for development
- **Error Tracking**: Comprehensive error reporting and stack traces

---

## 📚 Conclusion

The ULog Parser WebApp represents a sophisticated agentic system that combines real-time data processing, intelligent expert routing, and interactive AI capabilities. The architecture demonstrates several advanced patterns:

1. **Agentic Design**: Multi-agent system with confidence-based routing
2. **Microservice Architecture**: MCP-based service discovery and communication
3. **Real-time Processing**: WebSocket-based streaming and updates
4. **Expert System**: Specialized knowledge providers with dynamic routing
5. **Semantic Search**: Vector-based query understanding and response generation

The system successfully bridges the gap between complex flight data analysis and user-friendly interfaces, providing both automated health checks and intelligent conversational analysis through a modern web application.

**Current Status**: 40% complete overall - 90% architecture complete, 20% knowledge content complete. The system has a solid foundation but requires completion of the PX4 knowledge base and flight data analysis components to reach full production readiness.
