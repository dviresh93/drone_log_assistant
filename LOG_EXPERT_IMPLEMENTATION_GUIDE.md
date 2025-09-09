# Log Expert Implementation Guide

## 🎯 **Project Overview**

Create a dynamic Log Expert that uses semantic search + schema introspection to eliminate hardcoded query patterns. The expert will automatically discover relevant data attributes from `BaseLogParserModule` and provide intelligent responses about flight data.

**Goal**: User asks "list hover timestamps" → Log Expert dynamically finds `hover_ts` attribute → Returns timestamps with confidence score.

## 📋 **Implementation Checklist**

### **Phase 1: Foundation Components**

#### ✅ **Task 1: Schema Introspection Module**
**File**: `log_agent/schema_introspector.py`

**Purpose**: Dynamically discover BaseLogParserModule structure without hardcoding

**Implementation Details**:
```python
class BaseModuleSchemaIntrospector:
    """Dynamically discovers BaseLogParserModule structure and capabilities"""
    
    def build_complete_schema(self) -> Dict:
        """
        Inspect BaseLogParserModule class and return comprehensive schema
        
        Returns:
            {
                "hover_ts": {
                    "type": "List[float]",
                    "description": "Timestamps when drone was hovering/stationary",
                    "is_list": True,
                    "data_category": "timestamp"
                },
                "hover_ts_window": {
                    "type": "List[Tuple]", 
                    "description": "Time windows of hover periods with start/end",
                    "is_list": True,
                    "data_category": "time_range"
                },
                # ... all other attributes
            }
        """
        # Use reflection to inspect BaseLogParserModule
        # Extract all non-private attributes
        # Infer descriptions from attribute names
        # Categorize data types (timestamps, lists, objects)
        pass
    
    def infer_attribute_purpose(self, attr_name: str) -> str:
        """Smart description inference from attribute names"""
        description_map = {
            "hover_ts": "Timestamps when drone was hovering/stationary",
            "vehicle_motion_ts": "Vehicle motion and movement timestamps",
            "fastforward_ts": "Fast forward movement periods",
            "hover_ts_window": "Time windows of hover periods",
            "movement_ts_window": "Time windows of movement periods",
            # Add more mappings as needed
        }
        return description_map.get(attr_name, f"Data attribute: {attr_name}")
```

**Dependencies**: 
- Import `backend/modules/base_module_class.py`
- Use Python reflection (`inspect`, `dir`, `getattr`)

---

#### ✅ **Task 2: Semantic Store Module** 
**File**: `log_agent/semantic_store.py`

**Purpose**: Store and search BaseLogParserModule attributes using vector embeddings

**Implementation Details**:
```python
from sentence_transformers import SentenceTransformer
import numpy as np
from typing import Dict, List, Tuple

class FlightDataSemanticStore:
    """Stores and searches BaseLogParserModule attributes semantically"""
    
    def __init__(self):
        # Use lightweight embedding model
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        self.attribute_store = {}  # session_id -> {attr_name: {data, embedding}}
    
    def embed_module_attributes(self, module: BaseLogParserModule, session_id: str):
        """
        Embed all module attributes for semantic search
        
        For each attribute:
        1. Create description text
        2. Generate embedding
        3. Store with metadata
        """
        schema = self.schema_introspector.build_complete_schema()
        
        session_data = {}
        for attr_name, attr_info in schema.items():
            if hasattr(module, attr_name):
                attr_value = getattr(module, attr_name)
                
                # Create searchable text
                search_text = f"{attr_info['description']} {attr_name} {attr_info['type']}"
                
                # Generate embedding
                embedding = self.model.encode(search_text)
                
                # Store with metadata
                session_data[attr_name] = {
                    "embedding": embedding,
                    "description": attr_info['description'],
                    "type": attr_info['type'],
                    "data_count": len(attr_value) if hasattr(attr_value, '__len__') else 1,
                    "sample_data": self._get_sample_data(attr_value),
                    "has_data": self._has_meaningful_data(attr_value)
                }
        
        self.attribute_store[session_id] = session_data
    
    def semantic_search(self, query: str, session_id: str, k: int = 3) -> List[Dict]:
        """
        Find most relevant attributes for query
        
        Returns:
            [
                {
                    "attribute": "hover_ts",
                    "score": 0.85,
                    "description": "Timestamps when drone was hovering",
                    "metadata": {...}
                },
                ...
            ]
        """
        if session_id not in self.attribute_store:
            return []
        
        # Embed query
        query_embedding = self.model.encode(query)
        
        # Calculate similarities
        results = []
        for attr_name, attr_data in self.attribute_store[session_id].items():
            similarity = np.dot(query_embedding, attr_data["embedding"])
            
            results.append({
                "attribute": attr_name,
                "score": float(similarity),
                "description": attr_data["description"],
                "metadata": attr_data
            })
        
        # Return top k results
        return sorted(results, key=lambda x: x["score"], reverse=True)[:k]
```

