# Logging System Discussion & Improvement Plan

**Date**: August 6, 2025  
**Purpose**: We are discussing improvements to the logging system for this ULog Parser Web Application to enhance debugging, monitoring, and operational visibility.

## Current State Analysis

### System Architecture Overview

The ULog Parser Web Application consists of multiple interconnected components across different layers:

```mermaid
graph TB
    %% Frontend Layer
    subgraph "Frontend Layer"
        FE[React Frontend<br/>🟢 Has Logging]
        WS[WebSocket Client<br/>🟢 Has Logging]
    end
    
    %% Backend Layer
    subgraph "Backend Layer"
        subgraph "API Gateway"
            API[ULog API Gateway<br/>🟢 Has Logging]
            WSSERVER[SocketIO Server<br/>🟢 Has Logging]
        end
        
        subgraph "Session Management"
            SM[Simple Session Manager<br/>🟢 Has Logging]
            EXEC[ThreadPool Executor<br/>🔴 No Logging]
        end
        
        subgraph "Agent System"
            SA[Summary Agent<br/>🟢 Has Logging]
            CA[Chat Agent<br/>🟢 Has Logging]
            BA[Base Agent<br/>🟢 Has Logging]
        end
        
        subgraph "Expert System"
            ER[Expert Registry<br/>🟢 Has Logging]
            PX4E[PX4 Expert<br/>🟢 Has Logging]
            BE[Base Expert<br/>🟢 Has Logging]
        end
        
        subgraph "Response System"
            RS[Response Synthesizer<br/>🟢 Has Logging]
            TM[Template Manager<br/>🟢 Has Logging]
            BT[Base Template<br/>🟢 Has Logging]
        end
        
        subgraph "LLM Integration"
            OC[Ollama Client<br/>🟢 Has Logging]
            LL[LLM Logger<br/>🟢 Has Logging]
            TPM[Thread Pool Manager<br/>🟢 Has Logging]
            SAI[Summarize AI Agent<br/>🟢 Has Logging]
            OP[Output Parser<br/>🟢 Has Logging]
        end
        
        subgraph "Data Processing"
            PUC[Process ULog Callback<br/>🟢 Has Logging]
            AIC[AI Agent Callback<br/>🟢 Has Logging]
        end
        
        subgraph "Health Checks"
            BHC[Base Health Check<br/>🟢 Has Logging]
            GPS[GPS Status<br/>🟢 Has Logging]
            LUR[Log ULG Results<br/>🟢 Has Logging]
            BAT[Battery Status<br/>🔴 No Logging]
            CPU[CPU Load Status<br/>🔴 No Logging]
            EKF[EKF Innovations<br/>🔴 No Logging]
            SENS[Sensor Status<br/>🔴 No Logging]
            ACT[Actuator Status<br/>🔴 No Logging]
        end
        
        subgraph "Embeddings & Code Analysis"
            ES[Embedding Service<br/>🟢 Has Logging]
            VS[Vector Store<br/>🟢 Has Logging]
            PX4P[PX4 Processor<br/>🟢 Has Logging]
        end
        
        subgraph "MCP Integration"
            MC[MCP Client<br/>🟢 Has Logging]
            TR[Tool Registry<br/>🟢 Has Logging]
        end
    end
    
    %% External Services
    subgraph "External Services"
        OLLAMA[Ollama Server<br/>🟡 External Logging]
        CHROMA[ChromaDB<br/>🟡 External Logging]
        PX4AGENT[PX4 Agent MCP Server<br/>🟢 Has Logging]
    end
    
    %% Data Storage
    subgraph "Data Storage"
        LOGS[Application Logs<br/>📝 Log Storage]
        DATA[Flight Data<br/>📁 File Storage]
        EMBED[Embeddings DB<br/>📊 ChromaDB]
    end
    
    classDef hasLogging fill:#90EE90,stroke:#333,stroke-width:2px
    classDef noLogging fill:#FFB6C1,stroke:#333,stroke-width:2px
    classDef externalLogging fill:#FFFFE0,stroke:#333,stroke-width:2px
    classDef storage fill:#E6E6FA,stroke:#333,stroke-width:2px
    
    class API,WSSERVER,SM,SA,CA,BA,ER,PX4E,BE,RS,TM,BT,OC,LL,TPM,SAI,OP,PUC,AIC,BHC,GPS,LUR,ES,VS,PX4P,MC,TR,FE,WS,PX4AGENT hasLogging
    class EXEC,BAT,CPU,EKF,SENS,ACT noLogging
    class OLLAMA,CHROMA externalLogging
    class LOGS,DATA,EMBED storage
```

