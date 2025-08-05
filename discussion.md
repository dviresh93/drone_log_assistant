# Discussion Summary & Implementation Plan

## Problem Statement
Current chatbot has hardcoded expert selection in `chat_agent.py:648` - `_should_use_px4_expert()` method uses binary YES/NO logic for single expert (px4_agent only).

**Goal**: Transform to multi-expert orchestration where LLM intelligently selects and coordinates multiple experts.

## Key Discussion Points

### Architecture Decision
- **Considered**: LangGraph for workflow orchestration
- **Decision**: Avoid LangGraph - over-engineered for our use case
- **Chosen**: Enhance Chat Agent directly (no separate Router needed)

### Router Analysis
- **Initial idea**: Chat Agent → Router → Experts
- **Question**: Why is Router necessary?
- **Conclusion**: Router unnecessary for single entry point with simple workflows
- **Final approach**: Chat Agent handles expert selection directly

### Auto-Discovery Approach
- Experts self-describe capabilities and availability
- Expert Registry scans modules/experts/ at startup
- LLM receives dynamic expert descriptions for routing decisions
- Registry initializes once, no per-request queries

## Final Architecture

```mermaid
graph TD
    A[User Query] --> B[Chat Agent]
    B --> C{LLM Decision}
    C --> D[PX4 Expert]
    C --> E[Flight Data Expert] 
    C --> F[Health Check Expert]
    C --> G[Parameter Expert]
    D --> H[Result Synthesis]
    E --> H
    F --> H
    G --> H
    H --> I[Response to User]
    
    subgraph Startup["Initialization"]
        J[Expert Registry] --> K[Scan modules/experts/]
        K --> L[Build expert descriptions]
        L --> B
    end
```

## Implementation Plan

### Current State
- `chat_agent.py` has `_should_use_px4_expert()` binary decision
- Single px4_agent via MCP integration
- Hardcoded YES/NO logic

### Target State
- Chat Agent with expert auto-discovery
- Multiple experts (px4, flight_data, health_check, parameter)
- LLM-driven intelligent expert selection
- Result synthesis from multiple experts

### Steps
1. **Create Expert Infrastructure**
   - `backend/modules/experts/base_expert.py` - Expert interface
   - `backend/modules/experts/expert_registry.py` - Auto-discovery system

2. **Implement Experts**
   - `backend/modules/experts/px4_expert.py` - Wrap existing MCP px4_agent
   - `backend/modules/experts/flight_data_expert.py` - Direct flight data analysis
   - Additional experts as needed

3. **Enhance Chat Agent**
   - Replace `_should_use_px4_expert()` with multi-expert selection
   - Add expert registry initialization
   - Implement result synthesis from multiple experts
   - Maintain existing streaming functionality

4. **Testing & Validation**
   - Ensure responses maintain current quality
   - Verify streaming performance
   - Test auto-discovery of new experts

## Key Files to Modify
- `backend/modules/agents/chat_agent.py` - Main integration point
- New expert system files (base_expert.py, expert_registry.py, individual experts)

## Success Criteria
- LLM can dynamically discover and select appropriate experts
- Multiple experts can be called for complex queries
- Results properly synthesized into coherent responses
- New experts automatically discovered when added
- Current functionality preserved

---
*Ready for todo implementation*