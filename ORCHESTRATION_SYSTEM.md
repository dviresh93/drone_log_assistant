# Autonomous Agent Orchestration System

## Overview

The new orchestration system provides **truly autonomous agent coordination** with **real-time streaming updates** to the frontend. This replaces the previous manual API-driven approach with a fully automated system.

## Key Features

### ✅ **Autonomous Agent Triggering**
- Agents start **automatically** when log processing completes
- No manual API calls required from frontend
- True orchestration with proper agent coordination

### ✅ **Real-time Streaming Updates**
- Frontend receives **live updates** as agents work
- Server-Sent Events (SSE) for real-time communication
- Progress tracking with detailed status messages

### ✅ **Proper Agent Coordination**
- Summary agent generates analysis automatically
- Chat agent gets context from summary agent
- Error handling and timeout management

## Architecture

```
File Upload → Log Processing → StreamingOrchestrator → AgentOrchestrator
                                        ↓
                                   Real-time Updates
                                        ↓
                                   Frontend Dashboard
```

## How It Works

### 1. **File Upload & Processing**
```python
# In main_function() - backend/ulog_api_gateway.py
results, self.base_log_parser_module = process_ulog_data.get_results()

# Start autonomous orchestration immediately
orchestration_id = self.streaming_orchestrator.start_orchestration(
    flight_id=flight_id,
    processed_results=results,
    base_log_parser_module=self.base_log_parser_module
)
```

### 2. **Autonomous Agent Orchestration**
```python
# StreamingOrchestrator automatically:
# 1. Initializes AgentOrchestrator
# 2. Starts summary agent
# 3. Monitors progress
# 4. Initializes chat agent with context
# 5. Provides real-time updates
```

### 3. **Frontend Streaming**
```javascript
// Frontend connects to stream immediately after upload
orchestrationService.startListening(orchestrationId, {
    processingComplete: (data) => setProgress(20),
    summaryGenerating: (data) => setProgress(60),
    summaryComplete: (data) => setSummaryResult(data.summary_result),
    chatReady: (data) => setIsChatReady(true),
    orchestrationComplete: (data) => setProgress(100)
});
```

## API Endpoints

### New Orchestration Endpoints

#### 1. **Streaming Updates**
```
GET /api/orchestration/{orchestration_id}/stream
```
- Server-Sent Events stream
- Real-time orchestration updates
- Automatic reconnection handling

#### 2. **Chat Through Orchestration**
```
POST /api/orchestration/{orchestration_id}/chat
```
- Chat with orchestrated agents
- Proper context from summary agent
- Error handling and fallbacks

#### 3. **List Orchestrations**
```
GET /api/orchestrations
```
- List all active orchestrations
- Status information for each

## Frontend Integration

### 1. **OrchestrationService**
```javascript
// Singleton service for orchestration communication
import orchestrationService from './services/orchestrationService';

// Start listening to orchestration updates
orchestrationService.startListening(orchestrationId, callbacks);

// Send chat messages
const response = await orchestrationService.sendChatMessage(message);
```

### 2. **OrchestrationDashboard Component**
```jsx
// Real-time dashboard showing orchestration progress
<OrchestrationDashboard orchestrationData={orchestrationData} />
```

### 3. **FileUpload Integration**
```jsx
// After upload, automatically show orchestration dashboard
if (uploadStatus === 'completed' && orchestrationData) {
    return <OrchestrationDashboard orchestrationData={orchestrationData} />;
}
```

## Orchestration Flow

### Phase 1: **Processing Complete**
- Status: `processing_complete`
- Message: "Log processing completed for flight {flight_id}"
- Progress: 20%

### Phase 2: **Agents Starting**
- Status: `agents_starting`
- Message: "Initializing AI agents..."
- Progress: 40%

### Phase 3: **Summary Generation**
- Status: `summary_generating`
- Message: "Starting AI summary generation..."
- Progress: 60%
- Periodic updates every 10 seconds

### Phase 4: **Summary Complete**
- Status: `summary_complete`
- Message: "AI summary generation completed successfully!"
- Progress: 80%
- Data: `{summary_result: {...}}`

### Phase 5: **Chat Ready**
- Status: `chat_ready`
- Message: "Chat agent is ready for questions!"
- Progress: 90%
- Chat functionality enabled

### Phase 6: **Orchestration Complete**
- Status: `completed`
- Message: "Orchestration completed successfully!"
- Progress: 100%

## Error Handling

### Backend Error Handling
- Timeout management (3 minutes for summary)
- Agent failure detection
- Graceful degradation
- Detailed error messages

### Frontend Error Handling
- Connection loss detection
- Automatic reconnection (up to 5 attempts)
- Error message display
- Fallback to manual mode

## Benefits Over Previous System

### ❌ **Old System (Manual/Reactive)**
- Frontend manually requests summary
- No real-time updates
- Agents run independently
- No proper orchestration
- Poor user experience

### ✅ **New System (Autonomous/Proactive)**
- Agents start automatically
- Real-time streaming updates
- Proper agent coordination
- True orchestration
- Excellent user experience

## Configuration

### Environment Variables
```bash
# LLM Configuration
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://ollama:11434
OLLAMA_MODEL=llama3.2:3b

# Orchestration Settings
ORCHESTRATION_TIMEOUT=600  # 10 minutes
SUMMARY_TIMEOUT=180        # 3 minutes
```

### Timeouts
- Model loading: 10 minutes
- Summary generation: 3 minutes
- Chat response: 30 seconds
- Stream keepalive: 30 seconds

## Monitoring & Debugging

### Backend Logs
```bash
# Orchestration logs
[ORCHESTRATION] Starting autonomous orchestration for flight {flight_id}
[STREAM] Sending update: summary_generating - Generating AI summary...

# Agent logs
[SUMMARY_AGENT] Initialized successfully
[CHAT_AGENT] Context available: True
```

### Frontend Logs
```javascript
// Service logs
[OrchestrationService] Starting to listen to orchestration: {orchestration_id}
[OrchestrationService] Status update: summary_complete - AI summary completed

// Component logs
[OrchestrationDashboard] Connected to stream
[OrchestrationDashboard] Chat message sent: {message}
```

## Testing

### Manual Testing
1. Upload a ULog file
2. Verify orchestration starts automatically
3. Check real-time updates in browser console
4. Test chat functionality when ready
5. Verify error handling

### Integration Testing
- Test with different file sizes
- Test timeout scenarios
- Test connection loss/reconnection
- Test multiple concurrent orchestrations

## Future Enhancements

### Planned Features
- Multiple agent types (analysis, validation, etc.)
- Orchestration persistence across server restarts
- Advanced progress tracking
- Orchestration history and replay
- Performance metrics and analytics

### Scalability Considerations
- Orchestration cleanup and garbage collection
- Memory usage monitoring
- Concurrent orchestration limits
- Load balancing for multiple instances

## Migration Guide

### From Old System
1. Replace manual summary API calls with orchestration streaming
2. Update frontend to use OrchestrationService
3. Replace chat endpoints with orchestration chat
4. Update UI to show real-time progress

### Backward Compatibility
- Old endpoints still work for now
- Gradual migration recommended
- Feature flags for switching between systems 