# PX4 Agent Configuration Guide

This guide explains how to configure your PX4 Agent using environment variables and the `.env` file system.

## 🔧 Quick Setup

### 1. Basic Setup
```bash
# Run the chatbot setup
./setup_chatbot.sh

# This will:
# - Install required dependencies (python-dotenv, openai)
# - Copy .env.example to .env
# - Provide setup instructions
```

### 2. Configure Your API Key
```bash
# Edit the .env file
nano .env

# Change this line:
OPENAI_API_KEY=your_openai_api_key_here

# To your actual key:
OPENAI_API_KEY=sk-your-actual-openai-key-here
```

### 3. Test Your Setup
```bash
# Test with basic functionality
python px4_chatbot.py -q "What flight modes are available?"

# Test with AI-powered responses
python px4_chatbot.py -q "How do I calibrate sensors?" --show-eval
```

## ⚙️ Configuration Options

### Environment Variables

The system supports the following environment variables in your `.env` file:

#### **OPENAI_API_KEY** (Optional)
- **Purpose**: Enables AI-powered responses using GPT models
- **Default**: None (uses rule-based responses)
- **Example**: `OPENAI_API_KEY=sk-proj-abc123...`
- **Get Key**: https://platform.openai.com/account/api-keys

#### **OPENAI_MODEL** (Optional)
- **Purpose**: Specifies which OpenAI model to use
- **Default**: `gpt-4`
- **Options**: `gpt-4`, `gpt-4-turbo`, `gpt-3.5-turbo`
- **Example**: `OPENAI_MODEL=gpt-4-turbo`

#### **LOG_LEVEL** (Optional)
- **Purpose**: Controls logging verbosity
- **Default**: `WARNING`
- **Options**: `DEBUG`, `INFO`, `WARNING`, `ERROR`
- **Example**: `LOG_LEVEL=INFO`

#### **EMBEDDING_MODEL** (Optional)
- **Purpose**: Specifies the sentence transformer model for embeddings
- **Default**: `all-MiniLM-L6-v2`
- **Options**: Any HuggingFace sentence-transformers model
- **Example**: `EMBEDDING_MODEL=all-mpnet-base-v2`

#### **MCP_FILESYSTEM_ENABLED** (Optional)
- **Purpose**: Enables filesystem MCP client for enhanced file reading
- **Default**: `true`
- **Options**: `true`, `false`
- **Example**: `MCP_FILESYSTEM_ENABLED=true`
- **Note**: Requires Node.js and @modelcontextprotocol/server-filesystem

#### **MCP_FILESYSTEM_TIMEOUT** (Optional)
- **Purpose**: Timeout for filesystem operations in seconds
- **Default**: `30`
- **Example**: `MCP_FILESYSTEM_TIMEOUT=30`

### Sample .env File

```bash
# PX4 Agent Environment Variables

# OpenAI API Key for advanced AI-powered responses
OPENAI_API_KEY=sk-proj-your-key-here

# Optional: Use a different OpenAI model
OPENAI_MODEL=gpt-4-turbo

# Optional: Enable more detailed logging
LOG_LEVEL=INFO

# Optional: Use a different embedding model
# EMBEDDING_MODEL=all-mpnet-base-v2

# MCP Filesystem Configuration
MCP_FILESYSTEM_ENABLED=true
MCP_FILESYSTEM_TIMEOUT=30
```

## 🎯 Operating Modes

### Rule-Based Mode (Default)
- **When**: No `OPENAI_API_KEY` provided or invalid key
- **Features**:
  - PX4 knowledge base responses
  - Vector database search
  - Context re-ranking
  - Response evaluation
  - No external API calls

### AI-Powered Mode
- **When**: Valid `OPENAI_API_KEY` provided
- **Features**:
  - All rule-based features PLUS:
  - GPT-powered response generation
  - Automatic response improvement
  - Advanced natural language understanding
  - Context-aware explanations

## 🔒 Security Best Practices

### API Key Management
```bash
# ✅ DO: Store in .env file
echo "OPENAI_API_KEY=sk-your-key" >> .env

# ❌ DON'T: Hardcode in scripts
OPENAI_API_KEY="sk-your-key"  # Never do this

# ❌ DON'T: Commit to git
git add .env  # .env is in .gitignore

# ✅ DO: Use environment variables in production
export OPENAI_API_KEY="sk-your-key"
```

### File Permissions
```bash
# Secure your .env file
chmod 600 .env

# Check permissions
ls -la .env
# Should show: -rw------- (owner read/write only)
```

## 🚀 Advanced Configuration

### Custom Models

#### Using Different OpenAI Models
```bash
# For faster responses (cheaper)
OPENAI_MODEL=gpt-3.5-turbo

# For highest quality (more expensive)
OPENAI_MODEL=gpt-4

# For balanced performance
OPENAI_MODEL=gpt-4-turbo
```

#### Using Different Embedding Models
```bash
# Larger, more accurate model (slower)
EMBEDDING_MODEL=all-mpnet-base-v2

# Multilingual support
EMBEDDING_MODEL=paraphrase-multilingual-MiniLM-L12-v2

# Code-specific model
EMBEDDING_MODEL=microsoft/codebert-base
```

### Development Settings
```bash
# Enable debug logging
LOG_LEVEL=DEBUG

# Use faster model for development
OPENAI_MODEL=gpt-3.5-turbo

# Use smaller embedding model for speed
EMBEDDING_MODEL=all-MiniLM-L6-v2
```

