#!/bin/bash

# =================================================================
# ULog Parser WebApp - Docker Utility Tool
# =================================================================
# A comprehensive Docker management utility with three modes:
#   status: Analyze and report Docker system state
#   reset:  Smart project-specific reset (preserves data)
#   clean:  Nuclear system-wide cleanup (destroys everything)
# =================================================================

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
PURPLE='\033[0;35m'
NC='\033[0m' # No Color

# Project configuration
PROJECT_NAME="ulog_parser_webapp"
SERVICES=("backend" "frontend" "ollama" "chromadb" "px4-agent")
PORTS=(3000 5000 8000 8001 8080 8081 11434)
PRESERVE_VOLUMES=("ollama_data" "chromadb_data")

# Utility functions
print_status() { echo -e "${GREEN}[✓] $1${NC}"; }
print_warning() { echo -e "${YELLOW}[!] $1${NC}"; }
print_error() { echo -e "${RED}[✗] $1${NC}"; }
print_info() { echo -e "${BLUE}[i] $1${NC}"; }
print_header() { echo -e "${CYAN}[=] $1${NC}"; }
print_subheader() { echo -e "${PURPLE}[-] $1${NC}"; }

# Function to print a separator
print_separator() {
    echo -e "${BLUE}=================================================================${NC}"
}

# Function to format bytes to human readable (currently unused but available for future use)
format_bytes() {
    local bytes=$1
    if [ -z "$bytes" ] || [ "$bytes" = "0" ]; then
        echo "0 B"
        return
    fi
    
    local units=("B" "KB" "MB" "GB" "TB")
    local unit_index=0
    local size=$bytes
    
    while [ $size -gt 1024 ] && [ $unit_index -lt 4 ]; do
        size=$((size / 1024))
        unit_index=$((unit_index + 1))
    done
    
    echo "${size}${units[$unit_index]}"
}

# Function to ask for confirmation
confirm() {
    local message="$1"
    local default="${2:-n}"
    
    if [ "$default" = "y" ]; then
        local prompt="[Y/n]"
    else
        local prompt="[y/N]"
    fi
    
    echo -e "${YELLOW}$message $prompt${NC}"
    read -r response
    
    if [ -z "$response" ]; then
        response="$default"
    fi
    
    case "$response" in
        [yY][eE][sS]|[yY]) return 0 ;;
        *) return 1 ;;
    esac
}

# =================================================================
# STATUS MODE - Comprehensive Docker Analysis
# =================================================================

show_system_overview() {
    print_header "Docker System Overview"
    
    # Check Docker daemon
    if docker ps >/dev/null 2>&1; then
        print_status "Docker daemon is running"
    else
        print_error "Docker daemon is not running or accessible"
        return 1
    fi
    
    # System info
    local docker_version=$(docker version --format '{{.Server.Version}}' 2>/dev/null || echo "unknown")
    print_info "Docker version: $docker_version"
    
    # System disk usage
    if command -v docker system df >/dev/null 2>&1; then
        echo
        print_subheader "Docker Disk Usage:"
        docker system df 2>/dev/null || print_warning "Could not get disk usage info"
    fi
    
    echo
}

show_containers_status() {
    print_header "Container Analysis"
    
    local total_containers=$(docker ps -a --format "table {{.ID}}" 2>/dev/null | tail -n +2 | wc -l)
    local running_containers=$(docker ps --format "table {{.ID}}" 2>/dev/null | tail -n +2 | wc -l)
    local stopped_containers=$((total_containers - running_containers))
    
    print_info "Total containers: $total_containers (Running: $running_containers, Stopped: $stopped_containers)"
    
    # Project-specific containers
    echo
    print_subheader "Project Containers (${PROJECT_NAME}):"
    local project_containers=$(docker ps -a --filter "label=com.docker.compose.project=${PROJECT_NAME}" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}" 2>/dev/null)
    
    if [ -n "$project_containers" ]; then
        echo "$project_containers"
    else
        print_warning "No project containers found"
    fi
    
    # All running containers
    echo
    print_subheader "All Running Containers:"
    local all_running=$(docker ps --format "table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}" 2>/dev/null)
    if [ -n "$all_running" ]; then
        echo "$all_running"
    else
        print_info "No containers are running"
    fi
    
    echo
}

