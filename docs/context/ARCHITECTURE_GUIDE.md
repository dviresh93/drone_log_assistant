# Architecture Guide - ULog Parser WebApp

## 🏗️ **Current Architecture Overview**

### **Agent System** (`backend/agents/`)
**Purpose**: Autonomous actors that handle specific tasks and coordinate with experts

**Current Agents**:
- `base_agent.py` - Base class for all agents
- `chat_agent_confidence.py` - Main chat interface with confidence-based routing
- `summary_agent.py` - Generates AI summaries of flight data
- `agentic_chat_agent.py` - Advanced chat agent with MCP tool discovery
- `mcp_tool_discovery.py` - MCP tool discovery and management

**Development Pattern**:
```python
from agents.base_agent import BaseAgent

class NewAgent(BaseAgent):
    def __init__(self, agent_id: str, name: str):
        super().__init__(agent_id, name)
        # Initialize agent-specific components
    
    async def process(self, data):
        # Implement agent logic
        pass
```

### **Expert System** (`backend/modules/experts/`)
**Purpose**: Specialized knowledge providers that agents consult for domain expertise

**Current Experts**:
- `px4_expert.py` - PX4 firmware and parameter knowledge
- `log_expert.py` - Flight log analysis and interpretation
- `confidence_expert.py` - Confidence assessment framework
- `confidence_router.py` - Expert selection and routing logic
- `multi_expert_manager.py` - Parallel expert consultation

**Development Pattern**:
```python
from modules.experts.base_expert import BaseExpert

class NewExpert(BaseExpert):
    def get_capabilities(self) -> Dict[str, Any]:
        return {
            "name": "NewExpert",
            "description": "What this expert does",
            "query_types": ["relevant", "query", "types"],
            "keywords": ["relevant", "keywords"]
        }
    
    async def consult(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        # Implement expert consultation logic
        pass
```

### **Testing Structure** (`backend/tests/`)
**Organization**: Tests organized by module for easy maintenance

**Structure**:
```
backend/tests/
├── agents/                    # Agent-specific tests
│   ├── test_chat_agent_integration.py
│   └── test_confidence_chat_agent.py
├── integration/               # Integration tests
│   └── test_confidence_system_integration.py
└── test_confidence_integration.py
```

## 🔄 **Development Workflow**

### **Creating New Agents**
1. **Check Context**: Review `docs/context/ACTIVE.md`
2. **Create Agent**: Inherit from `BaseAgent` in `backend/agents/`
3. **Add Tests**: Create tests in `backend/tests/agents/`
4. **Update Exports**: Modify `backend/agents/__init__.py`
5. **Update Context**: Use `backend/scripts/update_context.py`

### **Creating New Experts**
1. **Check Context**: Review `docs/context/ACTIVE.md`
2. **Create Expert**: Inherit from `BaseExpert` in `backend/modules/experts/`
3. **Add Tests**: Create tests in `backend/tests/`
4. **Update Registry**: Modify `backend/modules/experts/__init__.py`
5. **Update Context**: Use `backend/scripts/update_context.py`

## 📁 **Key File Locations**

### **Context Management**
- `docs/context/ACTIVE.md` - Main development coordination
- `docs/context/CONTEXT_INDEX.md` - Overview and navigation
- `docs/context/DEVELOPMENT_PROCESS.md` - Workflow documentation
- `backend/scripts/update_context.py` - Context maintenance tool

### **Configuration**
- `backend/config/` - Application configuration
- `backend/config/app_config.yaml` - Main app configuration
- `backend/config/confidence_system.yaml` - Confidence system settings

### **Core Components**
- `backend/ulog_api_gateway.py` - Main API gateway
- `backend/modules/simple_session_manager.py` - Session management
- `backend/modules/mcp/` - MCP client/server implementation

## 🎯 **Next Steps for Agent Development**

### **Immediate Priorities**
1. **PX4 Agent**: Create specialized PX4 operations agent
2. **Flight Analysis Agent**: Create flight data analysis agent
3. **Health Check Agent**: Create system health monitoring agent
4. **Parameter Agent**: Create parameter management agent

### **Integration Points**
- **MCP Tools**: Use existing MCP infrastructure for tool discovery
- **Expert Consultation**: Leverage expert system for domain knowledge
- **Confidence Framework**: Use confidence-based decision making
- **Context Management**: Maintain context through `update_context.py`

## ✅ **Quality Standards**

### **Code Quality**
- Follow async/await patterns
- Implement proper error handling
- Use structured logging
- Maintain test coverage
- Update context files

### **Architecture Principles**
- **Separation of Concerns**: Agents handle coordination, experts handle knowledge
- **Single Responsibility**: Each agent/expert has one clear purpose
- **Dependency Injection**: Use dependency injection for flexibility
- **Error Resilience**: Graceful handling of failures and edge cases

---

*This guide should be updated as the architecture evolves.* 