**Dependencies**:
- `pip install sentence-transformers numpy`

---

#### ✅ **Task 3: Query Processing Engine**
**File**: `log_agent/query_processor.py`

**Purpose**: Main logic for hybrid semantic + schema approach

**Implementation Details**:
```python
class HybridQueryProcessor:
    """Main query processing logic using hybrid approach"""
    
    def __init__(self, schema_introspector, semantic_store):
        self.schema_introspector = schema_introspector
        self.semantic_store = semantic_store
        self.confidence_threshold = 0.7
    
    async def process_query(self, query: str, session_id: str) -> Dict:
        """
        Main query processing pipeline:
        1. Semantic attribute discovery
        2. Schema-based fallback if needed  
        3. Dynamic data extraction
        4. Response synthesis
        """
        
        # Step 1: Semantic search for relevant attributes
        semantic_candidates = self.semantic_store.semantic_search(query, session_id, k=5)
        
        # Step 2: Check if we have good semantic matches
        best_semantic_score = max([c["score"] for c in semantic_candidates]) if semantic_candidates else 0
        
        if best_semantic_score < self.confidence_threshold:
            # Fallback to schema-based selection
            schema_candidates = self._schema_based_selection(query, session_id)
            selected_attributes = schema_candidates
            method_used = "schema_fallback"
        else:
            # Use semantic results
            selected_attributes = [c for c in semantic_candidates if c["score"] > 0.5]
            method_used = "semantic_search"
        
        # Step 3: Extract data from BaseLogParserModule
        module = self._get_module_for_session(session_id)
        extracted_data = self._extract_relevant_data(module, selected_attributes)
        
        # Step 4: Calculate confidence and generate response
        confidence = self._calculate_dynamic_confidence(extracted_data, query, method_used)
        response_text = self._generate_response_text(query, extracted_data, selected_attributes)
        
        return {
            "answer": response_text,
            "overall_confidence": confidence,
            "reasoning": f"Used {method_used} to find {len(selected_attributes)} relevant attributes",
            "data_sources": [attr["attribute"] for attr in selected_attributes],
            "method_used": method_used,
            "knowledge_gaps": self._identify_knowledge_gaps(extracted_data),
            "suggested_experts": []
        }
    
    def _extract_relevant_data(self, module: BaseLogParserModule, selected_attributes: List[Dict]) -> Dict:
        """Dynamic data extraction using getattr()"""
        extracted = {}
        
        for attr_info in selected_attributes:
            attr_name = attr_info["attribute"]
            if hasattr(module, attr_name):
                attr_value = getattr(module, attr_name)
                extracted[attr_name] = {
                    "value": attr_value,
                    "description": attr_info["description"],
                    "type": type(attr_value).__name__,
                    "count": len(attr_value) if hasattr(attr_value, '__len__') else 1
                }
        
        return extracted
    
    def _calculate_dynamic_confidence(self, data: Dict, query: str, method_used: str) -> float:
        """
        Calculate confidence based on:
        - Data availability
        - Semantic match quality  
        - Query complexity
        """
        if not data:
            return 0.1
        
        # Base confidence from method used
        base_confidence = 0.8 if method_used == "semantic_search" else 0.6
        
        # Boost for data availability
        data_boost = 0.0
        for attr_name, attr_data in data.items():
            if attr_data["count"] > 0:
                data_boost += 0.1
        
        # Cap at 0.95
        return min(base_confidence + data_boost, 0.95)
```

