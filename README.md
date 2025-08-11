# Flight Data Analysis App - Docker web tool - React, Python

## System Architecture

```mermaid
graph TB
    %% Frontend Layer
    subgraph "Frontend (React)"
        UI[React App]
        WS[WebSocket Client]
        Chat[Chat Interface]
        AI[AI Summary Component]
        Upload[File Upload]
    end

    %% Backend Layer
    subgraph "Backend (Python)"
        Gateway[API Gateway<br/>ulog_api_gateway.py]
        SessionMgr[Simple Session Manager<br/>Flight Processing]
        WSServer[WebSocket Server<br/>Socket.IO]
        
        subgraph "Agents"
            SummaryAgent[Summary Agent<br/>AI Analysis]
            ChatAgent[Chat Agent<br/>Q&A Interface]
        end
        
        subgraph "LLM Integration"
            Ollama[Ollama Client<br/>Local LLM]
            Templates[Template Manager<br/>Prompts]
        end
        
        subgraph "Processing"
            Parser[ULog Parser<br/>Flight Data]
            Analyzer[Health Check Analyzer]
        end
    end

    %% External Services
    subgraph "External"
        LLM_Server[Ollama Server<br/>Llama 3.2 Model]
        FileSystem[File System<br/>ULog Files & Logs]
    end

    %% Data Flow
    UI -->|Upload ULog| Gateway
    Gateway -->|Create Session| SessionMgr
    SessionMgr -->|Process File| Parser
    Parser -->|Health Data| Analyzer
    Analyzer -->|Results| SessionMgr
    
    %% WebSocket Communication
    SessionMgr <-->|Status Updates| WSServer
    WSServer <-->|Real-time Events| WS
    WS -->|Updates| UI
    
    %% AI Processing Flow
    SessionMgr -->|Auto-trigger| SummaryAgent
    SummaryAgent -->|LLM Request| Ollama
    Ollama -->|API Call| LLM_Server
    LLM_Server -->|Streaming Response| Ollama
    Ollama -->|Stream Chunks| SummaryAgent
    SummaryAgent -->|WebSocket Events| WSServer
    
    %% Chat Flow
    Chat -->|User Message| Gateway
    Gateway -->|Route to Agent| ChatAgent
    ChatAgent -->|Context + Query| Ollama
    Ollama -->|Response| ChatAgent
    ChatAgent -->|Answer| Chat
    
    %% Template System
    Templates -->|Prompts| SummaryAgent
    Templates -->|Prompts| ChatAgent
    
    %% File Storage
    Parser <-->|Read/Write| FileSystem
    Gateway <-->|Logs| FileSystem

    %% Styling
    classDef frontend fill:#e1f5fe
    classDef backend fill:#f3e5f5  
    classDef external fill:#fff3e0
    classDef agents fill:#e8f5e8
    classDef llm fill:#fce4ec
    
    class UI,WS,Chat,AI,Upload frontend
    class Gateway,SessionMgr,WSServer backend
    class SummaryAgent,ChatAgent agents
    class Ollama,Templates,LLM_Server llm
    class Parser,Analyzer,FileSystem external
```

## Key Features

### 🚀 **Real-time AI Analysis**
- **Streaming AI Summaries**: Watch AI analysis generate in real-time as the model processes your flight data
- **WebSocket Integration**: Instant updates on processing status and AI generation progress
- **Smart Caching**: Avoid regenerating analyses for the same flight data

### 🔍 **Comprehensive Health Checks**
- **Automated Analysis**: 11+ health check categories including IMU, GPS, battery, actuators
- **Pass/Fail Indicators**: Clear visual indicators (green/red) for flight log validation
- **Detailed Diagnostics**: Timestamp-precise error detection and reporting

### 💬 **Interactive Chat Interface**
- **Context-Aware Q&A**: Ask questions about your specific flight data
- **LLM-Powered**: Leverage local Llama 3.2 model for intelligent responses
- **Flight-Specific Context**: Chat agent has full context of your processed flight data

### 📊 **Advanced Data Processing**
- **ULog Parsing**: Complete parsing of PX4 ULog flight data files
- **Multi-Modal Analysis**: Support for single files and batch processing
- **Export Capabilities**: Download parameter diffs, app logs, and analysis reports

## Data Flow Architecture

### 1. **File Processing Pipeline**
```
ULog Upload → Session Creation → Background Processing → Health Analysis → Results Storage
```

### 2. **AI Analysis Pipeline**
```
Processing Complete → Auto-trigger AI → Template Generation → LLM Streaming → Real-time Display
```

### 3. **WebSocket Event System**
```
Backend Events → Socket.IO Server → Frontend WebSocket Client → UI Updates
```

## Technical Implementation

### **Backend Architecture**
- **Simple Session Manager**: Replaced complex LangGraph orchestrator with lightweight session-based flight processing
- **WebSocket Integration**: Real-time bi-directional communication using Socket.IO
- **Agent System**: Modular AI agents for different tasks (Summary, Chat) with shared LLM client
- **Concurrent Processing**: Background thread execution for file processing and AI generation