### Logging Status Summary

#### 🟢 **Components WITH Logging** (22 components - 79%):
1. **Frontend**: React Frontend, WebSocket Client  
2. **API Layer**: ULog API Gateway, SocketIO Server  
3. **Session Management**: Simple Session Manager
4. **Agents**: Summary Agent, Chat Agent, Base Agent
5. **Experts**: Expert Registry, PX4 Expert, Base Expert
6. **Response System**: Response Synthesizer, Template Manager, Base Template
7. **LLM Integration**: Ollama Client, LLM Logger, Thread Pool Manager, Summarize AI Agent, Output Parser
8. **Data Processing**: Process ULog Callback, AI Agent Callback
9. **Health Checks**: Base Health Check, GPS Status, Log ULG Results
10. **Embeddings**: Embedding Service, Vector Store, PX4 Processor
11. **MCP**: MCP Client, Tool Registry
12. **External**: PX4 Agent MCP Server

#### 🔴 **Components WITHOUT Logging** (6 components - 21%):
1. **Session Management**: ThreadPool Executor
2. **Health Checks**: Battery Status, CPU Load Status, EKF Innovations, Sensor Status, Actuator Status

#### 🟡 **External Services** (2 components):
- Ollama Server (external service with own logging)
- ChromaDB (external service with own logging)

## Current Logging Destinations

### **🎯 Centralized Log Locations:**

#### **1. Default Python Logging (stdout/stderr) - Most Components**
- **Location**: Container stdout/stderr (accessible via `docker logs`)
- **Components**: All modules with `logging.getLogger(__name__)` calls
- **Files Affected**: 22+ components including all agent, expert, response, template, embeddings, MCP, and code analysis components
- **Access Method**: `docker logs backend-1`, `docker logs px4-agent-1`

#### **2. Dedicated LLM Interaction Logs**
- **Location**: `backend/logs/llm/llm_interactions.log`
- **Component**: LLM Logger (`backend/modules/llm/llm_logger.py:15`)
- **Used By**: Ollama Client, Summarize AI Agent, Thread Pool Manager
- **Content**: Request/response pairs, timing, errors, model interactions

#### **3. Frontend Logging**
- **Location**: `backend/logs/frontend.log`
- **Component**: API Gateway Frontend Logger (`backend/ulog_api_gateway.py:79`)
- **Content**: Frontend events, user interactions, React component logs

#### **4. Health Check & Processing Reports**
- **Location**: `backend/logs/ulog_parser_app_report/`
- **Files**: Timestamped files like `20250411-223303.txt`
- **Component**: Log ULG Results (`backend/modules/health_check/log_ulg_results.py:209`)
- **Content**: Comprehensive flight analysis results, health checks

#### **5. Parameter Difference Logs**
- **Location**: `backend/logs/param_diff_log/`
- **Files**: Named like `paramdiff_[flight_id]_[drone]_[version]_[timestamp].txt`
- **Component**: Parameter Diff (`backend/modules/health_check/param_diff.py:150`)
- **Content**: Parameter comparison reports between flights

#### **6. MCP Integration Logs**
- **Location**: `backend/logs/mcp_demo.log`
- **Component**: MCP Logging Utility (`backend/utils/mcp_logging.py:110`)
- **Content**: MCP server connections, tool calls, PX4 agent interactions

