# Log Expert Agent

A dynamic Log Expert MCP microservice that uses semantic search and schema introspection to provide intelligent flight data analysis.

## 🎯 Overview

The Log Expert Agent eliminates hardcoded query patterns by dynamically discovering BaseLogParserModule attributes and using semantic search to match user queries with relevant flight data.

**Architecture**: `User → AgenticChatAgent → MCP Discovery → log_agent (microservice)`

## 🚀 Features

- **Dynamic Schema Introspection**: Automatically discovers BaseLogParserModule attributes without hardcoding
- **Semantic Search**: Uses vector embeddings to match natural language queries with flight data
- **Hybrid Approach**: Combines semantic search with schema-based fallback for robust query handling
- **MCP Protocol**: Follows the established MCP microservice pattern for seamless integration
- **Session Management**: Handles multiple flight data sessions with proper isolation

## 📁 Structure

```
log_agent/
├── schema_introspector.py    # Dynamic attribute discovery
├── semantic_store.py         # Vector embeddings and search
├── query_processor.py        # Hybrid query processing logic
├── log_mcp_server.py         # MCP server implementation
├── log_api_server.py         # HTTP API server
├── test_log_agent.py         # Test suite
├── requirements.txt          # Dependencies
├── Dockerfile               # Container configuration
└── README.md               # This file
```

## 🔧 Components

### Schema Introspector
- Dynamically inspects BaseLogParserModule class structure
- Infers attribute purposes from naming patterns
- Categorizes data types (timestamps, lists, objects)
- Provides intelligent descriptions for attributes

### Semantic Store
- Uses sentence-transformers for vector embeddings
- Caches embeddings for performance
- Performs cosine similarity search
- Handles multiple sessions with isolation

### Query Processor
- Implements hybrid semantic + schema approach
- Falls back to keyword matching when semantic search fails
- Calculates dynamic confidence scores
- Generates human-readable responses

### MCP Server
- Implements MCP protocol for tool discovery
- Provides tools for querying, session management, and statistics
- Handles error cases gracefully
- Integrates with existing AgenticChatAgent system

## 🛠️ Installation

### Local Development

1. **Install dependencies**:
   ```bash
   cd log_agent
   pip install -r requirements.txt
   ```

2. **Run tests**:
   ```bash
   python test_log_agent.py
   ```

3. **Start the server**:
   ```bash
   python log_api_server.py
   ```

### Docker

1. **Build the container**:
   ```bash
   docker build -t log-agent .
   ```

2. **Run the container**:
   ```bash
   docker run -p 8082:8080 log-agent
   ```

### Docker Compose

The log-agent is included in the main docker-compose.yml:

```bash
docker-compose up log-agent
```

## 🔌 API Endpoints

### Health Check
```http
GET /health
```

### List Tools
```http
GET /tools
```

### Query Flight Data
```http
POST /tool
Content-Type: application/json

{
  "name": "log_query",
  "arguments": {
    "query": "when was the drone hovering?",
    "session_id": "session_123"
  }
}
```

### Session Management
```http
GET /sessions                    # List all sessions
GET /session/{session_id}        # Get session info
DELETE /session/{session_id}     # Clear session
POST /embed                      # Embed session data
```

### Statistics
```http
GET /stats
```

## 🧪 Testing

Run the comprehensive test suite:

```bash
python test_log_agent.py
```

Tests cover:
- Schema introspection functionality
- Semantic store operations
- Query processing pipeline
- MCP server functionality
- Request handling

## 🔄 Integration

### With AgenticChatAgent

The log-agent is automatically discovered by the MCP tool discovery system:

```python
# In backend/agents/mcp_tool_discovery.py
self.discovery_urls = [
    "http://px4-agent:8080",  # PX4 Agent MCP server
    "http://log-agent:8080",  # Log Expert MCP server
]
```

### Session Data Flow

1. **Flight data processed** → BaseLogParserModule created
2. **Module stored** → Session ID assigned
3. **Log agent notified** → Module embedded for semantic search
4. **User query** → AgenticChatAgent routes to log-agent
5. **Semantic search** → Relevant attributes found
6. **Response generated** → User gets intelligent answer

## 📊 MCP Tools

### log_query
Main tool for querying flight data using natural language.

**Input**:
- `query`: Natural language query about flight data
- `session_id`: Session ID for flight data

**Output**:
- `answer`: Human-readable response
- `overall_confidence`: Confidence score (0.0-1.0)
- `data_sources`: List of attributes used
- `method_used`: "semantic_search" or "schema_fallback"
- `knowledge_gaps`: Areas where data is missing
- `suggested_experts`: Other experts that might help

### get_session_info
Get information about a specific session.

### list_sessions
List all available sessions.

### clear_session
Clear a session and its data.

### get_stats
Get server statistics and health information.

## 🎯 Example Queries

The log-agent can handle queries like:

- "When was the drone hovering?"
- "Show me the motion timestamps"
- "What are the fast forward periods?"
- "List the hover time windows"
- "Are there any errors in the flight data?"
- "What's the health status of the drone?"

## 🔍 Success Criteria

- ✅ User asks "list hover timestamps" → Gets actual hover_ts data
- ✅ No hardcoded query patterns (dynamic attribute discovery)
- ✅ >85% accuracy on flight data questions
- ✅ Seamless integration with existing chat system

## 🚨 Troubleshooting

### Common Issues

1. **Import errors**: Ensure backend path is correctly added
2. **Embedding model not loading**: Check sentence-transformers installation
3. **Session not found**: Verify session ID and data embedding
4. **Low confidence scores**: Check if semantic search is working

### Debug Mode

Enable debug logging by setting environment variable:
```bash
export LOG_LEVEL=DEBUG
```

### Health Check

Monitor the service health:
```bash
curl http://localhost:8082/health
```

## 📈 Performance

- **Response time**: <200ms target
- **Memory usage**: Optimized with embedding caching
- **Scalability**: Session-based isolation supports multiple users
- **Reliability**: Graceful error handling and fallback mechanisms

## 🔮 Future Enhancements

- Advanced query understanding with LLM integration
- Real-time data streaming support
- Enhanced confidence scoring algorithms
- Integration with more flight data sources
- Performance optimizations for large datasets 