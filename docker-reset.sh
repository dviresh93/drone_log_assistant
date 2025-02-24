#!/bin/bash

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
    pid=$(lsof -t -i:$port)
    if [ ! -z "$pid" ]; then
        print_warning "Found process using port $port. Killing PID: $pid"
        kill -9 $pid
        check_status "Successfully killed process on port $port" "Failed to kill process on port $port"
    else
        print_status "No processes found on port $port"
    fi
}

# Function to clean up Docker disk space
docker_cleanup() {
    print_status "Starting Docker cleanup process..."
    
    # Get initial disk usage
    initial_space=$(docker system df -v)
    
    # Remove unused images
    print_status "Removing unused Docker images..."
    docker image prune -af
    check_status "Successfully removed unused images" "Failed to remove unused images"
    
    # Clean build cache
    print_status "Cleaning Docker build cache..."
    docker builder prune -f
    check_status "Successfully cleaned build cache" "Failed to clean build cache"
    
    # Remove unused volumes
    print_status "Removing unused volumes..."
    docker volume prune -f
    check_status "Successfully removed unused volumes" "Failed to remove volumes"
    
    # Clean entire system (containers, networks, images not in use)
    print_status "Performing system-wide Docker cleanup..."
    docker system prune -af
    check_status "Successfully performed system-wide cleanup" "Failed to perform system-wide cleanup"
    
    # Get final disk usage
    final_space=$(docker system df -v)
    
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
    
    # Stop all running containers
    print_status "Stopping all running containers..."
    docker stop $(docker ps -aq) 2>/dev/null || true
    
    # Remove all containers
    print_status "Removing all containers..."
    docker rm $(docker ps -aq) 2>/dev/null || true
    
    # Remove all volumes
    print_status "Removing all volumes..."
    docker volume rm $(docker volume ls -q) 2>/dev/null || true
    
    # Remove all networks
    print_status "Removing all networks..."
    docker network prune -f 2>/dev/null || true
    
    # Execute the cleanup function
    docker_cleanup
    
    # Kill processes on common Docker ports
    kill_port_process 3000
    kill_port_process 5000
    kill_port_process 8080
    
    # Stop Docker services
    print_status "Stopping Docker services..."
    systemctl stop docker.socket
    systemctl stop docker
    systemctl stop containerd
    
    # Small delay to ensure services are stopped
    sleep 2
    
    # Start Docker services
    print_status "Starting Docker services..."
    systemctl start containerd
    check_status "Containerd started" "Failed to start containerd"
    
    systemctl start docker
    check_status "Docker started" "Failed to start Docker"
    
    # Verify Docker is running
    docker ps >/dev/null 2>&1
    check_status "Docker is running properly" "Docker is not running properly"
    
    print_status "Docker reset completed successfully!"
}

# Execute the reset function
docker_reset