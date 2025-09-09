# PX4 MCP Server Integration Guide

This guide shows how different chatbots can integrate with the PX4 MCP server to access PX4 autopilot expertise.

## 🚀 Quick Start

### 1. Start the PX4 MCP Server
```bash
# Start the server
python px4_mcp_server_stdlib.py
```

### 2. Use the Client
```python
from px4_mcp_client_example import PX4MCPClient

# Connect to server
client = PX4MCPClient()
await client.connect()

# Use PX4 tools
response = await client.query_px4("How do I calibrate sensors?")
print(response)
```

## 📋 Available Tools

| Tool | Description | Parameters |
|------|-------------|------------|
| `px4_query` | Process PX4 queries | `query`, `include_evaluation`, `max_context_chunks` |
| `px4_code_search` | Search PX4 codebase | `query`, `max_results` |
| `px4_domain_knowledge` | Get domain knowledge | `topic` |
| `px4_question_categorize` | Categorize questions | `question` |
| `px4_flight_modes` | Get flight modes | `vehicle_type` |
| `px4_common_issues` | Get common issues | `category` |
| `px4_sensor_calibration` | Get calibration info | `sensor_type` |
| `px4_flight_modes_info` | Get flight mode details | `mode_name`, `vehicle_type` |

## 🔧 Integration Examples

### 1. Claude Desktop Integration

#### Configuration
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

#### Usage in Claude
```
User: "What flight modes are available for multicopters?"

Claude: [Uses px4_flight_modes tool]
Available flight modes for multicopters:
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
```

### 2. OpenAI GPT Integration

#### Python Implementation
```python
import asyncio
from openai import OpenAI
from px4_mcp_client_example import PX4MCPClient

class PX4OpenAIIntegration:
    def __init__(self, openai_api_key):
        self.openai_client = OpenAI(api_key=openai_api_key)
        self.px4_client = PX4MCPClient()
    
    async def setup(self):
        await self.px4_client.connect()
    
    async def process_message(self, user_message: str) -> str:
        # Use OpenAI to determine which PX4 tool to call
        response = await self.openai_client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "You have access to PX4 autopilot tools. Use them when relevant."},
                {"role": "user", "content": user_message}
            ],
            tools=[
                {
                    "type": "function",
                    "function": {
                        "name": "px4_query",
                        "description": "Process PX4-related queries",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "query": {"type": "string", "description": "The PX4 question"}
                            },
                            "required": ["query"]
                        }
                    }
                }
            ]
        )
        
        # Handle tool calls
        if response.choices[0].message.tool_calls:
            for tool_call in response.choices[0].message.tool_calls:
                tool_name = tool_call.function.name
                arguments = json.loads(tool_call.function.arguments)
                
                # Call PX4 tool
                result = await self.px4_client.call_tool(tool_name, arguments)
                return result.content[0].text
        
        return response.choices[0].message.content

# Usage
async def main():
    integration = PX4OpenAIIntegration("your-openai-api-key")
    await integration.setup()
    
    response = await integration.process_message("How do I calibrate the accelerometer?")
    print(response)

asyncio.run(main())
```

### 3. Discord Bot Integration

#### Discord.py Implementation
```python
import discord
import asyncio
from px4_mcp_client_example import PX4MCPClient

class PX4DiscordBot(discord.Client):
    def __init__(self):
        super().__init__(intents=discord.Intents.default())
        self.px4_client = PX4MCPClient()
        self.connected = False
    
    async def setup_hook(self):
        # Connect to PX4 MCP server
        try:
            await self.px4_client.connect()
            self.connected = True
            print("✅ Connected to PX4 MCP server")
        except Exception as e:
            print(f"❌ Failed to connect: {e}")
    
    async def on_message(self, message):
        if message.author == self.user:
            return
        
        if message.content.startswith('!px4'):
            if not self.connected:
                await message.channel.send("❌ PX4 MCP server not connected")
                return
            
            # Extract query
            query = message.content[5:].strip()
            if not query:
                await message.channel.send("Usage: !px4 <your question>")
                return
            
            # Process with PX4 tools
            try:
                response = await self.px4_client.query_px4(query)
                await message.channel.send(f"🤖 **PX4 Assistant:**\n{response}")
            except Exception as e:
                await message.channel.send(f"❌ Error: {e}")

# Usage
client = PX4DiscordBot()
client.run('your-discord-token')
```