show_port_analysis() {
    print_header "Port Analysis"
    
    # Check if lsof is available
    if ! command -v lsof >/dev/null 2>&1; then
        print_warning "lsof not available - cannot check port conflicts"
        print_info "Install lsof to enable port analysis: sudo apt-get install lsof"
        echo
        return
    fi
    
    print_info "Checking application ports..."
    local conflicts=0
    
    for port in "${PORTS[@]}"; do
        local process=$(lsof -t -i:$port 2>/dev/null)
        if [ -n "$process" ]; then
            local process_info=$(ps -p "$process" -o pid,comm,args --no-headers 2>/dev/null || echo "$process unknown unknown")
            print_warning "Port $port: BUSY (PID: $process_info)"
            conflicts=$((conflicts + 1))
        else
            print_status "Port $port: FREE"
        fi
    done
    
    if [ $conflicts -gt 0 ]; then
        print_warning "Found $conflicts port conflicts that may prevent startup"
    else
        print_status "All application ports are available"
    fi
    
    echo
}

show_volumes_analysis() {
    print_header "Volume Analysis"
    
    local total_volumes=$(docker volume ls -q 2>/dev/null | wc -l)
    print_info "Total volumes: $total_volumes"
    
    # Project volumes
    echo
    print_subheader "Project Volumes:"
    for vol in "${PRESERVE_VOLUMES[@]}"; do
        local full_vol_name="${PROJECT_NAME}_${vol}"
        if docker volume ls -q 2>/dev/null | grep -q "^${full_vol_name}$"; then
            local vol_info=$(docker volume inspect "$full_vol_name" --format '{{.Mountpoint}}' 2>/dev/null || echo "unknown")
            print_status "$full_vol_name (at: $vol_info)"
        else
            print_warning "$full_vol_name (not found - will be created on startup)"
        fi
    done
    
    # All volumes
    echo
    print_subheader "All Volumes:"
    local volumes_info=$(docker volume ls --format "table {{.Name}}\t{{.Driver}}" 2>/dev/null)
    if [ -n "$volumes_info" ]; then
        echo "$volumes_info"
    else
        print_info "No volumes found"
    fi
    
    echo
}

show_networks_analysis() {
    print_header "Network Analysis"
    
    local total_networks=$(docker network ls -q 2>/dev/null | wc -l)
    print_info "Total networks: $total_networks"
    
    echo
    print_subheader "All Networks:"
    local networks_info=$(docker network ls --format "table {{.Name}}\t{{.Driver}}\t{{.Scope}}" 2>/dev/null)
    if [ -n "$networks_info" ]; then
        echo "$networks_info"
    else
        print_info "No custom networks found"
    fi
    
    echo
}

show_recommendations() {
    print_header "Recommendations"
    
    # Check for common issues
    local running_containers=$(docker ps -q 2>/dev/null | wc -l)
    local port_conflicts=0
    for port in "${PORTS[@]}"; do
        if lsof -t -i:$port >/dev/null 2>&1; then
            port_conflicts=$((port_conflicts + 1))
        fi
    done
    
    if [ $port_conflicts -gt 0 ]; then
        print_warning "Action needed: $port_conflicts port conflicts detected"
        print_info "  → Run: ./docker-util.sh reset"
    fi
    
    if [ $running_containers -eq 0 ]; then
        print_info "No containers running - system is clean"
        print_info "  → Run: docker-compose up --build"
    elif [ $running_containers -gt 10 ]; then
        print_warning "Many containers running ($running_containers) - consider cleanup"
        print_info "  → Run: ./docker-util.sh clean (careful: destructive)"
    fi
    
    # Check disk usage
    local docker_size=$(docker system df --format "table {{.Type}}\t{{.TotalCount}}\t{{.Size}}" 2>/dev/null | grep "Images" | awk '{print $3}' || echo "0B")
    if [[ "$docker_size" == *"GB"* ]]; then
        local size_num=$(echo "$docker_size" | sed 's/GB.*//' | sed 's/\.//')
        if [ "$size_num" -gt 1000 ]; then
            print_warning "Docker using significant disk space: $docker_size"
            print_info "  → Run: docker system prune -a (removes unused images)"
        fi
    fi
    
    echo
}

# =================================================================
# RESET MODE - Smart Project Reset
# =================================================================