#### **7. PX4 Agent MCP Server Logs**
- **Location**: `px4_agent/logs/` (Docker volume mounted)
- **Component**: PX4 MCP Server (`px4_agent/px4_mcp_server.py:70`)
- **Content**: PX4 expertise queries, embeddings operations, chatbot responses

## Identified Issues & Gaps

### **1. Components Missing Logging (High Priority)**
The following health check components lack logging, making debugging difficult:
- `backend/modules/health_check/battery_status.py` - Critical for flight safety analysis
- `backend/modules/health_check/cpuload_status.py` - Important for performance monitoring
- `backend/modules/health_check/ekf_innovations_status.py` - Critical for navigation analysis
- `backend/modules/health_check/sensor_status.py` - Essential for hardware diagnostics
- `backend/modules/health_check/actuator_status.py` - Critical for control system analysis

### **2. ThreadPool Executor Logging**
- `backend/modules/simple_session_manager.py` ThreadPool Executor lacks operational logging
- Missing visibility into background task execution and failures

### **3. Log Aggregation Challenges**
- Logs scattered across multiple files and stdout streams
- No centralized log aggregation for operational monitoring
- Difficult to correlate events across different components

### **4. Log Level Management**
- Inconsistent log level usage across components
- No centralized log level configuration
- Debug logging may be too verbose for production

### **5. Log Rotation & Storage**
- No automatic log rotation implemented
- Potential disk space issues with long-running instances
- Log files accumulating without cleanup

## Proposed Improvements

### **Phase 1: Fill Logging Gaps (Immediate - High Impact)**

#### **1.1 Add Logging to Missing Health Check Components**
```python
# Template for adding to health check modules
import logging

logger = logging.getLogger(__name__)

class BatteryStatus:
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.BatteryStatus")
        
    def check_battery_health(self, data):
        self.logger.info("Starting battery health check")
        try:
            # existing logic
            self.logger.debug(f"Battery voltage: {voltage}V, Current: {current}A")
            if voltage < threshold:
                self.logger.warning(f"Low battery voltage detected: {voltage}V")
            self.logger.info("Battery health check completed successfully")
        except Exception as e:
            self.logger.error(f"Battery health check failed: {e}")
            raise
```

#### **1.2 Add ThreadPool Executor Logging**
```python
# In simple_session_manager.py
import logging

class SimpleSessionManager:
    def __init__(self, websocket_emitter=None):
        self.logger = logging.getLogger(__name__)
        self.executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="session")
        
    def _process_flight(self, flight_id, file_path, processor_instance):
        self.logger.info(f"Starting flight processing for {flight_id}")
        try:
            # existing logic
            self.logger.info(f"Flight processing completed for {flight_id}")
        except Exception as e:
            self.logger.error(f"Flight processing failed for {flight_id}: {e}")
            raise
```

### **Phase 2: Standardize Logging Configuration (Short-term)**

#### **2.1 Centralized Logging Configuration**
Create `backend/config/logging_config.py`:
```python
import logging
import logging.config
import os
from pathlib import Path

def setup_logging():
    """Configure logging for the entire application"""
    log_level = os.environ.get("LOG_LEVEL", "INFO").upper()
    
    config = {
        'version': 1,
        'disable_existing_loggers': False,
        'formatters': {
            'standard': {
                'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            },
            'detailed': {
                'format': '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
            }
        },
        'handlers': {
            'console': {
                'level': log_level,
                'class': 'logging.StreamHandler',
                'formatter': 'standard'
            },
            'file': {
                'level': 'DEBUG',
                'class': 'logging.handlers.RotatingFileHandler',
                'filename': 'logs/application.log',
                'maxBytes': 10485760,  # 10MB
                'backupCount': 5,
                'formatter': 'detailed'
            }
        },
        'loggers': {
            '': {  # root logger
                'handlers': ['console', 'file'],
                'level': 'DEBUG',
                'propagate': False
            }
        }
    }
    
    # Ensure log directory exists
    Path('logs').mkdir(exist_ok=True)
    
    logging.config.dictConfig(config)
```

