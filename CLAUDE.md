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

## Claude Alignment: Context Workflow

Follow the 5-step context workflow for every feature/bug and keep session context in `docs/context/SESSIONS/`:
- 1) Discuss → `01_DISCUSS.md`
- 2) Plan → `02_PLAN.md`
- 3) TODO → `03_TODO.md` (what, why, how, tests)
- 4) Feedback → `04_FEEDBACK.md`
- 5) Summary → `05_SUMMARY.md`

Operational rules for Claude:
- Prefer updating the active session files over long free-form replies.
- Cite exact files/functions changed using inline code (`path/to/file.py`).
- When you finish a task, ensure `05_SUMMARY.md` is concise and high-signal.
- Use `backend/scripts/new_context_session.py <slug>` to scaffold a new session.
- Treat `README.md` as project overview and `docs/context/PROCESS.md` as the workflow source of truth.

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