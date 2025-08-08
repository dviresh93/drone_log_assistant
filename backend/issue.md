⚠️ Issues Found

  1. Docker Compose Configuration Inconsistency
  # PROBLEM: Two different px4-agent service definitions
  Line 99-114: px4-agent service (new)
  Line 26: PX4_AGENT_URL=http://mcp-server:8080 (points to different service)
  Line 30: depends_on: mcp-server (but px4-agent defined, not mcp-server)

  2. Service Naming Mismatch
  - Backend expects: mcp-server:8080
  - Docker defines: px4-agent service
  - Result: Connection will fail

  3. Health Check Inconsistency
  # Line 115-120: Health check for wrong service
  test: ["CMD", "curl", "-f", "http://localhost:8080/health"] # px4-agent
  # But it's under chromadb service section

  🔧 Required Fixes

  Fix 1: Docker Service Naming
  # Change this:
  px4-agent:
    build: ./px4_agent

  # To this:
  mcp-server:
    build: ./px4_agent

  Fix 2: Move Health Check
  # Move health check from chromadb to mcp-server section
  mcp-server:
    build: ./px4_agent
    # ... other config
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8080/health"]
      interval: 15s
      timeout: 10s
      retries: 5
      start_period: 45s

  Fix 3: Fix ChromaDB Health Check
  chromadb:
    # ... config
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/v1/heartbeat"]  # Restore original

  Priority: Fix docker-compose.yml service naming immediately before deployment.

## Complete Chat Flow Architecture

```mermaid
graph TD
    %% User Interface Layer
    U[User] -->|Chat Message| F[Frontend React App]
    F -->|WebSocket/HTTP| B[Backend API Gateway]
    
    %% Backend Processing
    B -->|Route to ChatAgent| CA[ChatAgent]
    CA -->|Check Context| CM[Context Manager]
    CM -->|Flight Data| FD[Flight Data Parser]
    
    %% Expert Consultation Flow
    CA -->|Query Analysis| ES[Expert Selector]
    ES -->|PX4 Question?| PX4E[PX4 Expert]
    
    %% MCP Communication Chain
    PX4E -->|Tool Discovery| MCPC[ProperMCPClient]
    MCPC -->|JSON-RPC /mcp| MCPS[MCP Server]
    MCPS -->|HTTP /tool| PX4A[px4-agent Service]
    PX4A -->|OpenAI GPT-4| OAI[OpenAI API]
    
    %% Response Flow Back
    OAI -->|Code Analysis| PX4A
    PX4A -->|Response| MCPS
    MCPS -->|JSON-RPC Response| MCPC
    MCPC -->|Expert Data| PX4E
    
    %% Final Response Generation
    PX4E -->|Expert Response| CA
    CA -->|Synthesize Response| LLM[Ollama LLM]
    LLM -->|Final Answer| CA
    CA -->|Response| B
    B -->|WebSocket/HTTP| F
    F -->|Display| U
    
    %% Error Handling Paths
    PX4E -->|Expert Failed| CA
    CA -->|Transparency Message| B
    
    %% LLM Provider Split
    subgraph "LLM Providers"
        OAI[OpenAI GPT-4<br/>for Code Expert]
        LLM[Ollama Llama3.2:1b<br/>for Chat Agent]
    end
    
    %% Service Architecture
    subgraph "Docker Services"
        B[Backend:8000]
        MCPS[MCP Server:8080]
        PX4A[px4-agent:8081]
        LLM[Ollama:11434]
    end
    
    %% Styling
    classDef userLayer fill:#e1f5fe
    classDef backendLayer fill:#f3e5f5
    classDef mcpLayer fill:#e8f5e8
    classDef llmLayer fill:#fff3e0
    classDef errorLayer fill:#ffebee
    
    class U,F userLayer
    class B,CA,CM,FD,ES,PX4E backendLayer
    class MCPC,MCPS,PX4A mcpLayer
    class OAI,LLM llmLayer
```

### Message Routing Analysis

**1. User Input Flow:**
- User types message → Frontend React App
- Frontend sends via WebSocket to Backend API Gateway
- Backend routes to ChatAgent for processing

**2. Expert Consultation Flow:**
- ChatAgent analyzes query for PX4 content
- If PX4 question detected → PX4 Expert consultation
- ProperMCPClient discovers tools via MCP protocol
- MCP Server proxies request to px4-agent service
- px4-agent uses OpenAI GPT-4 for code analysis
- Response flows back through the chain

**3. Response Generation:**
- ChatAgent receives expert response
- Synthesizes final answer using Ollama Llama3.2:1b
- Returns response via WebSocket to frontend

**4. Error Handling:**
- If expert consultation fails → Transparency message
- No fallback to LLM hallucination
- Clear indication of expert unavailability

**5. LLM Provider Split:**
- **OpenAI GPT-4**: Used by px4-agent for code analysis
- **Ollama Llama3.2:1b**: Used by ChatAgent for response synthesis
- Cost optimization: Pay only when consulting code expert

### Key Routing Points

1. **Frontend → Backend**: WebSocket connection for real-time chat
2. **Backend → MCP**: JSON-RPC protocol for tool discovery and invocation
3. **MCP → px4-agent**: HTTP proxy for external code expert
4. **px4-agent → OpenAI**: Direct API calls for code analysis
5. **Backend → Ollama**: Local LLM for chat response synthesis

### Potential Issues to Monitor

1. **MCP Tool Discovery**: Ensure `/mcp` endpoint returns available tools
2. **px4-agent Health**: Check if service responds to `/tool` requests
3. **OpenAI API**: Verify API key and rate limits
4. **Transparency**: Confirm expert failures return clear messages
5. **Response Synthesis**: Ensure Ollama generates appropriate responses