reset_project() {
    print_separator
    echo -e "${CYAN}       ULog Parser WebApp - Smart Reset${NC}"
    print_separator
    
    print_info "This will:"
    print_info "  ✓ Stop and remove project containers"
    print_info "  ✓ Kill processes on application ports"
    print_info "  ✓ Clean Docker networks and build cache"
    print_info "  ✓ Preserve: Ollama models, ChromaDB data, base images"
    print_warning "  ✗ Remove: Running containers, networks, build cache"
    
    echo
    if ! confirm "Proceed with smart reset?" "n"; then
        print_info "Reset cancelled"
        return 0
    fi
    
    # Step 1: Kill port processes
    echo
    print_header "Step 1: Freeing application ports"
    for port in "${PORTS[@]}"; do
        local pids=$(lsof -t -i:$port 2>/dev/null)
        if [ -n "$pids" ]; then
            print_warning "Killing processes on port $port: $pids"
            if echo "$pids" | xargs -r kill -9 2>/dev/null; then
                sleep 1
                if ! lsof -t -i:$port >/dev/null 2>&1; then
                    print_status "Port $port freed"
                else
                    print_warning "Port $port may still be in use"
                fi
            else
                print_error "Failed to kill processes on port $port (need sudo?)"
                print_info "  → Try: sudo ./docker-util.sh reset"
            fi
        else
            print_status "Port $port already free"
        fi
    done
    
    # Step 2: Stop project services
    echo
    print_header "Step 2: Stopping project services"
    if [ -f "docker-compose.yml" ]; then
        docker-compose down --remove-orphans 2>/dev/null || true
        print_status "Docker Compose services stopped"
    else
        print_warning "docker-compose.yml not found"
    fi
    
    # Step 3: Clean project containers
    echo
    print_header "Step 3: Cleaning project containers"
    local project_containers=$(docker ps -aq --filter "label=com.docker.compose.project=${PROJECT_NAME}" 2>/dev/null)
    if [ -n "$project_containers" ]; then
        echo "$project_containers" | xargs -r docker rm -f 2>/dev/null
        print_status "Project containers removed"
    else
        print_status "No project containers to remove"
    fi
    
    # Step 4: Clean Docker system
    echo
    print_header "Step 4: Cleaning Docker system state"
    docker network prune -f 2>/dev/null || true
    docker image prune -f 2>/dev/null || true
    docker builder prune -f 2>/dev/null || true
    docker volume prune -f 2>/dev/null || true
    print_status "Docker system cleaned (preserved named volumes and images)"
    
    # Step 4.5: Clean uploaded flight data
    echo
    print_header "Step 4.5: Cleaning uploaded flight data"
    if [ -d "backend/data" ]; then
        local data_files=$(find backend/data -name "flight-*.ulg" 2>/dev/null | wc -l)
        if [ $data_files -gt 0 ]; then
            print_warning "Found $data_files uploaded flight files to clean"
            if confirm "Remove uploaded flight data files?" "n"; then
                find backend/data -name "flight-*.ulg" -delete 2>/dev/null
                print_status "Uploaded flight data cleaned"
            else
                print_info "Preserved uploaded flight data"
            fi
        else
            print_status "No uploaded flight data to clean"
        fi
    else
        print_info "No data directory found"
    fi
    
    # Step 5: Verify clean state
    echo
    print_header "Step 5: Verifying clean state"
    local free_ports=0
    for port in "${PORTS[@]}"; do
        if ! lsof -i:$port >/dev/null 2>&1; then
            free_ports=$((free_ports + 1))
        fi
    done
    print_status "$free_ports/${#PORTS[@]} application ports are free"
    
    local running=$(docker ps -q | wc -l)
    print_info "$running containers still running (non-project)"
    
    echo
    print_separator
    print_status "Smart reset completed successfully!"
    print_info "Preserved data: Ollama models, ChromaDB embeddings, base images"
    print_info "Next step: docker-compose up --build"
    print_separator
}

# =================================================================
# CLEAN MODE - Nuclear System Reset
# =================================================================

