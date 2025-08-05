# Expert Orchestration Implementation - TODO

## 🎯 PROBLEM STATEMENT
**What we're solving**: Replace hardcoded expert selection (`chat_agent.py:648`) with intelligent, dynamic expert orchestration system.

**Current Issue**: Chat agent has hardcoded logic `_should_use_px4_expert()` that only routes to PX4 agent, limiting system to single expert consultations.

**Target Solution**: LLM-driven expert selection that can:
- Auto-discover available experts from filesystem
- Select single or multiple experts based on query analysis  
- Synthesize multi-expert responses into coherent answers
- Maintain all existing functionality and performance

## 🎯 SUCCESS CRITERIA
**Must Achieve**:
- [ ] LLM automatically selects appropriate expert(s) for any query
- [ ] Multi-expert queries produce coherent, synthesized responses
- [ ] Zero breaking changes - all current functionality preserved
- [ ] New experts added by dropping single file in experts/ directory
- [ ] System performance maintained (no degradation in response times)

**Quality Gates**:
- [ ] >90% test coverage for new expert system components
- [ ] All existing tests continue to pass
- [ ] Expert system gracefully degrades when experts unavailable

## 🧪 TESTING STRATEGY

**TDD Validation Approach**: Each component proves specific capability before implementation
- **Unit Tests**: Each expert/registry method tested in isolation
- **Integration Tests**: Expert system works with chat agent end-to-end
- **Performance Tests**: Response times comparable to current system
- **Regression Tests**: All existing chat functionality unchanged

## ✅ What We've Achieved So Far

### Architecture Planning Complete
- **Problem Analysis**: Identified hardcoded expert selection in `chat_agent.py:648`
- **Architecture Decision**: Enhanced Chat Agent approach (avoiding LangGraph over-engineering)
- **Design Simplification**: Eliminated unnecessary Router layer - Chat Agent handles orchestration directly
- **Auto-Discovery Design**: Experts self-describe capabilities, Registry scans at startup
- **Implementation Plan**: Clear step-by-step approach documented in `discussion.md`

## 🎯 IMPLEMENTATION STRATEGY

**Your Proposal**: Since chat agent uses registry to discover available experts on initialization, and depending on the question decides which experts to consult, let's start simple - give chat agent access to only PX4 agent first.

**Implementation Path**: 
1. **Why this approach**: Start with single expert (PX4) to validate the registry pattern works
2. **What we're building**: Registry-based system that replaces hardcoded expert selection  
3. **How to validate**: Same behavior as current system, but using registry instead of hardcoded logic

### 🏗️ STEP 1: Create Expert Foundation
**What to implement**: Base expert interface that all experts will follow
**Why now**: Need consistent interface before building registry or experts
**Where**: `backend/modules/experts/base_expert.py`

#### Implementation Requirements:
```python
from abc import ABC, abstractmethod
from typing import Dict, Any
import asyncio

class BaseExpert(ABC):
    """Base class that all experts must inherit from"""
    
    @abstractmethod
    def get_capabilities(self) -> Dict[str, Any]:
        """Return expert's name, description, and what it handles"""
        pass
    
    @abstractmethod 
    def is_available(self) -> bool:
        """Check if this expert is ready to answer questions"""
        pass
    
    @abstractmethod
    async def consult(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Answer a question using this expert's knowledge"""
        pass
    
    def get_timeout(self) -> int:
        """How long to wait for this expert (default 30 seconds)"""
        return 30
```

**Why this interface**: 
- `get_capabilities()` - Chat agent needs to know what each expert does
- `is_available()` - System must handle expert failures gracefully  
- `consult()` - Standardized way for chat agent to ask questions
- `get_timeout()` - Prevent slow experts from blocking system

**Test Requirements**: Create `backend/tests/test_base_expert.py` with mock expert that implements all methods

### 🏗️ STEP 2: Create Expert Registry
**What to implement**: Registry that finds and manages available experts  
**Why now**: Chat agent needs a way to discover what experts exist
**Where**: `backend/modules/experts/expert_registry.py`

