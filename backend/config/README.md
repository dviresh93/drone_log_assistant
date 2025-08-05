# Configuration System

This directory contains the configuration system for ulog_parser_webapp.

## 🔒 Security

**Important**: Sensitive configuration files are ignored by git to prevent accidental commits of API keys and secrets.

## 📁 Files

### Template Configuration
- `app_config.yaml` - Template configuration (safe to commit)
- `mcp_config.yaml` - MCP-specific configuration
- `logging_config.yaml` - Logging configuration

### Local Configuration (Not Committed)
- `app_config_local.yaml` - Your local settings (ignored by git)
- `.env` - Environment variables (ignored by git)

## 🚀 Quick Setup

### Option 1: Interactive Setup (Recommended)
```bash
cd backend
python setup_config.py
```

This will guide you through setting up your configuration interactively.

### Option 2: Manual Setup
```bash
# Copy template and edit
cp config/app_config.yaml config/app_config_local.yaml
nano config/app_config_local.yaml
```

## 📋 Configuration Options

### LLM Provider
Choose between local (Ollama) or cloud (OpenAI) LLM:

```yaml
llm:
  provider: "ollama"  # or "openai"
  
  # Ollama Configuration (local, free)
  ollama:
    base_url: "http://ollama:11434"
    model: "llama3.2:1b"
    num_ctx: 2048
    num_thread: 8
    num_gpu: 1
  
  # OpenAI Configuration (cloud, requires API key)
  openai:
    model: "gpt-3.5-turbo"
    max_tokens: 1000
    temperature: 0.7
```

### MCP Server Configuration
```yaml
mcp:
  px4_agent_url: "http://localhost:8080"
  timeout: 30
  retry_attempts: 3
  retry_delay: 1
```

### Security Configuration
```yaml
security:
  openai_api_key: "sk-your-key-here"  # Only if using OpenAI
  px4_agent_api_key: ""  # If needed
```

### Logging Configuration
```yaml
logging:
  level: "INFO"  # DEBUG, INFO, WARNING, ERROR
  mcp_level: "INFO"
  enable_debug_logs: false
```

### Performance Configuration
```yaml
performance:
  enable_caching: true
  cache_ttl: 300
  max_concurrent_requests: 5
  llm_thread_pool_size: 5
```

## 🔧 Environment Variables

You can also set configuration via environment variables:

```bash
# LLM Provider
export LLM_PROVIDER=ollama
export OPENAI_API_KEY=sk-your-key-here

# MCP Configuration
export PX4_AGENT_URL=http://localhost:8080

# Database Configuration
export CHROMADB_HOST=chromadb
export CHROMADB_PORT=8000

# Logging
export LOGGING_LEVEL=INFO
```

## 🎯 Configuration Priority

Configuration is loaded in this order (later overrides earlier):

1. **Template Configuration** (`app_config.yaml`)
2. **Local Configuration** (`app_config_local.yaml`)
3. **Environment Variables** (highest priority)

## 🔍 Testing Configuration

```bash
# Test configuration loading
python -c "from config.config_loader import config; config.print_config_summary()"

# Run setup script
python setup_config.py
```

## 🛠️ Usage in Code

```python
from config.config_loader import config

# Get specific values
llm_provider = config.get("llm.provider")
api_key = config.get("security.openai_api_key")

# Get configuration sections
llm_config = config.get_llm_config()
mcp_config = config.get_mcp_config()

# Check if services are configured
if config.is_openai_configured():
    print("OpenAI is configured")
```

## 🔒 Security Best Practices

1. **Never commit API keys** - They're automatically ignored by git
2. **Use environment variables** in production
3. **Keep local config separate** from template config
4. **Rotate keys regularly** for production use

## 🚨 Troubleshooting

### Configuration Not Loading
```bash
# Check if files exist
ls -la config/

# Test configuration loading
python setup_config.py
```

### API Key Issues
```bash
# Check if key is set
echo $OPENAI_API_KEY

# Test configuration
python -c "from config.config_loader import config; print(config.is_openai_configured())"
```

### MCP Server Issues
```bash
# Check if PX4 Agent is running
curl http://localhost:8080/health

# Test MCP connection
python test_mcp_integration.py
``` 