---

### **Phase 2: Core Implementation**

#### ✅ **Task 4: Main MCP Server**
**File**: `log_agent/log_mcp_server.py`

**Purpose**: Main MCP server that integrates all components

**Implementation Details**:
```python
import asyncio
import json
import logging
from modules.llm.ollama_client import OllamaClient
from config.llm.llm_settings import DEFAULT_OLLAMA_MODEL, OLLAMA_BASE_URL

class SemanticLogMCPServer:
    """Log Expert MCP server with hybrid semantic approach"""
    
    def __init__(self):
        self.schema_introspector = BaseModuleSchemaIntrospector()
        self.semantic_store = FlightDataSemanticStore(self.schema_introspector)
        self.query_processor = HybridQueryProcessor(
            self.schema_introspector, 
            self.semantic_store
        )
        
        # Use same LLM as main system
        self.llm_client = OllamaClient(
            model=DEFAULT_OLLAMA_MODEL,
            base_url=OLLAMA_BASE_URL,
            instance_name="log_expert"
        )
        
        self.logger = logging.getLogger(__name__)
    
    async def handle_session_data(self, session_id: str, module: BaseLogParserModule):
        """Called when new flight data is processed"""
        try:
            self.semantic_store.embed_module_attributes(module, session_id)
            self.logger.info(f"[LOG_EXPERT] Embedded data for session {session_id}")
        except Exception as e:
            self.logger.error(f"[LOG_EXPERT] Failed to embed session data: {e}")
    
    async def log_query_tool(self, query: str, session_id: str) -> Dict:
        """Main MCP tool for log queries"""
        try:
            result = await self.query_processor.process_query(query, session_id)
            return {
                "success": True,
                "data": result
            }
        except Exception as e:
            self.logger.error(f"[LOG_EXPERT] Query processing failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "data": {
                    "answer": f"Error processing query: {str(e)}",
                    "overall_confidence": 0.0,
                    "reasoning": "Query processing failed",
                    "method_used": "error"
                }
            }
    
    # MCP Protocol Implementation
    async def handle_mcp_request(self, request: Dict) -> Dict:
        """Handle incoming MCP requests"""
        tool_name = request.get("name")
        arguments = request.get("arguments", {})
        
        if tool_name == "log_query":
            result = await self.log_query_tool(
                arguments.get("query", ""),
                arguments.get("session_id", "")
            )
            return {
                "content": [{"type": "text", "text": json.dumps(result)}]
            }
        else:
            return {
                "content": [{"type": "text", "text": json.dumps({"error": f"Unknown tool: {tool_name}"})}]
            }

# MCP Tool Definitions
MCP_TOOLS = {
    "log_query": {
        "description": "Query flight data using semantic search and dynamic attribute discovery",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Natural language query about flight data"},
                "session_id": {"type": "string", "description": "Session ID for flight data"}
            },
            "required": ["query", "session_id"]
        }
    }
}
```

**Reference**: Use `px4_agent/px4_mcp_server.py` as template for MCP protocol implementation.

---

#### ✅ **Task 5: Session Data Manager**
**File**: `backend/modules/session_data_manager.py`

**Purpose**: Enhanced session manager with Log Expert integration

