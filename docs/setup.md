# ULog Parser WebApp - Setup Guide

## Overview
This guide will help you set up and run the ULog Parser WebApp, a comprehensive flight data analysis tool that processes PX4 ULog files and provides AI-powered insights.

## Prerequisites

### System Requirements
- **OS**: Linux (Ubuntu 20.04+ recommended), macOS, or Windows with WSL2
- **Docker**: Docker Engine 20.10+ and Docker Compose 2.0+
- **RAM**: Minimum 8GB, recommended 16GB+
- **Storage**: At least 10GB free space
- **GPU**: Optional but recommended for AI processing (NVIDIA GPU with CUDA support)

### Software Dependencies
- Docker and Docker Compose
- Git
- curl (for health checks)

## Quick Start

### 1. Clone the Repository
```bash
git clone <repository-url>
cd ulog_parser_webapp
```

### 2. Start the Application
```bash
# Start all services
docker-compose up --build

# Or run in detached mode
docker-compose up --build -d
```

### 3. Access the Application
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:5000
- **Ollama (LLM)**: http://localhost:11434
- **ChromaDB**: http://localhost:8001

## Detailed Setup Instructions

### Docker Setup

#### Install Docker (Ubuntu/Debian)
```bash
# Update package index
sudo apt-get update

# Install prerequisites
sudo apt-get install apt-transport-https ca-certificates curl gnupg lsb-release

# Add Docker's official GPG key
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg

# Add Docker repository
echo "deb [arch=amd64 signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# Install Docker Engine
sudo apt-get update
sudo apt-get install docker-ce docker-ce-cli containerd.io

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Add user to docker group
sudo usermod -aG docker $USER
```

#### Install Docker (macOS)
```bash
# Using Homebrew
brew install --cask docker

# Or download from https://docs.docker.com/desktop/mac/install/
```

### GPU Support (Optional)

#### NVIDIA GPU Setup
If you have an NVIDIA GPU, enable GPU acceleration:

1. **Install NVIDIA Drivers**:
   ```bash
   sudo apt-get install nvidia-driver-470
   ```

2. **Install NVIDIA Container Toolkit**:
   ```bash
   distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
   curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
   curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | sudo tee /etc/apt/sources.list.d/nvidia-docker.list

   sudo apt-get update
   sudo apt-get install nvidia-docker2
   sudo systemctl restart docker
   ```

3. **Verify GPU Support**:
   ```bash
   docker run --rm --gpus all nvidia/cuda:11.0-base nvidia-smi
   ```

## Configuration

### Environment Variables
The application uses several environment variables that can be customized:

```bash
# LLM Configuration
OLLAMA_MODEL=llama3.2:1b
OLLAMA_NUM_CTX=2048
OLLAMA_NUM_THREAD=8
OLLAMA_NUM_GPU=1

# Logging
LOGGING_LEVEL=DEBUG
LLM_THREAD_POOL_SIZE=5

# Service URLs
OLLAMA_BASE_URL=http://ollama:11434
CHROMADB_HOST=chromadb
CHROMADB_PORT=8000
MCP_SERVER_URL=http://mcp-server:8080
PX4_AGENT_URL=http://px4-agent:8080
```

### Custom Configuration
You can override default settings by creating a `.env` file in the project root:

```bash
# Create .env file
cp .env.example .env

# Edit configuration
nano .env
```

## Running the Application

### Development Mode
```bash
# Start with live reload
docker-compose up --build

# View logs
docker-compose logs -f backend
docker-compose logs -f frontend
```

### Production Mode
```bash
# Build optimized images
docker-compose -f docker-compose.prod.yml up --build -d

# Monitor services
docker-compose ps
```

### Using Docker Utilities
The project includes a comprehensive Docker management utility:

```bash
# Check system status
./docker-util.sh status

# Smart reset (preserves data)
./docker-util.sh reset

# Nuclear cleanup (destroys everything)
./docker-util.sh clean
```

## Troubleshooting

### Common Issues

#### 1. Port Conflicts
If you get port binding errors:
```bash
# Check what's using the ports
./docker-util.sh status

# Free up ports
./docker-util.sh reset
```

#### 2. GPU Issues
If GPU acceleration isn't working:
```bash
# Check NVIDIA drivers
nvidia-smi

# Test Docker GPU support
docker run --rm --gpus all nvidia/cuda:11.0-base nvidia-smi
```

#### 3. Memory Issues
If containers are running out of memory:
```bash
# Check system memory
free -h

# Increase Docker memory limits in docker-compose.yml
```

#### 4. Model Loading Issues
If the LLM model fails to load:
```bash
# Check Ollama logs
docker-compose logs ollama

# Manually pull the model
docker-compose exec ollama ollama pull llama3.2:1b
```

### Health Checks
Monitor the health of all services:

```bash
# Check all services
docker-compose ps

# Check specific service health
curl http://localhost:5000/health
curl http://localhost:11434/api/version
```

### Logs and Debugging
Access logs for debugging:

```bash
# All services
docker-compose logs

# Specific service
docker-compose logs backend
docker-compose logs frontend
docker-compose logs ollama

# Follow logs in real-time
docker-compose logs -f backend
```

## Data Management

### Uploaded Files
- **Location**: `backend/data/` (automatically created)
- **Format**: ULog files (`.ulg` extension)
- **Naming**: `flight-{timestamp}-{sequence}_{original_name}.ulg`
- **Cleanup**: Use `./docker-util.sh reset` to clean uploaded files

### Logs and Reports
- **Application Logs**: `backend/logs/`
- **Health Check Reports**: `backend/logs/ulog_parser_app_report/`
- **Parameter Differences**: `backend/logs/param_diff_log/`
- **LLM Interactions**: `backend/logs/llm/`

## Performance Optimization

### For Better Performance
1. **Use GPU**: Enable NVIDIA GPU support for faster AI processing
2. **Increase Memory**: Allocate more RAM to Docker containers
3. **SSD Storage**: Use SSD storage for faster file I/O
4. **Network**: Ensure good network connectivity for model downloads

### Resource Allocation
Recommended resource allocation:
- **CPU**: 4+ cores
- **RAM**: 16GB+
- **Storage**: 50GB+ SSD
- **GPU**: NVIDIA RTX 3060+ (optional but recommended)

## Security Considerations

### Production Deployment
1. **Use HTTPS**: Configure SSL/TLS certificates
2. **Firewall**: Restrict access to necessary ports only
3. **Authentication**: Implement user authentication
4. **Data Encryption**: Encrypt sensitive data at rest
5. **Regular Updates**: Keep Docker images and dependencies updated

### Network Security
```bash
# Only expose necessary ports
# Default ports:
# - 3000: Frontend
# - 5000: Backend API
# - 11434: Ollama (internal only in production)
```

## Support and Maintenance

### Regular Maintenance
```bash
# Update dependencies
docker-compose pull
docker-compose up --build

# Clean up old images
docker system prune -a

# Backup important data
tar -czf backup-$(date +%Y%m%d).tar.gz backend/logs/ backend/data/
```

### Getting Help
- Check the [Implementation Details](implementation_details.md) for technical information
- Review [README.md](../README.md) for project overview
- Check logs for error messages
- Use the Docker utility script for system diagnostics

## Next Steps
After setup, you can:
1. Upload ULog files through the web interface
2. View real-time processing status
3. Analyze flight data with AI-powered insights
4. Download analysis reports and parameter differences
5. Use the chat interface for flight-specific questions 