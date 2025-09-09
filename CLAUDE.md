# ULog Parser Web Application - CLAUDE.md

## Project Overview

This is a comprehensive flight data analysis web application that processes PX4 ULog files and provides real-time AI-powered analysis. The system consists of a React frontend, Python backend with AI agents, and integrates with local LLM models for intelligent flight data insights.

## Architecture

### System Components

- **Frontend**: React application with WebSocket support for real-time updates
- **Backend**: Python Flask-based API gateway with agent-based architecture
- **AI Integration**: Local Ollama server running Llama 3.2 model
- **MCP Server**: PX4 Agent (`px4_agent/`) acts as a codebase expert via MCP protocol
- **Data Processing**: ULog parsing, health checks, and parameter analysis
- **Real-time Communication**: WebSocket integration for streaming AI responses

### Key Features

1. **Real-time AI Analysis**: Streaming AI summaries of flight data with WebSocket updates
2. **Comprehensive Health Checks**: 11+ automated health check categories (IMU, GPS, battery, actuators, etc.)
3. **Interactive Chat Interface**: Context-aware Q&A about specific flight data
4. **Parameter Analysis**: Automatic parameter diff generation and comparison
5. **Export Capabilities**: Download analysis reports, parameter diffs, and app logs

## Technology Stack

### Backend (`backend/`)
- **Framework**: Python Flask with Socket.IO
- **Architecture**: Agent-based system with Simple Session Manager
- **AI/LLM**: Ollama client with Llama 3.2 model
- **Data Processing**: Custom ULog parsers and health check algorithms
- **Real-time**: WebSocket server for live updates

### Frontend (`frontend/`)
- **Framework**: React with CSS Grid Layout
- **Real-time**: Socket.IO client for WebSocket communication
- **UI**: Responsive design with resizable components
- **State Management**: Parent-child component data flow

### PX4 Agent MCP Server (`px4_agent/`)
- **Purpose**: Acts as a codebase expert for the ULog parser application
- **Protocol**: Model Context Protocol (MCP) server
- **Capabilities**: Provides deep context about PX4 firmware, parameters, and flight data
- **Integration**: Called by main application to enhance analysis accuracy

## Directory Structure

```
ulog_parser_webapp/
├── backend/                    # Python backend application
│   ├── modules/               # Agent modules and session management
│   ├── config/               # Configuration files and thresholds
│   ├── utils/                # Utility functions for parsing and validation
│   ├── data/                 # Flight data storage
│   ├── logs/                 # Application logs and analysis reports
│   └── ulog_api_gateway.py   # Main API gateway
├── frontend/                  # React frontend application
│   ├── src/                  # React components and assets
│   ├── public/               # Static assets
│   └── package.json          # Frontend dependencies
├── px4_agent/                # MCP server for PX4 expertise
│   ├── PX4_firmware/         # PX4 firmware codebase for reference
│   ├── px4_mcp_server.py     # Main MCP server implementation
│   ├── px4_embeddings/       # Vector embeddings for code search
│   └── README.md             # MCP server documentation
├── docker-compose.yml        # Container orchestration
└── README.md                 # Main project documentation
```

## Key Commands

### Development
```bash
# Start the application
docker-compose up

# Build and start
docker-compose up --build

# Stop and reset
sudo ./docker-reset.sh
```

### Testing
- Frontend tests: `npm test` in `frontend/`
- Backend tests: Check `backend/` for test files
- MCP server tests: `python test_mcp_server.py` in `px4_agent/`

## Configuration

### Environment Variables
- Docker configuration in `docker-compose.yml`
- Backend config in `backend/config/`
- Frontend config in `frontend/package.json`

### LLM Configuration
- Ollama settings in `backend/ollama.yaml`
- Model: Llama 3.2 (local deployment)
- Streaming: Real-time token-by-token responses

### Health Check Thresholds
- Drone-specific thresholds in `backend/config/drone_thresholds/`
- Support for Astro (v1.5.18+) and Altax (v1.3.6+) firmware versions

## Data Flow

1. **File Upload**: User uploads ULog file via React frontend
2. **Session Creation**: Backend creates processing session
3. **Background Processing**: ULog parsing and health analysis
4. **AI Analysis**: Automatic AI summary generation with streaming
5. **Real-time Updates**: WebSocket events update frontend in real-time
6. **Chat Interface**: Context-aware Q&A using processed flight data
7. **Export**: Generate parameter diffs, logs, and analysis reports

## MCP Integration

The `px4_agent/` directory contains an MCP (Model Context Protocol) server that acts as a codebase expert:

- **Purpose**: Provides deep context about PX4 firmware and flight data analysis
- **Protocol**: Standard MCP server implementation
- **Usage**: Called by main application to enhance analysis accuracy
- **Data**: Includes PX4 firmware codebase and vector embeddings for intelligent code search

## Deployment

### Local Development
```bash
docker-compose up
```
Access at: http://localhost:3000