**Implementation Details**:
```python
import aiohttp
import json
import logging

class SessionDataManager:
    """Enhanced session manager with Log Expert integration"""
    
    def __init__(self, log_expert_url: str = "http://log-agent:8080"):
        self.log_expert_url = log_expert_url
        self.logger = logging.getLogger(__name__)
    
    async def store_processed_module(self, session_id: str, module: BaseLogParserModule):
        """
        Store module in session and notify Log Expert
        
        This should be called after ULog processing is complete
        """
        try:
            # Store in existing session manager
            from modules.simple_session_manager import session_manager
            session_manager.sessions[session_id]['log_module'] = module
            
            # Notify Log Expert to embed the data
            await self._notify_log_expert(session_id, module)
            
            self.logger.info(f"[SESSION_DATA] Stored and embedded module for session {session_id}")
            
        except Exception as e:
            self.logger.error(f"[SESSION_DATA] Failed to store module: {e}")
    
    async def _notify_log_expert(self, session_id: str, module: BaseLogParserModule):
        """Notify Log Expert about new session data"""
        try:
            # Send module data to log expert for embedding
            async with aiohttp.ClientSession() as session:
                payload = {
                    "session_id": session_id,
                    "action": "embed_session_data"
                }
                
                async with session.post(
                    f"{self.log_expert_url}/embed",
                    json=payload,
                    timeout=30
                ) as response:
                    if response.status == 200:
                        self.logger.info(f"[SESSION_DATA] Log expert notified for session {session_id}")
                    else:
                        self.logger.warning(f"[SESSION_DATA] Log expert notification failed: {response.status}")
                        
        except Exception as e:
            self.logger.error(f"[SESSION_DATA] Failed to notify log expert: {e}")
    
    def get_module_for_session(self, session_id: str) -> BaseLogParserModule:
        """Retrieve module for specific session"""
        from modules.simple_session_manager import session_manager
        session = session_manager.get_session(session_id)
        return session.get('log_module') if session else None
```

**Integration Point**: This should be called in the ULog processing pipeline after `BaseLogParserModule` is created.

---

#### ✅ **Task 6: Log Expert Wrapper**
**File**: `backend/modules/experts/log_expert.py`

**Purpose**: Expert wrapper that integrates with existing chat system

**Implementation Details**:
```python
from .base_expert import BaseExpert
from typing import Dict, Any
import aiohttp
import json
import logging

class SemanticLogExpert(BaseExpert):
    """Expert wrapper for Log Expert MCP server"""
    
    def __init__(self, mcp_client=None, log_expert_url: str = "http://log-agent:8080"):
        self.mcp_client = mcp_client
        self.log_expert_url = log_expert_url
        self.logger = logging.getLogger(__name__)
    
    def get_capabilities(self) -> Dict[str, Any]:
        """Return Log Expert capabilities"""
        return {
            "name": "Log Expert",
            "description": "Dynamic flight data analysis using semantic search and schema introspection",
            "query_types": ["flight_data", "timestamp_analysis", "motion_patterns", "hover_analysis"],
            "keywords": [
                "flight", "hover", "hovering", "motion", "movement", "timeline", "data", 
                "analysis", "timestamps", "periods", "windows", "fastforward", "vehicle",
                "drone", "sequence", "pattern", "summary", "when", "how long", "duration"
            ]
        }
    
    def is_available(self) -> bool:
        """Check if Log Expert is available"""
        return True  # Always available for flight data queries
    
    async def consult(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Consult Log Expert via MCP
        
        Args:
            query: User's question about flight data
            context: Must include session_id for data access
            
        Returns:
            Standardized expert response format
        """
        session_id = context.get('session_id')
        if not session_id:
            return {
                "success": False,
                "error": "Session ID required for flight data analysis",
                "user_message": "I need access to flight data to answer that question.",
                "error_type": "missing_session"
            }
        
        try:
            # Call Log Expert MCP server
            if self.mcp_client:
                # Use MCP protocol
                result = await self.mcp_client.call_tool("log_query", query, {"session_id": session_id})
            else:
                # Direct HTTP call as fallback
                result = await self._direct_http_call(query, session_id)
            
            if result.get('success', False):
                data = result.get('data', {})
                return {
                    "success": True,
                    "data": data,
                    "response": data.get('answer', ''),
                    "error": None,
                    "user_message": None,
                    "error_type": None,
                    "debug_info": f"Log expert method: {data.get('method_used', 'unknown')}"
                }
            else:
                return {
                    "success": False,
                    "error": result.get('error', 'Unknown error'),
                    "user_message": "I encountered an issue analyzing the flight data.",
                    "error_type": "log_expert_error"
                }
                
        except Exception as e:
            self.logger.error(f"[LOG_EXPERT] Consultation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "user_message": "I'm having trouble accessing the flight data analysis system.",
                "error_type": "connection_error"
            }
    
    async def _direct_http_call(self, query: str, session_id: str) -> Dict:
        """Direct HTTP call to Log Expert (fallback)"""
        async with aiohttp.ClientSession() as session:
            payload = {
                "name": "log_query",
                "arguments": {"query": query, "session_id": session_id}
            }
            
            async with session.post(f"{self.log_expert_url}/tool", json=payload) as response:
                return await response.json()
    
    def can_handle_query(self, query: str) -> bool:
        """Determine if this expert can handle the query"""
        query_lower = query.lower()
        
        # Broad matching for flight-related queries
        flight_keywords = [
            "hover", "motion", "flight", "drone", "timeline", "timestamp", 
            "data", "analysis", "when", "how long", "duration", "period",
            "movement", "fastforward", "vehicle", "sequence", "pattern"
        ]
        
        return any(keyword in query_lower for keyword in flight_keywords)
    
    def get_timeout(self) -> int:
        """Timeout for Log Expert consultation (seconds)"""
        return 30
```