### 4. Slack Bot Integration

#### Slack Bolt Implementation
```python
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from px4_mcp_client_example import PX4MCPClient
import asyncio

class PX4SlackBot:
    def __init__(self, slack_token):
        self.app = App(token=slack_token)
        self.px4_client = PX4MCPClient()
        self.setup_handlers()
    
    def setup_handlers(self):
        @self.app.message("px4")
        async def handle_px4_message(message, say):
            # Extract query
            query = message['text'].replace('px4', '').strip()
            if not query:
                await say("Usage: px4 <your question>")
                return
            
            # Process with PX4 tools
            try:
                response = await self.px4_client.query_px4(query)
                await say(f"🤖 *PX4 Assistant:*\n{response}")
            except Exception as e:
                await say(f"❌ Error: {e}")
    
    async def setup(self):
        await self.px4_client.connect()
    
    def start(self):
        handler = SocketModeHandler(self.app, "your-slack-app-token")
        handler.start()

# Usage
bot = PX4SlackBot("your-slack-bot-token")
asyncio.run(bot.setup())
bot.start()
```

### 5. Telegram Bot Integration

#### python-telegram-bot Implementation
```python
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters
from px4_mcp_client_example import PX4MCPClient

class PX4TelegramBot:
    def __init__(self, token):
        self.application = Application.builder().token(token).build()
        self.px4_client = PX4MCPClient()
        self.setup_handlers()
    
    def setup_handlers(self):
        self.application.add_handler(CommandHandler("px4", self.px4_command))
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
    
    async def setup(self):
        await self.px4_client.connect()
    
    async def px4_command(self, update: Update, context):
        query = ' '.join(context.args)
        if not query:
            await update.message.reply_text("Usage: /px4 <your question>")
            return
        
        try:
            response = await self.px4_client.query_px4(query)
            await update.message.reply_text(f"🤖 **PX4 Assistant:**\n{response}")
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {e}")
    
    async def handle_message(self, update: Update, context):
        # Handle general messages
        pass
    
    def run(self):
        self.application.run_polling()

# Usage
bot = PX4TelegramBot("your-telegram-bot-token")
asyncio.run(bot.setup())
bot.run()
```

### 6. Web API Integration

#### FastAPI Implementation
```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from px4_mcp_client_example import PX4MCPClient
import asyncio

app = FastAPI(title="PX4 Assistant API")
px4_client = PX4MCPClient()

class QueryRequest(BaseModel):
    query: str
    include_evaluation: bool = False

class QueryResponse(BaseModel):
    response: str
    success: bool

@app.on_event("startup")
async def startup_event():
    await px4_client.connect()

@app.post("/px4/query", response_model=QueryResponse)
async def query_px4(request: QueryRequest):
    try:
        response = await px4_client.query_px4(
            request.query, 
            include_evaluation=request.include_evaluation
        )
        return QueryResponse(response=response, success=True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/px4/flight-modes/{vehicle_type}")
async def get_flight_modes(vehicle_type: str = "multicopter"):
    try:
        response = await px4_client.get_flight_modes(vehicle_type)
        return {"response": response, "success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/px4/tools")
async def list_tools():
    try:
        tools = await px4_client.list_tools()
        return {"tools": [tool.name for tool in tools], "success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Usage
# uvicorn main:app --reload
```

### 7. React/JavaScript Integration