### Production (AWS)
- Currently hosted on personal AWS instance
- Access via: https://tinyurl.com/parseulg
- Deployment via rsync to EC2 instance

### Docker Configuration
- Multi-container setup with frontend, backend, and dependencies
- Ollama server for local LLM deployment
- Persistent data volumes for flight data and logs

## Health Check Criteria

### Pass/Fail Guidelines
**For Astro firmware:**
- **FAIL** if any of these are RED: Actuator data, IMU data check, CPU & RAM usage, position/velocity/altitude tracking, EKF innovations, Input RC, Validate FW Check
- **CONDITIONAL** for Battery health: If battery current at hover is slightly out of range (12-18A) with <10 errors, may still pass

### Supported Versions
- **Astro**: v1.5.18+ 
- **Altax**: v1.3.6+

## Logging and Monitoring

### Application Logs
- Frontend logs: `logs/frontend.log`
- Backend logs: `backend/logs/`
- LLM interactions: `backend/logs/llm/llm_interactions.log`

### Analysis Reports
- Parameter diffs: `backend/logs/param_diff_log/`
- Health check reports: `backend/logs/ulog_parser_app_report/`

## Development Guidelines

1. **Backend Development**: Focus on `backend/` directory, use agent-based architecture
2. **Frontend Development**: React components in `frontend/src/`
3. **MCP Server**: Enhance PX4 expertise in `px4_agent/`
4. **Testing**: Comprehensive testing for all components
5. **Documentation**: Update README files for major changes

### **CRITICAL: No Fallback Policy**

**RULE**: Never implement fallback mechanisms that mask configuration or dependency failures.

**WHY**: Fallbacks allow systems to "work" with hardcoded values, preventing proper configuration implementation and masking real problems. This leads to misleading "completion" claims when the system isn't actually production-ready.

**IMPLEMENTATION**:
```python
# ❌ WRONG - Fallback masks real problems
try:
    config = load_config()
    threshold = config.confidence_threshold
except:
    threshold = 0.75  # Fallback - BAD!

# ✅ CORRECT - Fail fast, force proper implementation
if not CONFIG_AVAILABLE:
    raise RuntimeError(
        "CRITICAL: Configuration system not available. "
        "Component requires proper configuration setup. "
        "No fallback values allowed - fix configuration first."
    )

config = get_config()  # Will fail if not properly configured
threshold = config.confidence.direct_response
```

**ENFORCEMENT**: All components must fail fast when dependencies are missing. Use the code review tool to detect and eliminate fallback mechanisms.

## Claude Alignment: Context Workflow (Simplified)

Use a single active file: `docs/context/ACTIVE.md`. Append concise bullets under:
- 1) Discuss
- 2) Plan
- 3) TODO (what, why, how, tests)
- 4) Feedback
- 5) Summary

Operational rules for Claude:
- Prefer appending to `ACTIVE.md` via short bullets over long chat.
- Cite exact files/functions with backticks (e.g., `backend/modules/agents/chat_agent.py`).
- Use `backend/scripts/update_context.py <section> <text> [--target active|split|both]` to update sections or split files (`discussion.md`, `plan.md`, `todo.md`, `feedback.md`, `issues.md`, `summary.md`).
- Treat `README.md` as overview and `docs/context/PROCESS.md` as process reference.

### Claude Code Slash Commands

Available context management commands (type `/` to see menu):

- **`/update-progress [component]`** - Sync context files with actual implementation state
  - Analyzes recent commits and verifies completion claims vs reality
  - Updates context files to reflect current state honestly
  - Focus on specific component if provided

- **`/lessons-learned [scope]`** - Extract reusable patterns from implementations  
  - Analyzes what worked/failed and extracts universal principles
  - Creates pattern/anti-pattern documentation for future projects
  - Scope: universal, project, docker, architecture

## Architecture Review Guidelines

### **Multi-Perspective Review Requirements**
Complex changes require different expert viewpoints:
- **Security Focus**: Authentication, input validation, exposed endpoints
- **Architecture Focus**: Request flows, integration patterns, scalability
- **Implementation Focus**: Protocol compliance, specific technical details

### **Integration Change Checklist**
Before any major integration changes:
- [ ] Map complete request/response flows
- [ ] Identify all implementations of the same functionality  
- [ ] Test integration scenarios end-to-end
- [ ] Remove deprecated code paths completely
- [ ] Document new patterns and contracts

### **Red Flags Requiring Deep Analysis**
- Multiple implementations of same functionality
- Service-to-service communication failures (404s, timeouts)
- Recursive service dependencies
- Legacy code active after upgrades

## External Dependencies

- **Ollama**: Local LLM server (Llama 3.2)
- **Docker**: Container orchestration
- **Node.js**: Frontend build system
- **Python 3.x**: Backend runtime
- **Socket.IO**: Real-time communication
- **ChromaDB**: Vector database for embeddings (in px4_agent)