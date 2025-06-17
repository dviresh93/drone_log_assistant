# Agent-Based Architecture Documentation

## Overview

This document describes the new modular, maintainable agent-based architecture that replaces the monolithic PromptBuilder system. The new architecture provides parallel processing capabilities, better separation of concerns, and improved maintainability.

## Architecture Components

### 1. Base Agent (`modules/agents/base_agent.py`)

The foundation of the agent system providing:
- **Lifecycle Management**: Start, stop, status tracking
- **Threading Support**: Parallel execution capabilities
- **Error Handling**: Comprehensive error tracking and reporting
- **Status Callbacks**: Event-driven status notifications
- **Logging Integration**: Structured logging for all agents

**Key Features:**
- Abstract base class for all agents
- Thread-safe operations with locks
- Graceful shutdown mechanisms
- Execution time tracking
- Status enumeration (IDLE, RUNNING, COMPLETED, ERROR, STOPPED)

### 2. Agent Manager (`modules/agents/agent_manager.py`)

Orchestrates multiple agents and manages their lifecycle:
- **Agent Registration**: Register and unregister agents
- **Parallel Execution**: Start multiple agents simultaneously
- **State Tracking**: Monitor all agent statuses
- **Result Aggregation**: Collect results from all agents
- **Error Coordination**: Handle errors across agents

**Key Features:**
- Centralized agent management
- Status callbacks for coordination
- Execution summaries and reporting
- Thread-safe operations

### 3. Summary Agent (`modules/agents/summary_agent.py`)

Dedicated agent for AI summary generation:
- **LLM Integration**: Supports both Ollama and OpenAI
- **Template-Based Prompts**: Uses modular template system
- **Retry Logic**: Robust error handling with retries
- **Structured Output**: JSON and text response processing
- **File Management**: Automatic log file discovery

**Key Features:**
- Independent execution thread
- Multiple report types (detailed, concise, quick)
- Fallback mechanisms for testing
- Comprehensive error responses

### 4. Chat Agent (`modules/agents/chat_agent.py`)

Dedicated agent for chat interactions:
- **Context Awareness**: Knows when summary is available
- **Waiting Logic**: Responds appropriately when context is pending
- **Chat History**: Maintains conversation context
- **Template Integration**: Uses modular chat templates
- **LLM Integration**: Supports multiple LLM providers

**Key Features:**
- Context-dependent responses
- Chat history management
- Waiting for context mechanism
- Template-based response generation

### 5. Agent Orchestrator (`modules/agents/agent_orchestrator.py`)

Main coordinator for the entire agent system:
- **Session Management**: Handles user sessions
- **Agent Coordination**: Manages summary and chat agents
- **Parallel Processing**: Starts agents simultaneously
- **Status Monitoring**: Provides comprehensive status reporting
- **Error Recovery**: Handles failures gracefully

**Key Features:**
- Unified interface for the application
- Session-based agent management
- Comprehensive status reporting
- Reset and recovery mechanisms

## Template System

### 6. Base Template (`modules/templates/base_template.py`)

Abstract base for all prompt templates:
- **Validation**: Ensures required variables are present
- **Error Handling**: Safe rendering with fallbacks
- **Metadata**: Template information and requirements

### 7. Summary Templates (`modules/templates/summary_templates.py`)

Modular templates for different summary types:
- **DetailedSummaryTemplate**: Comprehensive JSON analysis
- **ConciseSummaryTemplate**: Focused issue extraction
- **QuickSummaryTemplate**: Brief status summary
- **BatchSummaryTemplate**: Multi-file analysis

### 8. Chat Templates (`modules/templates/chat_templates.py`)

Templates for different chat scenarios:
- **ChatWithContextTemplate**: Full context available
- **ChatWaitingForContextTemplate**: Waiting for summary
- **ChatBasicTemplate**: Basic chat without full context

### 9. Template Manager (`modules/templates/template_manager.py`)

Centralized template management:
- **Template Registration**: Automatic template discovery
- **Rendering**: Safe template rendering with validation
- **Convenience Methods**: Easy access to common templates
- **Error Handling**: Graceful fallbacks for missing templates