clean_system() {
    print_separator
    echo -e "${RED}       Docker System - Nuclear Cleanup${NC}"
    print_separator
    
    print_error "⚠️  DANGER: This will destroy EVERYTHING in Docker!"
    print_warning "  ✗ ALL containers (running and stopped)"
    print_warning "  ✗ ALL images (including base images)"
    print_warning "  ✗ ALL volumes (including your data)"
    print_warning "  ✗ ALL networks (custom networks)"
    print_warning "  ✗ ALL build cache"
    print_info "  ✓ Complete fresh start"
    
    echo
    print_error "This will take 15-20 minutes to rebuild everything from scratch!"
    
    echo
    if ! confirm "Are you ABSOLUTELY sure you want to proceed?" "n"; then
        print_info "Nuclear cleanup cancelled"
        return 0
    fi
    
    echo
    print_error "Last chance! This cannot be undone!"
    if ! confirm "Type 'yes' to confirm nuclear cleanup: "; then
        print_info "Nuclear cleanup cancelled"
        return 0
    fi
    
    # Step 1: Kill port processes first
    echo
    print_header "Step 1: Freeing all application ports"
    for port in "${PORTS[@]}"; do
        local pids=$(lsof -t -i:$port 2>/dev/null)
        if [ -n "$pids" ]; then
            print_warning "Killing processes on port $port: $pids"
            if echo "$pids" | xargs -r kill -9 2>/dev/null; then
                sleep 1
                if ! lsof -t -i:$port >/dev/null 2>&1; then
                    print_status "Port $port freed"
                else
                    print_warning "Port $port may still be in use"
                fi
            else
                print_error "Failed to kill processes on port $port (need sudo?)"
            fi
        else
            print_status "Port $port already free"
        fi
    done
    
    # Step 2: Stop everything
    echo
    print_header "Step 2: Stopping all containers"
    local running_containers=$(docker ps -q 2>/dev/null)
    if [ -n "$running_containers" ]; then
        echo "$running_containers" | xargs -r docker stop 2>/dev/null
        print_status "All containers stopped"
    else
        print_status "No running containers"
    fi
    
    # Step 3: Remove all containers
    echo
    print_header "Step 3: Removing all containers"
    local all_containers=$(docker ps -aq 2>/dev/null)
    if [ -n "$all_containers" ]; then
        echo "$all_containers" | xargs -r docker rm -f 2>/dev/null
        print_status "All containers removed"
    else
        print_status "No containers to remove"
    fi
    
    # Step 4: Remove all images
    echo
    print_header "Step 4: Removing all images"
    local all_images=$(docker images -aq 2>/dev/null)
    if [ -n "$all_images" ]; then
        echo "$all_images" | xargs -r docker rmi -f 2>/dev/null || true
        print_status "All images removed"
    else
        print_status "No images to remove"
    fi
    
    # Step 5: Remove all volumes
    echo
    print_header "Step 5: Removing all volumes"
    local all_volumes=$(docker volume ls -q 2>/dev/null)
    if [ -n "$all_volumes" ]; then
        echo "$all_volumes" | xargs -r docker volume rm -f 2>/dev/null || true
        print_status "All volumes removed"
    else
        print_status "No volumes to remove"
    fi
    
    # Step 6: Remove all networks
    echo
    print_header "Step 6: Removing all custom networks"
    docker network prune -f 2>/dev/null || true
    print_status "All custom networks removed"
    
    # Step 7: Clean build cache
    echo
    print_header "Step 7: Cleaning build cache"
    docker builder prune -af 2>/dev/null || true
    print_status "Build cache cleaned"
    
    # Step 8: System prune
    echo
    print_header "Step 8: Final system cleanup"
    docker system prune -af --volumes 2>/dev/null || true
    print_status "System-wide cleanup completed"
    
    echo
    print_separator
    print_status "Nuclear cleanup completed!"
    print_warning "Your Docker system is now completely empty"
    print_info "Next step: docker-compose up --build (will take 15-20 minutes)"
    print_separator
}

# =================================================================
# MAIN FUNCTION
# =================================================================

show_usage() {
    echo -e "${CYAN}ULog Parser WebApp - Docker Utility Tool${NC}"
    echo
    echo "Usage: $0 <mode>"
    echo
    echo "Modes:"
    echo -e "  ${GREEN}status${NC}  - Analyze Docker system and show comprehensive status"
    echo -e "  ${YELLOW}reset${NC}   - Smart project reset (preserves data, ~3 min rebuild)"
    echo -e "  ${RED}clean${NC}   - Nuclear system cleanup (destroys everything, ~20 min rebuild)"
    echo
    echo "Examples:"
    echo "  $0 status    # Check what's running and get recommendations"
    echo "  $0 reset     # Fix port conflicts and reset project cleanly"
    echo "  $0 clean     # Start completely fresh (destructive!)"
}

main() {
    # Check if we're in the right directory
    if [ ! -f "docker-compose.yml" ]; then
        print_error "docker-compose.yml not found!"
        print_info "Please run this script from your project root directory"
        exit 1
    fi
    
    # Parse command line arguments
    local mode="$1"
    
    case "$mode" in
        "status")
            print_separator
            echo -e "${CYAN}       ULog Parser WebApp - System Status${NC}"
            print_separator
            show_system_overview
            show_containers_status
            show_port_analysis
            show_volumes_analysis
            show_networks_analysis
            show_recommendations
            print_separator
            ;;
        "reset")
            reset_project
            ;;
        "clean")
            clean_system
            ;;
        *)
            show_usage
            exit 1
            ;;
    esac
}

# Execute main function with all arguments
main "$@"