#### **2.2 Environment-based Log Levels**
```yaml
# docker-compose.yml additions
environment:
  - LOG_LEVEL=INFO  # DEBUG, INFO, WARNING, ERROR
  - LOG_FORMAT=standard  # standard, detailed
  - LOG_ROTATION=true
```

### **Phase 3: Enhanced Logging Features (Medium-term)**

#### **3.1 Structured Logging with Context**
```python
import structlog

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

# Usage in components
logger = structlog.get_logger()

def process_flight(flight_id):
    logger.info("Processing flight", flight_id=flight_id, stage="start")
    # ... processing logic
    logger.info("Processing flight", flight_id=flight_id, stage="complete", 
                processing_time=elapsed_time)
```

#### **3.2 Performance Metrics Logging**
```python
import time
from functools import wraps

def log_performance(logger):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            logger.info(f"Starting {func.__name__}")
            try:
                result = func(*args, **kwargs)
                elapsed = time.time() - start_time
                logger.info(f"Completed {func.__name__}", 
                          extra={"duration": elapsed, "status": "success"})
                return result
            except Exception as e:
                elapsed = time.time() - start_time
                logger.error(f"Failed {func.__name__}", 
                           extra={"duration": elapsed, "status": "error", "error": str(e)})
                raise
        return wrapper
    return decorator
```

### **Phase 4: Advanced Logging Infrastructure (Long-term)**

#### **4.1 Log Aggregation Stack**
```yaml
# Optional: Add to docker-compose.yml for advanced monitoring
services:
  elasticsearch:
    image: docker.elastic.co/elasticsearch/elasticsearch:8.8.0
    environment:
      - discovery.type=single-node
      - xpack.security.enabled=false
    ports:
      - "9200:9200"
  
  kibana:
    image: docker.elastic.co/kibana/kibana:8.8.0
    ports:
      - "5601:5601"
    environment:
      - ELASTICSEARCH_HOSTS=http://elasticsearch:9200
  
  filebeat:
    image: docker.elastic.co/beats/filebeat:8.8.0
    volumes:
      - ./logs:/usr/share/filebeat/logs
      - ./filebeat.yml:/usr/share/filebeat/filebeat.yml
```

#### **4.2 Custom Logging Dashboard**
- Flight processing timeline visualization
- Error rate monitoring by component
- Performance metrics tracking
- Real-time log streaming interface

## Implementation Priority

### **Immediate (Week 1-2)**
1. ✅ Add logging to 5 missing health check components
2. ✅ Add ThreadPool Executor logging
3. ✅ Test logging coverage with sample flights

### **Short-term (Week 3-4)**
1. Implement centralized logging configuration
2. Standardize log message formats
3. Add log rotation and cleanup

### **Medium-term (Month 2)**
1. Implement structured logging
2. Add performance metrics
3. Create log analysis utilities

### **Long-term (Month 3+)**
1. Consider log aggregation stack
2. Build monitoring dashboards
3. Implement alerting for critical errors

## Success Metrics

- **Coverage**: 100% of components have appropriate logging
- **Debugging**: Reduce issue investigation time by 50%
- **Monitoring**: Real-time visibility into system health
- **Performance**: Track processing times and bottlenecks
- **Reliability**: Early detection of potential issues

## Next Steps

1. **Review and Approve**: Stakeholder review of this plan
2. **Phase 1 Implementation**: Focus on filling immediate logging gaps
3. **Testing**: Validate logging with real flight data processing
4. **Iteration**: Refine based on operational feedback
5. **Documentation**: Update troubleshooting guides with new log locations

---

**Note**: This document will be updated as the logging improvements are implemented and refined based on operational experience.