### **Frontend Architecture**  
- **React Components**: Modular component architecture with state management
- **Real-time Updates**: WebSocket client for live streaming of AI responses
- **Responsive UI**: Resizable grid layout with sidebar navigation
- **State Synchronization**: Parent-child component data flow for streaming content

### **AI/LLM Integration**
- **Local LLM**: Ollama server running Llama 3.2 model for privacy and performance
- **Streaming Responses**: Real-time token-by-token AI response streaming
- **Template System**: Structured prompt templates for consistent AI interactions  
- **Context Management**: Flight-specific context injection for relevant responses

### **Key Technologies**
- **Frontend**: React, Socket.IO Client, CSS Grid Layout
- **Backend**: Python Flask, Socket.IO Server, Threading, Agent Pattern
- **AI/ML**: Ollama, Llama 3.2, Template-based Prompting
- **Data Processing**: Custom ULog parsers, Health check algorithms
- **Infrastructure**: Docker Compose, Multi-container deployment

## Using the Tool
This is currently getting hosted on my personal aws, to access it visit: 
https://tinyurl.com/parseulg

1. Upload a ulog file. Green tabs indicate a pass, and red tabs indicate a failed/need inspection check.
2. FAILED checks: For the checks that failed, click on the tab with errors, it will expand and show the faile values with timestamps in milliseconds. To inspect further use PlotJuggler, for comparing timestamps with auterion suite logs, or logs.px4.io, convert timestams from seconds to minutes
3. Param Diff:  For every log file uploaded, you can download this with download button 
Internally it stores them at: ulog_parser_webapp/backend/logs/param_diff_log
4. App log: Stores timestamps and values for the failed test in a txt file for future reference and better debugging. Timestamps are in seconds
It stores them at : ulog_parser_webapp/backend/ogs/ulog_parser_app_report

## PASS/FAIL: CRITERIA/GUIDE: 
For astro FAIL if: 
 - Any of these topcis are RED: Actuator data, IMU data check, cpu & ram usage check, pos vel alt tracking, ekf innovations check, Input RC check, Validate FW Check 
 - If Battery health check is red, then click on it, if battery current check at hover is just out for range (12, 18) like say 20, it will be marked as red, and total number of those errors is < 10, then >this check can be passed, since its only slightly out of range, and not too many errors, else FAIL. All the other checks must be green, else FAIL.  

### Constraints
- Min support version for : astro: v1.5.18 altax: v1.3.6

## Dev instructions: 

### To start the tool 
docker-compose up

### To stop the tool
run the bash script below, located in root folder
sudo ./docker-util.sh reset 

### To build the tool 
docker-compose up --build

### Docker Utilities
The project includes a comprehensive Docker management utility:

```bash
# Check system status and get recommendations
./docker-util.sh status

# Smart project reset (preserves data, ~3 min rebuild)
./docker-util.sh reset

# Nuclear system cleanup (destroys everything, ~20 min rebuild)
./docker-util.sh clean
```

**Note**: The older `docker-reset.sh` and `docker-reset-soft.sh` scripts are deprecated and will be removed in a future update.

### To ssh into aws: 
ssh -i "vdapps.pem" ec2-user@ec2-54-86-22-182.compute-1.amazonaws.com

### To update aws with new code, issue command: 
rsync -av -e "ssh -i vdapps.pem"     --exclude=".*/"     --exclude="*/.*/"     ulog_parser_webapp/     ec2-user@ec2-54-86-22-182.compute-1.amazonaws.com:/home/ec2-user/repo/ulog_parser_webapp

once the folder is copied over, you will need to stop existing docker container, then run the one you just 
uploaded 

#### to install docker for the first time: 
sudo apt-get install docker 
sudo apt-get install docker-compose

## Project Documentation

### 📚 **Documentation Structure**
- **[Setup Guide](docs/setup.md)**: Complete setup and installation instructions
- **[Implementation Details](docs/implementation_details.md)**: Technical architecture and component analysis
- **[CLAUDE.md](CLAUDE.md)**: AI development context and guidelines

### 🔧 **Development Context**
- **LLM Context Files**: Located in `docs/llm-context/` for AI development tools
- **Context Workflow**: See `docs/context/PROCESS.md` for standardized development workflow
- **Session Management**: Use `backend/scripts/new_context_session.py <slug>` for new development sessions

### 📊 **External Resources**
- [Project Todo's/roadmap/braindump](https://docs.google.com/document/d/1pTCY0YA-20DkAHzHnJZbEh7n0wO2gGdwymcTZyWWrAE/edit?usp=sharing)
- [Ulog Tool validation tests](https://docs.google.com/spreadsheets/d/1oZUmYCKCToLg70_41R3RHUoC49IVkhnvc-n9-GA6IIc/edit?gid=1290340434#gid=1290340434)
- [Individual tests sheet](https://docs.google.com/spreadsheets/d/1vjbLrlLsgHv0u8WYT9we2FzjMH00Uf6mdTNBuoIc8QI/edit?gid=228814460#gid=228814460)