#### Implementation Requirements:
```python
import os
import importlib
import inspect
from typing import Dict, List, Optional
from .base_expert import BaseExpert

class ExpertRegistry:
    def __init__(self):
        self.experts: Dict[str, BaseExpert] = {}
        self._discover_experts()
    
    def _discover_experts(self):
        """Scan experts directory and load all expert classes"""
        experts_dir = os.path.dirname(__file__)
        for file in os.listdir(experts_dir):
            if file.endswith('_expert.py') and file != 'base_expert.py':
                # Import the module and find expert classes
                
    def get_expert(self, name: str) -> Optional[BaseExpert]:
        """Get specific expert by name"""
        
    def get_available_experts(self) -> List[BaseExpert]:
        """Return only experts that are currently available"""
        
    def has_expert(self, name: str) -> bool:
        """Check if expert exists"""
```

**Why this design**:
- `_discover_experts()` - Automatically finds new experts when added to directory
- `get_available_experts()` - Chat agent only uses working experts
- Simple interface - Chat agent doesn't need to know implementation details

**Test Requirements**: Create `backend/tests/test_expert_registry.py` that proves registry finds mock expert files

### 🏗️ STEP 3: Create PX4 Expert (Drop-in Replacement)
**What to implement**: PX4Expert that behaves exactly like current `send_to_mcp()` logic  
**Why now**: Need one working expert to validate the registry system
**Where**: `backend/modules/experts/px4_expert.py`

#### Implementation Requirements:
```python
from .base_expert import BaseExpert
from typing import Dict, Any
import asyncio

class PX4Expert(BaseExpert):
    """PX4 firmware expert using MCP server - wraps existing send_to_mcp logic"""
    
    def __init__(self, mcp_client, tool_registry):
        self.mcp_client = mcp_client
        self.tool_registry = tool_registry
    
    def get_capabilities(self) -> Dict[str, Any]:
        return {
            "name": "PX4 Expert",
            "description": "PX4 firmware, parameters, and flight controller expertise via MCP server",
            "query_types": ["firmware", "parameters", "px4", "flight_controller", "mavlink"]
        }
    
    def is_available(self) -> bool:
        """Check if MCP server is responsive"""
        return self.mcp_client is not None and self.tool_registry is not None
    
    async def consult(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Use existing send_to_mcp logic - EXACT same behavior as current system"""
        # This method will wrap the existing send_to_mcp() call from chat_agent.py
        # to maintain identical behavior
```

**Why this approach**:
- **Wraps existing logic**: Uses the same `send_to_mcp()` code from `chat_agent.py:648` area
- **No behavior changes**: PX4 responses are identical to current system  
- **Health checking**: `is_available()` checks MCP server connection
- **Same dependencies**: Uses existing `mcp_client` and `tool_registry`

### 🏗️ STEP 4: Integrate Registry into Chat Agent
**What to implement**: Replace `_should_use_px4_expert()` with registry-based approach
**Why now**: This is the main goal - remove hardcoded expert selection  
**Where**: `backend/modules/agents/chat_agent.py`

#### Current Code Analysis:
- **Line 648**: `_should_use_px4_expert()` method decides when to use PX4
- **Problem**: Hardcoded logic limits system to one expert
- **Solution**: Replace with registry that can find and use any expert

#### Implementation Requirements:
```python
# Add to chat_agent.py __init__ method:
from ..experts.expert_registry import ExpertRegistry

def __init__(self, ...):
    # existing initialization code
    self.expert_registry = ExpertRegistry()
    
# Replace _should_use_px4_expert() with:
def _get_available_expert(self, query: str) -> Optional[BaseExpert]:
    """Find appropriate expert for this query (start with PX4 only)"""
    available_experts = self.expert_registry.get_available_experts()
    
    # For now, just return PX4 expert if available (same logic as before)
    px4_expert = self.expert_registry.get_expert("PX4Expert")
    if px4_expert and px4_expert.is_available():
        return px4_expert
    return None
```