**Reference**: Use `backend/modules/experts/px4_expert.py` as template.

---

### **Phase 3: System Integration**

#### ✅ **Task 7: MCP Discovery Updates**
**File**: `backend/agents/mcp_tool_discovery.py`

**Change Required**:
```python
# Find this line (around line 54):
self.discovery_urls = [
    "http://px4-agent:8080",  # PX4 Agent MCP server
]

# Change to:
self.discovery_urls = [
    "http://px4-agent:8080",  # PX4 Agent MCP server
    "http://log-agent:8080",  # Log Expert MCP server
]
```

---

#### ✅ **Task 8: Docker Configuration**
**File**: `docker-compose.yml`

**Add this service**:
```yaml
  log-agent:
    build: ./log_agent
    ports:
      - "8081:8080"
    volumes:
      - ./backend/data:/app/data
      - ./backend/logs:/app/logs
    environment:
      - OLLAMA_BASE_URL=http://ollama:11434
      - LOG_LEVEL=INFO
    networks:
      - app-network
    depends_on:
      - ollama
    restart: unless-stopped
```

---

#### ✅ **Task 9: Log Agent Dockerfile**
**File**: `log_agent/Dockerfile`

```dockerfile
FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY . .

# Create necessary directories
RUN mkdir -p /app/logs /app/data

# Expose port
EXPOSE 8080

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8080/health || exit 1

# Run the server
CMD ["python", "log_mcp_server.py"]
```

---

#### ✅ **Task 10: Requirements File**
**File**: `log_agent/requirements.txt`

```
# Core dependencies
fastapi==0.104.1
uvicorn==0.24.0
aiohttp==3.9.0
numpy==1.24.3
sentence-transformers==2.2.2

# MCP and messaging
pydantic==2.5.0
asyncio-mqtt==0.13.0

# Logging and utilities
python-json-logger==2.0.7
python-multipart==0.0.6

# Optional: for advanced vector operations
scikit-learn==1.3.2
```

---

### **Phase 4: Testing & Validation**

#### ✅ **Task 11: Unit Tests**
**File**: `log_agent/tests/test_components.py`

