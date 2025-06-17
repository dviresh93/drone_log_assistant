# Complete NVIDIA Docker Setup & Troubleshooting Guide

## ✅ Your Working Configuration

### 1. Docker Compose File (docker-compose.yml)
```yaml
# Docker Compose file with NVIDIA GPU support for Ollama

services:
  backend:
    build: ./backend
    ports:
      - "5000:5000"
    volumes:
      - ./backend:/app
      - ./logs:/app/logs
    environment:
      - FLASK_ENV=production
      - PYTHONUNBUFFERED=1
      - LLM_PROVIDER=ollama
      - OLLAMA_BASE_URL=http://ollama:11434
      - OLLAMA_MODEL=llama3.2:3b
      - OLLAMA_NUM_CTX=4096
      - OLLAMA_NUM_THREAD=4
      - OLLAMA_NUM_GPU=1
      - LOGGING_LEVEL=DEBUG
      - LLM_THREAD_POOL_SIZE=5
      - OLLAMA_OPTIMIZATION_TIMEOUT=120
    depends_on:
      - ollama
    command: >
      bash -c "sleep 5 && 
      python scripts/optimize_ollama.py || true && 
      python ulog_api_gateway.py"
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:5000/health"]
      interval: 10s
      timeout: 5s
      retries: 3
      start_period: 30s

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    environment:
      - CHOKIDAR_USEPOLLING=true
      - REACT_APP_API_URL=http://localhost:5000
    depends_on:
      backend:
        condition: service_healthy

  ollama:
    image: ollama/ollama:latest
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama
    # 🎯 GPU CONFIGURATION - THIS IS THE KEY PART
    deploy:
      resources:
        limits:
          memory: 8G
          cpus: '4'
        reservations:
          devices:
            - driver: nvidia
              count: all  # Use all GPUs
              capabilities: [gpu]
    environment:
      - OLLAMA_MODELS=/root/.ollama/models
      - OLLAMA_HOST=0.0.0.0
      - OLLAMA_KEEP_ALIVE=5m
      # GPU-specific environment variables
      - NVIDIA_VISIBLE_DEVICES=all
      - NVIDIA_DRIVER_CAPABILITIES=compute,utility
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:11434/api/version"]
      interval: 10s
      timeout: 5s
      retries: 3
      start_period: 10s

volumes:
  ollama_data:
```

## 🔧 Prerequisites (Already Done)

These are already working on your system:

1. **NVIDIA Drivers**: Version 575.51.03 ✅
2. **NVIDIA Container Toolkit**: Version 1.17.7 ✅
3. **Docker**: Working with GPU support ✅

## 🚀 How to Start Your Application

### Normal Startup
```bash
# Navigate to your project directory
cd /path/to/your/project

# Start all services
docker-compose up -d

# Verify GPU is working
docker-compose exec ollama ls -la /dev/nvidia*
```

### Verify GPU Usage
```bash
# Monitor GPU in real-time
watch nvidia-smi

# Test with a model (in another terminal)
docker-compose exec ollama ollama run llama3.2:3b "Hello"
```

## 🩹 The Nuclear Fix (When Things Break)

**Use this when Docker gets into a weird state:**

```bash
# Step 1: Stop everything
docker-compose down --remove-orphans

# Step 2: Clean up all Docker resources
docker system prune -a -f --volumes

# Step 3: Restart Docker daemon
sudo systemctl restart docker

# Step 4: Start fresh
docker-compose up -d
```

## 🚨 Common Issues & Quick Fixes

### Issue 1: Port Already in Use
```
Error: bind: address already in use
```

**Fix:**
```bash
# Find what's using the port
sudo lsof -i :11434

# Kill the process (replace PID with actual process ID)
sudo kill <PID>

# Or kill all docker-proxy processes
sudo pkill docker-proxy
```

### Issue 2: GPU Not Detected
```bash
# Check if GPU devices are mounted
docker-compose exec ollama ls -la /dev/nvidia*

# If no devices, restart with the nuclear fix above
```

### Issue 3: Network Issues
```
Error: network not found
```

**Fix:**
```bash
# Use the nuclear fix - it always works
docker-compose down --remove-orphans
docker system prune -a -f --volumes
sudo systemctl restart docker
docker-compose up -d
```

## 📊 How to Verify GPU is Working

### Quick Check
```bash
# Should show nvidia devices
docker-compose exec ollama ls -la /dev/nvidia*
```

### Performance Check
```bash
# Monitor GPU usage while running inference
watch nvidia-smi

# In another terminal, run a model
docker-compose exec ollama ollama run llama3.2:3b "Tell me about AI"
```

### Expected Signs GPU is Working:
- ✅ `/dev/nvidia0`, `/dev/nvidiactl` visible in container
- ✅ GPU memory usage increases during inference
- ✅ Fast response times from models
- ✅ GPU utilization > 0% in nvidia-smi

## 🔄 Maintenance Commands

### Daily Operations
```bash
# Start application
docker-compose up -d

# Stop application
docker-compose down

# View logs
docker-compose logs ollama
```

### Weekly Cleanup
```bash
# Clean up unused Docker resources
docker system prune -f

# Update images
docker-compose pull
```

### When in Doubt
```bash
# The nuclear option - always works
docker-compose down --remove-orphans
docker system prune -a -f --volumes
sudo systemctl restart docker
docker-compose up -d
```

## 🎯 Key Environment Variables for GPU

Make sure these are in your ollama service:
```yaml
environment:
  - NVIDIA_VISIBLE_DEVICES=all
  - NVIDIA_DRIVER_CAPABILITIES=compute,utility
```

## 📝 Notes

1. **Docker Compose Version**: Remove the `version:` line to avoid warnings
2. **GPU Count**: Use `count: 1` if you only want to use one GPU
3. **Memory Limits**: Adjust the 8G limit based on your needs
4. **Port Conflicts**: Change `11434:11434` to `11435:11434` if you have conflicts

## 🆘 Emergency Troubleshooting

If nothing works, run these commands in order:
```bash
# 1. Nuclear Docker cleanup
docker-compose down --remove-orphans
docker system prune -a -f --volumes
sudo systemctl restart docker

# 2. Check NVIDIA drivers still work
nvidia-smi

# 3. Verify NVIDIA Container Toolkit
nvidia-ctk --version

# 4. Start fresh
docker-compose up -d

# 5. Verify GPU access
docker-compose exec ollama ls -la /dev/nvidia*
```

This should get you back to a working state every time!