**Why this change**:
- **Same behavior**: Still only uses PX4 expert, but through registry
- **Extensible**: Later can add more experts without changing chat agent code  
- **Clean separation**: Chat agent doesn't know about specific experts

## 📋 STEP-BY-STEP IMPLEMENTATION PLAN

### ✅ STEP 1: Base Expert Interface
- [ ] Create `backend/modules/experts/base_expert.py` with abstract base class
- [ ] Create `backend/tests/test_base_expert.py` with mock expert tests
- [ ] **Report**: File locations, method signatures, test coverage %

### ✅ STEP 2: Expert Registry  
- [ ] Create `backend/modules/experts/expert_registry.py` with auto-discovery
- [ ] Create `backend/tests/test_expert_registry.py` proving it finds experts
- [ ] **Report**: Auto-discovery logic, test results, filesystem scanning proof

### ✅ STEP 3: PX4 Expert
- [ ] Create `backend/modules/experts/px4_expert.py` wrapping existing MCP logic
- [ ] Create `backend/tests/test_px4_expert.py` proving identical behavior  
- [ ] **Report**: Side-by-side comparison with current `send_to_mcp()`, identical response proof

### ✅ STEP 4: Chat Agent Integration
- [ ] Modify `backend/modules/agents/chat_agent.py`:
  - Add `self.expert_registry = ExpertRegistry()` to `__init__()`
  - Replace `_should_use_px4_expert()` with `_get_available_expert()`
  - Update `process_message_stream()` to use registry
- [ ] **Report**: Exact line numbers changed, before/after code comparison

## 🎯 VALIDATION REQUIREMENTS

**After Each Step**, developer must provide:

1. **File Paths**: Exact locations of all created/modified files
2. **Line Numbers**: Specific lines changed with before/after code  
3. **Test Results**: All tests passing, coverage percentages
4. **Behavior Proof**: Demonstration that system works exactly the same for users

## 🔒 CRITICAL SUCCESS CRITERIA

**The system MUST**:
- Give identical responses to users as the current system
- Have registry automatically find PX4 expert on startup
- Replace hardcoded `_should_use_px4_expert()` with registry lookup
- Pass all existing tests + new expert system tests

**Report Template for Each Step**:
```
## Step X Implementation Report

### Files Created/Modified:
- backend/modules/experts/file.py (lines 1-50)
- backend/tests/test_file.py (lines 1-100)

### Key Methods Implemented:
- method_name() at line 25: Does X, returns Y
- method_name() at line 45: Does Z, handles errors

### Test Results:
- test_file.py: 15/15 tests PASS, 95% coverage
- Integration test: User query "what is px4" produces identical response

### Before/After Comparison:
OLD CODE (line 648):
  def _should_use_px4_expert(self, query):
    # hardcoded logic

NEW CODE (line 648):
  def _get_available_expert(self, query):
    return self.expert_registry.get_expert("PX4Expert")
```

## 📋 MILESTONE SUCCESS CRITERIA

### Completion Requirements (What Developer Must Report Back)

**For Each Milestone**, developer must provide:

1. **Implementation Report**: 
   - File paths and exact line numbers for all changes
   - Method signatures and return types
   - Side-by-side code comparison (before/after)

2. **Test Report**:
   - Test file locations and coverage percentages
   - All test results showing PASS status
   - Performance comparison vs current system

3. **Validation Report**:
   - Proof that existing functionality unchanged
   - Demonstration that new capabilities work as specified
   - Error handling verification

### 🔒 **CRITICAL RULE**: 
**No Milestone 2 until Milestone 1 completely validated**
**No Milestone 3 until Milestone 2 completely validated**

---

## 🚀 IMPLEMENTATION FOCUS

**Start Simple**: Milestone 1 only
- Base expert interface
- Simple registry (no LLM selection yet)  
- Complete tests and validation

**Report Back**: Full implementation report with line numbers and test results before proceeding to Milestone 2