```python
import pytest
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from schema_introspector import BaseModuleSchemaIntrospector
from semantic_store import FlightDataSemanticStore
from query_processor import HybridQueryProcessor

class TestSchemaIntrospector:
    def test_schema_discovery(self):
        introspector = BaseModuleSchemaIntrospector()
        schema = introspector.build_complete_schema()
        
        # Verify key attributes are discovered
        assert "hover_ts" in schema
        assert "vehicle_motion_ts" in schema
        assert schema["hover_ts"]["type"] == "List[float]"
        
    def test_description_inference(self):
        introspector = BaseModuleSchemaIntrospector()
        desc = introspector.infer_attribute_purpose("hover_ts")
        assert "hover" in desc.lower()

class TestSemanticStore:
    def test_embedding_generation(self):
        # Create mock module
        class MockModule:
            def __init__(self):
                self.hover_ts = [10.0, 20.0, 30.0]
                self.vehicle_motion_ts = [5.0, 15.0]
        
        store = FlightDataSemanticStore()
        module = MockModule()
        
        store.embed_module_attributes(module, "test_session")
        
        # Verify embeddings were created
        assert "test_session" in store.attribute_store
        assert "hover_ts" in store.attribute_store["test_session"]
        
    def test_semantic_search(self):
        # Test query matching
        store = FlightDataSemanticStore()
        # ... test implementation
```

#### ✅ **Task 12: Integration Tests**
**File**: `log_agent/tests/test_integration.py`

```python
import pytest
import asyncio
from log_mcp_server import SemanticLogMCPServer

class TestEndToEndFlow:
    @pytest.mark.asyncio
    async def test_complete_query_flow(self):
        """Test: User query → MCP server → Response"""
        server = SemanticLogMCPServer()
        
        # Mock session with data
        # ... setup test data
        
        # Test query
        result = await server.log_query_tool("when was drone hovering?", "test_session")
        
        # Verify response format
        assert result["success"] == True
        assert "answer" in result["data"]
        assert "overall_confidence" in result["data"]
        assert result["data"]["overall_confidence"] > 0.5
```

#### ✅ **Task 13: Performance Testing**
**File**: `log_agent/tests/test_performance.py`

```python
import time
import asyncio
from log_mcp_server import SemanticLogMCPServer

class TestPerformance:
    @pytest.mark.asyncio
    async def test_query_response_time(self):
        """Verify <200ms response time target"""
        server = SemanticLogMCPServer()
        
        start_time = time.time()
        result = await server.log_query_tool("show hover timestamps", "test_session")
        response_time = time.time() - start_time
        
        assert response_time < 0.2  # 200ms target
        assert result["success"] == True
```

#### ✅ **Task 14: System Integration**
**File**: `backend/tests/test_log_expert_integration.py`

```python
import pytest
from modules.experts.log_expert import SemanticLogExpert

class TestLogExpertIntegration:
    @pytest.mark.asyncio
    async def test_expert_registration(self):
        """Test log expert integrates with chat system"""
        expert = SemanticLogExpert()
        
        # Test capabilities
        caps = expert.get_capabilities()
        assert "flight_data" in caps["query_types"]
        
        # Test query handling
        can_handle = expert.can_handle_query("when was drone hovering?")
        assert can_handle == True
```

#### ✅ **Task 15: End-to-End Validation**
**File**: `integration_tests/test_complete_flow.py`

```python
"""
Complete user flow test:
1. User: "list hover timestamps"
2. Chat agent routes to log expert  
3. Log expert finds hover_ts attribute
4. Returns timestamps with high confidence
"""

@pytest.mark.asyncio
async def test_hover_query_complete_flow():
    # Setup test flight data
    # Send user query through chat agent
    # Verify log expert is called
    # Verify correct hover timestamps returned
    # Verify confidence > 0.8
    pass
```

---

## 🚀 **Implementation Notes**

### **Development Order**
1. Start with Tasks 1-3 (Foundation)
2. Build Task 4 (MCP Server) 
3. Add Tasks 5-6 (Integration)
4. Configure Tasks 7-10 (Docker/System)
5. Implement Tasks 11-15 (Testing)

### **Key Integration Points**
- **Session Management**: Must call `SessionDataManager.store_processed_module()` after ULog processing
- **MCP Discovery**: Log agent will be auto-discovered by existing system
- **Response Format**: Must match PX4 expert format for chat agent compatibility

### **Testing Strategy**
- Unit test each component independently
- Integration test MCP communication
- Performance test with real flight data
- End-to-end test complete user scenarios

