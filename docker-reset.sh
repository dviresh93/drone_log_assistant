#!/bin/bash

# =================================================================
# DEPRECATED: This script is deprecated and will be removed
# =================================================================
# Please use the new comprehensive Docker utility:
#   ./docker-util.sh reset    # For smart project reset
#   ./docker-util.sh clean    # For nuclear cleanup
#   ./docker-util.sh status   # For system analysis
# =================================================================
# This script will be removed in a future update
# =================================================================

echo -e "\033[1;33m[WARNING] This script is deprecated!\033[0m"
echo -e "\033[1;33mPlease use: ./docker-util.sh reset\033[0m"
echo
read -p "Press Enter to continue with old script, or Ctrl+C to cancel..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print status messages
print_status() {
    echo -e "${GREEN}[+] $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}[!] $1${NC}"
}

print_error() {
    echo -e "${RED}[-] $1${NC}"
}

# Function to check if command executed successfully
check_status() {
    if [ $? -eq 0 ]; then
        print_status "$1"
    else
        print_error "$2"
        exit 1
    fi
}

# Check if script is run as root
if [ "$EUID" -ne 0 ]; then
    print_error "Please run as root (use sudo)"
    exit 1
fi

# Function to kill processes using specific ports
kill_port_process() {
    local port=$1
    print_status "Checking processes on port $port..."
    
    # Find and kill processes using the port
    pid=$(lsof -t -i:$port 2>/dev/null)
    if [ ! -z "$pid" ]; then
        print_warning "Found process using port $port. Killing PID: $pid"
        kill -9 $pid 2>/dev/null
        sleep 1
        # Double check if process is still running
        if kill -0 $pid 2>/dev/null; then
            print_error "Failed to kill process on port $port"
        else
            print_status "Successfully killed process on port $port"
        fi
    else
        print_status "No processes found on port $port"
    fi
}

# Function to clean up Docker disk space
docker_cleanup() {
    print_status "Starting Docker cleanup process..."
    
    # Get initial disk usage
    print_status "Getting initial disk usage..."
    initial_space=$(docker system df 2>/dev/null || echo "Unable to get initial disk usage")
    
    # Remove unused images
    print_status "Removing unused Docker images..."
    docker image prune -af 2>/dev/null || true
    check_status "Successfully removed unused images" "Failed to remove unused images"
    
    # Clean build cache
    print_status "Cleaning Docker build cache..."
    docker builder prune -f 2>/dev/null || true
    check_status "Successfully cleaned build cache" "Failed to clean build cache"
    
    # Remove unused volumes
    print_status "Removing unused volumes..."
    docker volume prune -f 2>/dev/null || true
    check_status "Successfully removed unused volumes" "Failed to remove volumes"
    
    # Clean entire system (containers, networks, images not in use)
    print_status "Performing system-wide Docker cleanup..."
    docker system prune -af 2>/dev/null || true
    check_status "Successfully performed system-wide cleanup" "Failed to perform system-wide cleanup"
    
    # Get final disk usage
    print_status "Getting final disk usage..."
    final_space=$(docker system df 2>/dev/null || echo "Unable to get final disk usage")
    
    print_status "Docker cleanup completed!"
    print_status "Disk space summary:"
    echo -e "${YELLOW}Before cleanup:${NC}"
    echo "$initial_space"
    echo -e "${GREEN}After cleanup:${NC}"
    echo "$final_space"
}

# Main reset function
docker_reset() {
    print_status "Starting Docker reset process..."
    
    # Kill processes on common Docker ports FIRST to avoid binding conflicts
    print_status "Killing processes on common ports..."
    kill_port_process 3000   # Frontend
    kill_port_process 5000   # Backend
    kill_port_process 8080   # Alternative backend
    kill_port_process 11434  # Ollama
    
    # Stop Docker Compose services if docker-compose.yml exists
    if [ -f "docker-compose.yml" ]; then
        print_status "Stopping Docker Compose services..."
        docker-compose down --remove-orphans 2>/dev/null || true
    fi
    
    # Stop all running containers
    print_status "Stopping all running containers..."
    if [ "$(docker ps -q)" ]; then
        docker stop $(docker ps -aq) 2>/dev/null || true
    else
        print_status "No running containers to stop"
    fi
    
    # Remove all containers
    print_status "Removing all containers..."
    if [ "$(docker ps -aq)" ]; then
        docker rm $(docker ps -aq) 2>/dev/null || true
    else
        print_status "No containers to remove"
    fi
    
    # Remove all volumes
    print_status "Removing all volumes..."
    if [ "$(docker volume ls -q)" ]; then
        docker volume rm $(docker volume ls -q) 2>/dev/null || true
    else
        print_status "No volumes to remove"
    fi
    
    # Remove all networks (except default ones)
    print_status "Removing all custom networks..."
    docker network prune -f 2>/dev/null || true
    
    # Execute the cleanup function
    docker_cleanup
    
    # Stop Docker services
    print_status "Stopping Docker services..."
    systemctl stop docker.socket 2>/dev/null || true
    systemctl stop docker 2>/dev/null || true
    systemctl stop containerd 2>/dev/null || true
    
    # Small delay to ensure services are stopped
    sleep 3
    
    # Start Docker services
    print_status "Starting Docker services..."
    systemctl start containerd
    check_status "Containerd started" "Failed to start containerd"
    
    systemctl start docker
    check_status "Docker started" "Failed to start Docker"
    
    # Wait for Docker to be ready
    sleep 2
    
    # Verify Docker is running
    docker ps >/dev/null 2>&1
    check_status "Docker is running properly" "Docker is not running properly"
    
    print_status "Docker reset completed successfully!"
    print_status "You can now run 'docker-compose up' to start your services"
}

# Execute the reset function
docker_reset