## Logging System

### 10. Agent Logger (`modules/agents/agent_logger.py`)

Comprehensive logging for the agent system:
- **Multiple Outputs**: Console, main log, error log, component logs
- **Rotating Files**: Automatic log rotation to prevent disk issues
- **Component Separation**: Individual logs for each component
- **Performance Metrics**: Structured performance logging
- **Error Context**: Rich error logging with context

## Key Benefits

### 1. Modularity
- **Separation of Concerns**: Each component has a single responsibility
- **Template Isolation**: Templates are separate from business logic
- **Agent Independence**: Agents can run independently
- **Easy Testing**: Components can be tested in isolation

### 2. Maintainability
- **Clear Interfaces**: Well-defined APIs between components
- **Comprehensive Logging**: Detailed logging for debugging
- **Error Handling**: Robust error handling throughout
- **Documentation**: Self-documenting code with clear naming

### 3. Parallel Processing
- **True Parallelism**: Summary and chat agents run simultaneously
- **Non-blocking**: Chat can respond while summary is processing
- **Context Awareness**: Chat knows when to wait for context
- **Resource Efficiency**: Optimal use of system resources

### 4. Scalability
- **Agent Framework**: Easy to add new agent types
- **Template System**: Simple to add new templates
- **Provider Agnostic**: Supports multiple LLM providers
- **Configuration Driven**: Easy to modify behavior

## Usage Examples

### Basic Usage

```python
from modules.agents.agent_orchestrator import AgentOrchestrator

# Initialize the orchestrator
orchestrator = AgentOrchestrator()

# Start processing (both agents run in parallel)
result = orchestrator.start_processing(
    log_file_path="path/to/log.txt",
    report_type="detailed",
    flight_id="flight_123"
)

# Process chat messages
chat_response = orchestrator.process_chat_message(
    "What issues were found in this flight?"
)

# Get summary when ready
if orchestrator.is_summary_ready():
    summary = orchestrator.get_summary_result()
```

### Template Usage

```python
from modules.templates.template_manager import TemplateManager

template_manager = TemplateManager()

# Render a summary template
prompt = template_manager.render_summary_template(
    report_type="detailed",
    log_content="log content here"
)

# Render a chat template
chat_prompt = template_manager.render_chat_template(
    user_message="What happened?",
    chat_history="Previous conversation...",
    log_summary="Flight summary...",
    context_available=True
)
```

## Migration from Old System

### Before (Monolithic PromptBuilder)
```python
# Old way - tightly coupled, hard to test
prompt_builder = PromptBuilder()
prompt = prompt_builder.build_single_file_prompt(log_content, "detailed")
# Manual LLM calling, error handling, etc.
```

### After (Agent-Based)
```python
# New way - modular, testable, parallel
orchestrator = AgentOrchestrator()
orchestrator.start_processing(report_type="detailed")
# Automatic parallel processing, error handling, status tracking
```

## Testing

The system includes comprehensive tests in `test_agent_system.py`:
- **Template Manager Tests**: Validate template rendering
- **Agent Orchestrator Tests**: Test agent coordination
- **Agent Lifecycle Tests**: Validate complete workflows
- **Logging System Tests**: Ensure proper logging setup

Run tests with:
```bash
python test_agent_system.py
```

## Configuration

The system supports multiple LLM providers through configuration:
- **Ollama**: Local LLM deployment
- **OpenAI**: Cloud-based LLM service
- **Mock**: Testing without LLM dependencies

Configuration is handled through the existing config system with fallbacks for testing.

## Future Enhancements

1. **Additional Agents**: Easy to add new specialized agents
2. **Advanced Templates**: More sophisticated template types
3. **Caching**: Result caching for improved performance
4. **Metrics**: Enhanced performance monitoring
5. **API Integration**: RESTful API for agent management

## Conclusion

The new agent-based architecture provides a robust, maintainable, and scalable foundation for the drone log analysis system. It addresses the requirements for parallel processing, modular design, and improved maintainability while providing comprehensive logging and error handling. 