### **Success Criteria**
- ✅ User asks "list hover timestamps" → Gets actual hover_ts data
- ✅ No hardcoded query patterns (dynamic attribute discovery)
- ✅ >85% accuracy on flight data questions
- ✅ Seamless integration with existing chat system

This implementation will create a truly dynamic Log Expert that eliminates hardcoding while providing intelligent flight data analysis capabilities.

---

## 🧹 **Post-Implementation Cleanup Plan**

**⚠️ IMPORTANT**: Only perform this cleanup AFTER log_agent is fully implemented and working correctly. This removes legacy architectural debt.

### **Phase 1: Validate New System**
Before any cleanup, ensure:
- ✅ log_agent responds to queries correctly
- ✅ AgenticChatAgent discovers log_agent via MCP
- ✅ End-to-end flow works: User → AgenticChatAgent → log_agent
- ✅ Performance meets targets (<200ms)

### **Phase 2: Legacy Expert System Cleanup**

#### **Files to Remove** (Legacy Expert Wrapper System)
```bash
# Remove entire legacy expert wrapper directory
rm -rf backend/modules/experts/

# Remove unused agent framework  
rm backend/agents/base_agent.py
rm backend/agents/chat_agent_confidence.py  # If not used by AgenticChatAgent

# Remove related test files
rm -rf backend/tests/agents/test_chat_agent_integration.py
rm -rf backend/tests/agents/test_confidence_chat_agent.py
```

#### **Files to Keep** (Current Active System)
```bash
# Keep active agentic system
backend/agents/agentic_chat_agent.py     ✅ Main chat handler
backend/agents/mcp_tool_discovery.py    ✅ Tool discovery
backend/agents/summary_agent.py         ✅ If still used

# Keep MCP microservices
px4_agent/                              ✅ Working MCP service
log_agent/                              ✅ New MCP service
```

#### **Code References to Update**
```bash
# Search for and remove imports of legacy expert system
grep -r "from.*experts" backend/
grep -r "import.*experts" backend/

# Common imports to remove:
# from modules.experts.base_expert import BaseExpert
# from modules.experts.px4_expert import PX4Expert  
# from modules.experts.multi_expert_manager import MultiExpertManager
```

#### **Configuration Cleanup**
```bash
# Remove expert-related config sections if they exist
backend/config/expert_config.yaml       # Remove if exists
backend/config/confidence_config.yaml   # Clean up expert references
```

### **Phase 3: Documentation Updates**

#### **Update Architecture Documentation**
```markdown
# OLD ARCHITECTURE (Remove references to):
User → Expert Wrapper → MCP Server

# NEW ARCHITECTURE (Document this):
User → AgenticChatAgent → MCP Discovery → MCP Microservices (px4_agent, log_agent)
```

#### **Update README and Docs**
- Remove references to "expert wrapper system"
- Document MCP microservice pattern
- Update deployment instructions to reflect simplified architecture

### **Phase 4: Validation After Cleanup**

#### **Testing Checklist**
- [ ] All user queries still work correctly
- [ ] No broken imports or missing dependencies
- [ ] Docker compose starts successfully
- [ ] MCP discovery still finds all tools
- [ ] Performance hasn't degraded

#### **Rollback Plan**
```bash
# If cleanup breaks something, restore from git:
git checkout HEAD~1 -- backend/modules/experts/
git checkout HEAD~1 -- backend/agents/base_agent.py
```

### **Benefits of This Cleanup**

1. **Clearer Architecture**: Single responsibility - AgenticChatAgent handles routing, MCP services handle expertise
2. **Reduced Maintenance**: No duplicate expert wrapper code to maintain
3. **Better Performance**: Eliminates extra abstraction layer
4. **Easier Development**: New experts just need MCP microservice, no wrapper
5. **Less Confusion**: No more "which expert system am I looking at?"

### **Estimated Cleanup Time**
- **Analysis**: 2 hours (identify all legacy references)
- **Removal**: 1 hour (delete files and update imports)  
- **Testing**: 3 hours (validate system still works)
- **Total**: ~6 hours

This cleanup will result in a clean, maintainable architecture following the established MCP microservice pattern.