# PX4 MCP Server

A Model Context Protocol (MCP) server that provides PX4 Autopilot expertise and code search capabilities to any chat agent.

## 🚀 Overview

The PX4 MCP Server encapsulates the sophisticated PX4 chatbot functionality and exposes it as MCP tools that any chat agent can use. This allows any MCP-compatible chat agent to access PX4 domain knowledge, search PX4 code, and get expert responses about PX4 autopilot systems.

## ✨ Features

- **Comprehensive PX4 Knowledge**: Access to flight modes, sensors, calibration procedures, and common issues
- **Code Search**: Semantic search through the entire PX4 codebase
- **Expert Responses**: AI-powered responses with context from PX4 documentation and code
- **Response Evaluation**: Built-in evaluation and improvement of responses
- **Domain Expertise**: Specialized knowledge about PX4 autopilot systems

## 🛠️ Available Tools

### Core Tools

1. **`px4_query`** - Process PX4-related queries with comprehensive responses
   - Input: `query` (string), `include_evaluation` (boolean, optional), `max_context_chunks` (integer, optional)
   - Output: Detailed response with context and evaluation

2. **`px4_code_search`** - Search PX4 codebase for relevant code snippets
   - Input: `query` (string), `max_results` (integer, optional)
   - Output: Relevant code snippets with metadata

3. **`px4_domain_knowledge`** - Get PX4 domain knowledge for specific topics
   - Input: `topic` (string)
   - Output: Domain-specific knowledge and information

4. **`px4_question_categorize`** - Categorize PX4-related questions
   - Input: `question` (string)
   - Output: Question category (flight_operations, configuration, troubleshooting, etc.)

### Specialized Tools

5. **`px4_flight_modes`** - Get available flight modes for vehicle types
   - Input: `vehicle_type` (string, optional) - multicopter, fixed_wing, vtol
   - Output: List of available flight modes

6. **`px4_common_issues`** - Get common PX4 issues by category
   - Input: `category` (string, optional) - calibration, flight_issues, etc.
   - Output: List of common issues and solutions

7. **`px4_sensor_calibration`** - Get sensor calibration information
   - Input: `sensor_type` (string, optional) - accelerometer, gyroscope, magnetometer, etc.
   - Output: Calibration procedures and information

8. **`px4_flight_modes_info`** - Get detailed flight mode information
   - Input: `mode_name` (string, optional), `vehicle_type` (string, optional)
   - Output: Detailed information about specific flight modes

## 📦 Installation

### Prerequisites

- Python 3.8 or higher
- PX4 firmware repository (optional, for full functionality)
- OpenAI API key (optional, for AI-powered responses)

### Quick Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/your-org/px4-mcp-server.git
   cd px4-mcp-server
   ```

2. **Run the setup script**:
   ```bash
   python setup_mcp_server.py
   ```

3. **Configure your environment**:
   ```bash
   # Edit .env file and add your OpenAI API key
   nano .env
   ```

4. **Generate embeddings** (if PX4 firmware is available):
   ```bash
   python embedding_generator.py
   ```

## 🔧 Configuration

### Environment Variables

Create a `.env` file with the following variables:

```bash
# OpenAI API Key for advanced AI-powered responses
OPENAI_API_KEY=your_openai_api_key_here

# Optional: Use a different OpenAI model
OPENAI_MODEL=gpt-4-turbo

# Optional: Enable more detailed logging
LOG_LEVEL=INFO

# Optional: Use a different embedding model
EMBEDDING_MODEL=all-MiniLM-L6-v2

# MCP Filesystem Configuration
MCP_FILESYSTEM_ENABLED=true
MCP_FILESYSTEM_TIMEOUT=30
```

### MCP Server Configuration

The server can be configured via the `mcp-server-px4.json` file:

```json
{
  "name": "px4-mcp-server",
  "description": "MCP Server for PX4 Autopilot expertise and code search",
  "version": "1.0.0",
  "command": "python",
  "args": ["px4_mcp_server_stdlib.py"],
  "env": {
    "PYTHONPATH": ".",
    "MCP_FILESYSTEM_ENABLED": "true"
  }
}
```

## 🚀 Usage

### Starting the Server

```bash
# Start the MCP server
python px4_mcp_server_stdlib.py
```

### Integration with Chat Agents

#### Claude Desktop

Add to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "px4": {
      "command": "python",
      "args": ["px4_mcp_server_stdlib.py"],
      "env": {
        "PYTHONPATH": ".",
        "MCP_FILESYSTEM_ENABLED": "true"
      }
    }
  }
}
```

#### Other MCP-Compatible Agents

Most MCP-compatible chat agents can integrate with this server by adding the server configuration to their MCP settings.

### Example Usage

Once integrated, you can use the tools in your chat agent:

```
User: "What flight modes are available for multicopters?"

Agent: [Uses px4_flight_modes tool]
- Position Mode
- Altitude Mode
- Stabilized Mode
- Acro Mode
- Orbit Mode
- Takeoff Mode
- Land Mode
- Hold Mode
- Follow Me Mode
- Mission Mode
- Return Mode
- Offboard Mode

User: "How do I calibrate the accelerometer?"

Agent: [Uses px4_sensor_calibration tool]
The accelerometer calibration in PX4 involves...
[Detailed calibration procedure]

User: "What happens when communication is lost during a mission?"

Agent: [Uses px4_query tool]
When communication is lost during a mission, PX4 has several safety mechanisms...
[Comprehensive response with code references]
```

## 🏗️ Architecture

### Components

1. **PX4MCPServer**: Main server class that handles MCP protocol
2. **EnhancedPX4ChatBot**: Core chatbot functionality
3. **PX4KnowledgeBase**: Domain knowledge and categorization
4. **PX4EvaluationPipeline**: Response evaluation and improvement
5. **FilesystemMCPClient**: File system access for code search

### Data Flow

```
Chat Agent → MCP Protocol → PX4MCPServer → EnhancedPX4ChatBot → Response
                                    ↓
                            PX4KnowledgeBase
                                    ↓
                            PX4EvaluationPipeline
```

## 🔍 Code Search Capabilities

The server provides semantic search through the PX4 codebase:

- **Vector Search**: Uses sentence transformers for semantic similarity
- **Context Re-ranking**: Advanced re-ranking based on relevance and quality
- **Code Snippets**: Returns relevant code with metadata
- **File Information**: Includes file paths, scores, and content

## 🧪 Testing

### Unit Tests

```bash
# Run tests
python -m pytest tests/

# Run with coverage
python -m pytest tests/ --cov=px4_mcp_server_stdlib
```

### Integration Tests

```bash
# Test server startup
python px4_mcp_server_stdlib.py --test

# Test with sample queries
python test_mcp_integration.py
```

## 📊 Performance

### Benchmarks

- **Query Processing**: ~2-5 seconds for typical queries
- **Code Search**: ~1-3 seconds for semantic search
- **Response Generation**: ~3-8 seconds with AI evaluation
- **Memory Usage**: ~500MB-1GB depending on embeddings size

### Optimization

- **Caching**: Responses are cached for repeated queries
- **Lazy Loading**: Components are initialized on first use
- **Async Processing**: Non-blocking operations for better performance

## 🤝 Contributing

### Development Setup

1. **Fork the repository**
2. **Create a feature branch**:
   ```bash
   git checkout -b feature/new-tool
   ```
3. **Make your changes**
4. **Add tests** for new functionality
5. **Submit a pull request**

### Adding New Tools

To add a new MCP tool:

1. **Define the tool** in `MCP_TOOLS` dictionary
2. **Implement the handler** in `PX4MCPServerProtocol`
3. **Add tests** for the new tool
4. **Update documentation**

Example:

```python
# Add to MCP_TOOLS
"px4_new_tool": {
    "description": "Description of the new tool",
    "inputSchema": {
        "type": "object",
        "properties": {
            "param": {"type": "string", "description": "Parameter description"}
        },
        "required": ["param"]
    }
}

# Add handler
elif tool_name == "px4_new_tool":
    result = await self.server.new_tool_function(arguments["param"])
    return {"content": [{"type": "text", "text": result}]}
```

## 📚 Documentation

### API Reference

- **PX4MCPServer**: Main server class
- **PX4QueryResult**: Query result data structure
- **MCP_TOOLS**: Tool definitions and schemas

### Examples

See the `examples/` directory for usage examples and integration patterns.

## 🐛 Troubleshooting

### Common Issues

1. **Import Errors**: Ensure all dependencies are installed
   ```bash
   pip install -r requirements.txt
   ```

2. **PX4 Firmware Not Found**: Clone the repository
   ```bash
   git clone https://github.com/PX4/PX4-Autopilot.git PX4_firmware
   ```

3. **OpenAI API Errors**: Check your API key in `.env`
   ```bash
   OPENAI_API_KEY=your_actual_key_here
   ```

4. **MCP Connection Issues**: Check server configuration
   ```bash
   python px4_mcp_server_stdlib.py --debug
   ```

### Logging

Enable debug logging:

```bash
LOG_LEVEL=DEBUG python px4_mcp_server_stdlib.py
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- PX4 Development Team for the excellent autopilot system
- MCP Protocol team for the Model Context Protocol
- OpenAI for providing the AI capabilities
- The open-source community for various dependencies

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/your-org/px4-mcp-server/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-org/px4-mcp-server/discussions)
- **Documentation**: [PX4 Docs](https://docs.px4.io/)
- **MCP Protocol**: [MCP Documentation](https://modelcontextprotocol.io/)

---

**Made with ❤️ for the PX4 and MCP communities** 