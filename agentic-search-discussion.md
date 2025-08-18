# Agentic Search Discussion: Moving Beyond Full Codebase Indexing

## Problem Statement

Currently developing an AI chatbot for code understanding that indexes the entire codebase (specifically PX4-Autopilot repository). This approach is inefficient and we want to implement agentic search instead.

**Target Repository:** [PX4-Autopilot](https://github.com/PX4/PX4-Autopilot)
- 47,747 commits
- Primary languages: C++ (49.7%), C (38.5%), CMake (4.4%), Python (3.5%)
- Highly modular drone autopilot software
- Complex interdependencies across multiple platforms

## Current Implementation Analysis

**Existing System (`px4_agent/px4_mcp_server.py`):**
- Uses embeddings and semantic search
- Likely indexes entire PX4 codebase
- MCP server implementation with multiple tools:
  - `px4_query`: Process PX4-related queries with context
  - `px4_code_search`: Search codebase for code snippets
  - `px4_domain_knowledge`: Get domain-specific knowledge
  - `px4_question_categorize`: Categorize questions
  - `px4_flight_modes`: Get flight modes by vehicle type
  - `px4_common_issues`: Get common issues by category

## Agentic Search Strategy (Claude Code Approach)

### How Claude Code Works Without Full Indexing

Claude Code uses **on-demand tool-based search** rather than pre-indexing:

1. **Pattern Recognition**: Maps queries to search patterns
2. **Targeted Search**: Uses Grep/Glob/Read tools dynamically
3. **Context Assembly**: Combines results intelligently
4. **Stopping Criteria**: Knows when sufficient context is found

**Example Flow:**
```
Query: "How is error handling implemented?"
1. Grep: "error.*handle|exception|try.*catch"
2. Glob: "**/*error*.{py,js,ts}"
3. Read: Top matches for context
4. Task: Delegate to specialized agent if complex
```

**Key Advantages:**
- Zero startup time
- No storage overhead
- Works on any codebase instantly
- Context-aware and adaptive

## Implementation Strategy

### Development Effort Breakdown

**15% Custom Development (1 month)**
1. **Query Intelligence Layer** (2-3 days)
2. **PX4 Domain Mapping** (1 day)
3. **Result Synthesis** (1-2 days)

**85% Available Tools/MCP Servers**

### Available MCP Servers (2025)

**Core Infrastructure:**
- **`@modelcontextprotocol/server-filesystem`** - File operations, directory traversal
- **`github/github-mcp-server`** - Repository access, code search (official GitHub MCP)
- **`cyanheads/git-mcp-server`** - Git operations, diff analysis
- **Codebase MCP Server** - AST parsing, project structure analysis
- **Grep MCP Server** - Pattern matching across repositories

**Existing Tools (Already Available):**
- Grep tool - Pattern matching
- Glob tool - File discovery
- Read tool - File content access
- WebSocket infrastructure
- LLM integration (Ollama)

### Custom Development Requirements

#### 1. Query Intelligence Layer
```python
class AgenticSearchOrchestrator:
    def __init__(self):
        self.mcp_clients = {
            'filesystem': FilesystemMCPClient(),
            'git': GitMCPClient(), 
            'codebase': CodebaseMCPClient()
        }
    
    def search(self, query: str) -> SearchResults:
        # Route query to appropriate MCP servers
        intent = self.classify_intent(query)
        return self.orchestrate_search(intent, query)
```

#### 2. PX4 Domain Mapping
```python
PX4_DOMAIN_MAP = {
    "flight_control": {
        "mcp_server": "codebase",
        "paths": ["src/modules/commander", "src/modules/navigator"],
        "patterns": ["flight.*mode", "vehicle_status"]
    },
    "sensors": {
        "mcp_server": "filesystem",
        "paths": ["src/drivers", "src/modules/sensors"],
        "patterns": ["sensor.*data", "imu", "gps"]
    },
    "configuration": {
        "mcp_server": "git",
        "paths": ["*.params", "ROMFS/px4fmu_common/init.d"],
        "patterns": ["param.*set", "config"]
    }
}
```

#### 3. Multi-Agent Search System
```
Query → Intent Classification → Specialized Agents → Targeted Search → Response
```

**Specialized Agents:**
- **Config Agent**: Parameters, calibration files
- **Module Agent**: Core flight functionality
- **Driver Agent**: Hardware interfaces
- **Build Agent**: Platform-specific code

### Implementation Roadmap

**Week 1: MCP Integration**
- Set up existing MCP servers
- Test filesystem, git, and codebase operations
- Verify integration with current system

**Week 2: Query Orchestration**
- Build query pattern extraction
- Implement intent classification
- Create MCP server routing logic

**Week 3: PX4 Domain Knowledge**
- Add PX4-specific domain mapping
- Implement context assembly and ranking
- Test with real PX4 queries

**Week 4: Testing & Refinement**
- End-to-end testing with complex queries
- Performance optimization
- Integration with existing chat interface

## Expected Benefits

### Efficiency Gains
- **Startup Time**: Instant vs hours of indexing
- **Storage**: No pre-computed indexes required
- **Memory**: Only load relevant context
- **Scalability**: Works with any codebase size

### Accuracy Improvements
- **Context-Aware**: Searches based on actual intent
- **Dynamic**: Adapts to different query types
- **Fresh**: Always uses current codebase state
- **Targeted**: Finds most relevant code sections

### Maintenance Reduction
- **No Re-indexing**: Code changes don't require rebuild
- **Self-Adapting**: Works with new code patterns
- **Lightweight**: Minimal infrastructure requirements

## Technical Architecture

### Current System Integration Points

**Backend Integration (`backend/modules/agents/`):**
- Extend existing agent architecture
- Add agentic search coordinator
- Maintain WebSocket streaming for real-time updates

**Frontend Integration (`frontend/src/`):**
- No changes required to React interface
- Existing chat components continue to work
- Real-time updates via existing Socket.IO

**MCP Server Enhancement (`px4_agent/`):**
- Replace embedding-based search with agentic approach
- Maintain existing tool interfaces
- Add new MCP client integrations

### Data Flow Comparison

**Current (Full Indexing):**
```
Startup → Index All Files → Store Embeddings → Query → Search Index → Response
```

**Proposed (Agentic Search):**
```
Query → Classify Intent → Route to MCP Servers → Targeted Search → Assemble Context → Response
```

## Questions for Developer Review

1. **Architecture Alignment**: Does this agentic approach align with the current system architecture?

2. **Performance Expectations**: What are acceptable response times for code queries?

3. **Integration Complexity**: Any concerns about integrating multiple MCP servers?

4. **PX4 Domain Knowledge**: Are there specific PX4 domains/modules that should be prioritized?

5. **Fallback Strategy**: Should we maintain minimal indexing for frequently accessed code?

6. **Testing Strategy**: How should we validate accuracy compared to full indexing?

7. **Deployment Considerations**: Any infrastructure constraints for MCP server integration?

## Next Steps

1. **Review and Approval**: Developer review of this approach
2. **Proof of Concept**: Build minimal working prototype (Week 1)
3. **Performance Testing**: Compare against current indexing approach
4. **Gradual Migration**: Phase out full indexing as agentic search matures
5. **Documentation**: Update system documentation with new architecture

---

**Discussion Generated**: 2025-08-12  
**Status**: Pending Developer Review  
**Estimated Implementation Time**: 4 weeks  
**Risk Level**: Low (mostly integrating existing tools)