#### Frontend Implementation
```javascript
// PX4 MCP Client for JavaScript
class PX4MCPClient {
    constructor(serverUrl = 'http://localhost:8000') {
        this.serverUrl = serverUrl;
    }
    
    async queryPX4(query, includeEvaluation = false) {
        const response = await fetch(`${this.serverUrl}/px4/query`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                query: query,
                include_evaluation: includeEvaluation
            })
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        return await response.json();
    }
    
    async getFlightModes(vehicleType = 'multicopter') {
        const response = await fetch(`${this.serverUrl}/px4/flight-modes/${vehicleType}`);
        return await response.json();
    }
    
    async listTools() {
        const response = await fetch(`${this.serverUrl}/px4/tools`);
        return await response.json();
    }
}

// React Component Example
import React, { useState } from 'react';

function PX4Assistant() {
    const [query, setQuery] = useState('');
    const [response, setResponse] = useState('');
    const [loading, setLoading] = useState(false);
    
    const px4Client = new PX4MCPClient();
    
    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        
        try {
            const result = await px4Client.queryPX4(query);
            setResponse(result.response);
        } catch (error) {
            setResponse(`Error: ${error.message}`);
        } finally {
            setLoading(false);
        }
    };
    
    return (
        <div>
            <form onSubmit={handleSubmit}>
                <input
                    type="text"
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    placeholder="Ask about PX4..."
                />
                <button type="submit" disabled={loading}>
                    {loading ? 'Processing...' : 'Ask PX4'}
                </button>
            </form>
            
            {response && (
                <div>
                    <h3>Response:</h3>
                    <pre>{response}</pre>
                </div>
            )}
        </div>
    );
}

export default PX4Assistant;
```

## 🔧 Configuration

### Environment Variables
```bash
# PX4 MCP Server
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4-turbo
LOG_LEVEL=INFO
MCP_FILESYSTEM_ENABLED=true

# Chatbot-specific
DISCORD_TOKEN=your_discord_token
SLACK_BOT_TOKEN=your_slack_token
TELEGRAM_BOT_TOKEN=your_telegram_token
```

### Dependencies
```bash
# Core dependencies
pip install mcp openai sentence-transformers

# Framework-specific
pip install discord.py slack-bolt python-telegram-bot fastapi uvicorn
```

## 🧪 Testing

### Test the Integration
```python
import asyncio
from px4_mcp_client_example import PX4MCPClient

async def test_integration():
    client = PX4MCPClient()
    await client.connect()
    
    # Test queries
    test_queries = [
        "What flight modes are available?",
        "How do I calibrate sensors?",
        "What are common issues?",
        "Search for attitude control code"
    ]
    
    for query in test_queries:
        print(f"\nQ: {query}")
        response = await client.query_px4(query)
        print(f"A: {response[:200]}...")

asyncio.run(test_integration())
```

## 📚 Best Practices

### 1. Error Handling
```python
try:
    response = await px4_client.query_px4(query)
    return response
except Exception as e:
    return f"Sorry, I couldn't process your PX4 question: {str(e)}"
```

### 2. Rate Limiting
```python
import asyncio
from datetime import datetime, timedelta

class RateLimitedPX4Client:
    def __init__(self, max_requests_per_minute=60):
        self.px4_client = PX4MCPClient()
        self.max_requests = max_requests_per_minute
        self.requests = []
    
    async def query_px4(self, query):
        now = datetime.now()
        # Remove old requests
        self.requests = [req for req in self.requests if now - req < timedelta(minutes=1)]
        
        if len(self.requests) >= self.max_requests:
            raise Exception("Rate limit exceeded")
        
        self.requests.append(now)
        return await self.px4_client.query_px4(query)
```

### 3. Caching
```python
import asyncio
from functools import lru_cache

class CachedPX4Client:
    def __init__(self):
        self.px4_client = PX4MCPClient()
        self.cache = {}
    
    async def query_px4(self, query, use_cache=True):
        if use_cache and query in self.cache:
            return self.cache[query]
        
        response = await self.px4_client.query_px4(query)
        
        if use_cache:
            self.cache[query] = response
        
        return response
```

## 🚀 Deployment

### Docker Deployment
```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["python", "px4_mcp_server_stdlib.py"]
```

### Kubernetes Deployment
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: px4-mcp-server
spec:
  replicas: 3
  selector:
    matchLabels:
      app: px4-mcp-server
  template:
    metadata:
      labels:
        app: px4-mcp-server
    spec:
      containers:
      - name: px4-mcp-server
        image: px4-mcp-server:latest
        ports:
        - containerPort: 8000
        env:
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: px4-secrets
              key: openai-api-key
```

This comprehensive guide shows how to integrate the PX4 MCP server with various chatbot platforms and frameworks. 