### Production Settings
```bash
# Minimal logging
LOG_LEVEL=ERROR

# High-quality model
OPENAI_MODEL=gpt-4

# Balanced embedding model
EMBEDDING_MODEL=all-MiniLM-L6-v2
```

## 🔄 Configuration Validation

### Test Your Configuration
```bash
# Test basic functionality
python px4_chatbot.py -q "test" --no-eval

# Test AI functionality
python px4_chatbot.py -q "test" --show-eval

# Test evaluation system
python demo_evaluation.py
```

### Troubleshooting

#### API Key Issues
```bash
# Check if key is loaded
python -c "import os; from dotenv import load_dotenv; load_dotenv(); print('Key loaded:', bool(os.getenv('OPENAI_API_KEY')))"

# Test API connection
python -c "
from dotenv import load_dotenv
load_dotenv()
from openai import OpenAI
import os
client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
print('Models:', [m.id for m in client.models.list().data[:3]])
"
```

#### Model Issues
```bash
# Check available models
python -c "
from dotenv import load_dotenv
load_dotenv()
from openai import OpenAI
import os
client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
models = [m.id for m in client.models.list().data if 'gpt' in m.id]
print('Available GPT models:', models)
"
```

#### Embedding Issues
```bash
# Test embedding model
python -c "
from sentence_transformers import SentenceTransformer
import os
model_name = os.getenv('EMBEDDING_MODEL', 'all-MiniLM-L6-v2')
model = SentenceTransformer(model_name)
print('Embedding dimension:', model.get_sentence_embedding_dimension())
"
```

## 📊 Performance Tuning

### For Speed
```env
OPENAI_MODEL=gpt-3.5-turbo
EMBEDDING_MODEL=all-MiniLM-L6-v2
LOG_LEVEL=ERROR
```

### For Quality
```env
OPENAI_MODEL=gpt-4
EMBEDDING_MODEL=all-mpnet-base-v2
LOG_LEVEL=INFO
```

### For Cost Optimization
```env
OPENAI_MODEL=gpt-3.5-turbo
# Use rule-based mode for most queries
# Only use AI mode for complex questions
```

## 🔧 Environment-Specific Configs

### Development (.env.development)
```env
OPENAI_API_KEY=sk-dev-key
OPENAI_MODEL=gpt-3.5-turbo
LOG_LEVEL=DEBUG
EMBEDDING_MODEL=all-MiniLM-L6-v2
```

### Production (.env.production)
```env
OPENAI_API_KEY=sk-prod-key
OPENAI_MODEL=gpt-4
LOG_LEVEL=WARNING
EMBEDDING_MODEL=all-MiniLM-L6-v2
```

### Load Specific Environment
```bash
# Copy appropriate config
cp .env.development .env
# or
cp .env.production .env
```

## 🔧 MCP Filesystem Setup

### Prerequisites
The filesystem MCP client requires Node.js and the MCP filesystem server:

```bash
# Check Node.js installation
node --version

# Install MCP filesystem server
npm install -g @modelcontextprotocol/server-filesystem

# Test installation
mcp-server-filesystem . | head -5
```

### Configuration
Enable the filesystem MCP client in your `.env` file:

```env
# Enable enhanced file reading
MCP_FILESYSTEM_ENABLED=true

# Set timeout for filesystem operations
MCP_FILESYSTEM_TIMEOUT=30
```

### Benefits
- **Richer Context**: Complete files + semantic chunks = better responses
- **Maintained Reliability**: Your working vector DB remains untouched
- **Optional Enhancement**: Can disable MCP and work exactly as before
- **Simple Integration**: Minimal changes to existing tested code
- **Best of Both Worlds**: Semantic discovery + complete file access

### Troubleshooting
```bash
# Test MCP client directly
python filesystem_mcp_client.py

# Check if MCP server is working
echo '{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "test", "version": "1.0.0"}}}' | mcp-server-filesystem . | head -3
```

## 🆘 Support

### Common Issues

1. **"No OpenAI API key found"**
   - Check `.env` file exists
   - Verify key format: `OPENAI_API_KEY=sk-...`
   - Ensure no extra spaces or quotes

2. **"API connection failed"**
   - Verify API key is valid
   - Check internet connection
   - Confirm sufficient API credits

3. **"Model not found"**
   - Verify model name is correct
   - Check available models with your API key
   - Some models require special access

4. **"Embedding model failed"**
   - Check model name spelling
   - Ensure sufficient disk space
   - Verify internet connection for first download

5. **"MCP filesystem client not available"**
   - Install Node.js: `node --version`
   - Install MCP server: `npm install -g @modelcontextprotocol/server-filesystem`
   - Check MCP_FILESYSTEM_ENABLED setting in .env
   - Verify PX4 firmware path is accessible

### Getting Help

```bash
# Show current configuration
python px4_chatbot.py --help

# Test configuration
python -c "
from dotenv import load_dotenv
load_dotenv()
import os
print('OPENAI_API_KEY:', 'Set' if os.getenv('OPENAI_API_KEY') else 'Not set')
print('OPENAI_MODEL:', os.getenv('OPENAI_MODEL', 'gpt-4'))
print('LOG_LEVEL:', os.getenv('LOG_LEVEL', 'WARNING'))
"
```

---

🔧 **Need more help?** Check the main README.md or create an issue in the repository. 