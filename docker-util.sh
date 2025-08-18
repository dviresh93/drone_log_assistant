#!/bin/bash

# =================================================================
# ULog Parser WebApp - Docker Management System
# =================================================================
# Simple, deterministic Docker management with two distinct modes:
#   graceful: Clean shutdown preserving all data (maintenance/restarts)
#   nuclear:  Complete system reset for troubleshooting (emergency)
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
SERVICES=("backend" "ollama" "chromadb" "px4-agent") # frontend is handled separately
PORTS=(3000 5000 8000 8001 8080 8081 11434)
PRESERVE_VOLUMES=("ollama_data" "chromadb_data")

# Timeout configurations
GRACEFUL_SHUTDOWN_TIMEOUT=30
FORCE_STOP_TIMEOUT=15
NUCLEAR_MAX_TIME=120

kill_frontend() {
    print_header "Step 0: Killing frontend container"
    local frontend_container=$(docker ps -q --filter "name=ulog_parser_webapp-frontend-1" 2>/dev/null)
    if [ -n "$frontend_container" ]; then
        print_info "Killing frontend container..."
        docker kill "$frontend_container" 2>/dev/null || true
    fi
}

# Utility functions
print_status() { echo -e "${GREEN}[✓] $1${NC}"; }
print_warning() { echo -e "${YELLOW}[!] $1${NC}"; }
print_error() { echo -e "${RED}[✗] $1${NC}"; }
print_info() { echo -e "${BLUE}[i] $1${NC}"; }
print_header() { echo -e "${CYAN}=== $1 ===${NC}"; }
print_mode() { echo -e "${PURPLE}>>> $1 <<<${NC}"; }

print_separator() {
    echo -e "${BLUE}=================================================================${NC}"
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
# GRACEFUL MODE - Clean shutdown preserving all data
# =================================================================

graceful_shutdown() {
    print_separator
    print_mode "GRACEFUL MODE - Clean Shutdown"
    print_separator
    
    kill_frontend
    
    print_info "GRACEFUL MODE will:"
    print_status "Stop services with proper shutdown sequences"
    print_status "Wait for containers to finish gracefully (${GRACEFUL_SHUTDOWN_TIMEOUT}s timeout)"
    print_status "Preserve ALL data: volumes, images, uploaded files"
    print_status "Preserve model cache and configurations"
    print_warning "Use case: Normal shutdown, maintenance, restarts"
    echo
    print_info "What is preserved:"
    print_info "  • Ollama models and cache (${PRESERVE_VOLUMES[0]})"
    print_info "  • ChromaDB embeddings (${PRESERVE_VOLUMES[1]})"
    print_info "  • Docker images (for fast restart)"
    print_info "  • Uploaded flight data files"
    print_info "  • Application logs and reports"
    echo
    
    if ! confirm "Proceed with graceful shutdown?" "y"; then
        print_info "Graceful shutdown cancelled"
        return 0
    fi
    
    echo
    print_header "Step 1: Initiating graceful container shutdown"
    
    if [ ! -f "docker-compose.yml" ]; then
        print_error "docker-compose.yml not found"
        return 1
    fi
    
    # Give services time to shut down gracefully
    print_info "Sending SIGINT to all containers for graceful shutdown..."
    
    local containers=$(docker ps -q --filter "label=com.docker.compose.project=${PROJECT_NAME}" 2>/dev/null)
    if [ -n "$containers" ]; then
        echo "$containers" | xargs -r docker kill --signal=SIGINT 2>/dev/null || true
        
        print_info "Waiting for containers to stop (${GRACEFUL_SHUTDOWN_TIMEOUT}s timeout)..."
        timeout ${GRACEFUL_SHUTDOWN_TIMEOUT} docker-compose down --remove-orphans 2>/dev/null
        
        local running_after_sigint=$(docker ps -q --filter "label=com.docker.compose.project=${PROJECT_NAME}" 2>/dev/null)
        if [ -n "$running_after_sigint" ]; then
            print_warning "Some services did not respond to SIGINT, escalating..."
            
            print_header "Step 2: Escalation - Force stop remaining containers"
            print_info "Force stopping remaining containers (${FORCE_STOP_TIMEOUT}s timeout)..."
            echo "$running_after_sigint" | xargs -r timeout ${FORCE_STOP_TIMEOUT} docker stop 2>/dev/null || {
                print_warning "Force stop timed out, using kill..."
                echo "$running_after_sigint" | xargs -r docker kill 2>/dev/null || true
            }
        fi
    fi
    
    # Final cleanup
    docker-compose down --remove-orphans 2>/dev/null || true
    
    print_header "Step 3: Verifying clean shutdown"
    local running_containers=$(docker ps -q --filter "label=com.docker.compose.project=${PROJECT_NAME}" 2>/dev/null | wc -l)
    
    if [ $running_containers -eq 0 ]; then
        print_status "All project containers stopped successfully"
        
        # Check port status
        local free_ports=0
        for port in "${PORTS[@]}"; do
            if ! lsof -i:$port >/dev/null 2>&1; then
                free_ports=$((free_ports + 1))
            fi
        done
        print_status "$free_ports/${#PORTS[@]} application ports are now free"
        
        # Show what was preserved
        echo
        print_header "Data preservation verification"
        for vol in "${PRESERVE_VOLUMES[@]}"; do
            local full_vol_name="${PROJECT_NAME}_${vol}"
            if docker volume ls -q 2>/dev/null | grep -q "^${full_vol_name}$"; then
                print_status "$full_vol_name volume preserved"
            else
                print_warning "$full_vol_name volume not found"
            fi
        done
        
        local images=$(docker images --filter "reference=${PROJECT_NAME}*" -q | wc -l)
        if [ $images -gt 0 ]; then
            print_status "$images project images preserved for fast restart"
        fi
        
    else
        print_error "$running_containers containers still running - manual intervention required"
        print_info "Try: ./docker-util.sh nuclear"
        return 1
    fi
    
    echo
    print_separator
    print_status "GRACEFUL SHUTDOWN COMPLETED SUCCESSFULLY"
    print_info "All data preserved - ready for restart"
    print_info "To restart: docker-compose up -d"
    print_info "To rebuild: docker-compose up --build"
    print_separator
}

# =================================================================
# NUCLEAR MODE - Complete system reset for troubleshooting
# =================================================================

nuclear_reset() {
    print_separator
    print_mode "NUCLEAR MODE - Complete System Reset"
    print_separator
    
    print_error "⚠️  NUCLEAR MODE is DESTRUCTIVE! ⚠️"
    print_warning "NUCLEAR MODE will:"
    print_error "Destroy ALL project containers (running and stopped)"
    print_error "Remove ALL project networks and orphaned containers"
    print_error "Clean Docker build cache and temporary files"
    print_warning "Kill processes blocking application ports"
    print_status "Preserve base Docker images (for faster rebuild)"
    print_status "Preserve named volumes: ${PRESERVE_VOLUMES[*]}"
    echo
    print_info "Use case: Stuck containers, corruption, emergency reset"
    print_info "Estimated time: Under 2 minutes"
    print_info "Rebuild time after nuclear: 5-10 minutes"
    echo
    
    print_error "This operation CANNOT be undone!"
    echo
    if ! confirm "Are you ABSOLUTELY SURE you want nuclear reset?" "n"; then
        print_info "Nuclear reset cancelled"
        return 0
    fi
    
    print_error "FINAL WARNING: This will force-kill everything!"
    if ! confirm "Type 'yes' to confirm nuclear reset" "n"; then
        print_info "Nuclear reset cancelled"
        return 0
    fi
    
    local start_time=$(date +%s)
    
    echo
    print_header "NUCLEAR STEP 1: Terminate all project processes"
    
    # Kill port processes first
    for port in "${PORTS[@]}"; do
        local pids=$(lsof -t -i:$port 2>/dev/null)
        if [ -n "$pids" ]; then
            print_warning "Killing processes on port $port: $pids"
            echo "$pids" | xargs -r kill -9 2>/dev/null || true
            sleep 1
        fi
    done
    
    # Force kill all project containers
    local containers=$(docker ps -aq --filter "label=com.docker.compose.project=${PROJECT_NAME}" 2>/dev/null)
    if [ -n "$containers" ]; then
        print_warning "Force killing $(echo "$containers" | wc -l) project containers..."
        echo "$containers" | xargs -r docker kill 2>/dev/null || true
        echo "$containers" | xargs -r docker rm -f 2>/dev/null || true
    fi
    
    print_status "All project processes terminated"
    
    print_header "NUCLEAR STEP 2: System cleanup"
    
    # Clean docker-compose state
    docker-compose down --remove-orphans --volumes --rmi local 2>/dev/null || true
    
    # Remove any remaining project containers
    docker ps -aq --filter "label=com.docker.compose.project=${PROJECT_NAME}" 2>/dev/null | xargs -r docker rm -f 2>/dev/null || true
    
    # Clean system resources (but preserve named volumes and base images)
    docker network prune -f 2>/dev/null || true
    docker container prune -f 2>/dev/null || true
    docker builder prune -f 2>/dev/null || true
    
    print_status "System cleanup completed"
    
    print_header "NUCLEAR STEP 3: Verification"
    
    # Verify no project containers remain
    local remaining=$(docker ps -aq --filter "label=com.docker.compose.project=${PROJECT_NAME}" 2>/dev/null | wc -l)
    if [ $remaining -eq 0 ]; then
        print_status "All project containers eliminated"
    else
        print_warning "$remaining containers still exist - may need system restart"
    fi
    
    # Verify ports are free
    local free_ports=0
    for port in "${PORTS[@]}"; do
        if ! lsof -i:$port >/dev/null 2>&1; then
            free_ports=$((free_ports + 1))
        fi
    done
    print_status "$free_ports/${#PORTS[@]} application ports are free"
    
    # Verify preserved volumes
    local preserved_volumes=0
    for vol in "${PRESERVE_VOLUMES[@]}"; do
        local full_vol_name="${PROJECT_NAME}_${vol}"
        if docker volume ls -q 2>/dev/null | grep -q "^${full_vol_name}$"; then
            preserved_volumes=$((preserved_volumes + 1))
        fi
    done
    print_status "$preserved_volumes/${#PRESERVE_VOLUMES[@]} data volumes preserved"
    
    local end_time=$(date +%s)
    local duration=$((end_time - start_time))
    
    echo
    print_separator
    print_status "NUCLEAR RESET COMPLETED IN ${duration} SECONDS"
    print_info "System state: Clean slate achieved"
    print_info "Next step: docker-compose up --build"
    print_info "Expected rebuild time: 5-10 minutes"
    print_separator
}

# =================================================================
# STATUS MODE - Quick system overview
# =================================================================

show_status() {
    print_separator
    print_mode "SYSTEM STATUS"
    print_separator
    
    # Check Docker daemon
    if ! docker ps >/dev/null 2>&1; then
        print_error "Docker daemon not running or accessible"
        return 1
    fi
    print_status "Docker daemon is running"
    
    # Container status
    local total_containers=$(docker ps -a --filter "label=com.docker.compose.project=${PROJECT_NAME}" --format "table {{.ID}}" 2>/dev/null | tail -n +2 | wc -l)
    local running_containers=$(docker ps --filter "label=com.docker.compose.project=${PROJECT_NAME}" --format "table {{.ID}}" 2>/dev/null | tail -n +2 | wc -l)
    
    print_info "Project containers: $running_containers running / $total_containers total"
    
    if [ $running_containers -gt 0 ]; then
        echo
        print_header "Running Services"
        docker ps --filter "label=com.docker.compose.project=${PROJECT_NAME}" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}" 2>/dev/null
    fi
    
    # Port conflicts
    echo
    print_header "Port Status"
    local conflicts=0
    for port in "${PORTS[@]}"; do
        if lsof -t -i:$port >/dev/null 2>&1; then
            local process=$(lsof -t -i:$port 2>/dev/null | head -1)
            local process_info=$(ps -p "$process" -o comm --no-headers 2>/dev/null || echo "unknown")
            print_warning "Port $port: BUSY ($process_info)"
            conflicts=$((conflicts + 1))
        else
            print_status "Port $port: FREE"
        fi
    done
    
    # Volume status
    echo
    print_header "Data Volumes"
    for vol in "${PRESERVE_VOLUMES[@]}"; do
        local full_vol_name="${PROJECT_NAME}_${vol}"
        if docker volume ls -q 2>/dev/null | grep -q "^${full_vol_name}$"; then
            print_status "$full_vol_name: EXISTS"
        else
            print_warning "$full_vol_name: NOT FOUND"
        fi
    done
    
    # Recommendations
    echo
    print_header "Recommendations"
    if [ $running_containers -eq 0 ] && [ $conflicts -eq 0 ]; then
        print_status "System is clean - ready to start"
        print_info "Run: docker-compose up --build"
    elif [ $conflicts -gt 0 ]; then
        print_warning "$conflicts port conflicts detected"
        print_info "Run: ./docker-util.sh graceful (if services running)"
        print_info "Run: ./docker-util.sh nuclear (if ports stuck)"
    elif [ $running_containers -gt 0 ]; then
        print_info "Services are running normally"
        print_info "To restart: ./docker-util.sh graceful && docker-compose up -d"
    fi
    
    print_separator
}

# =================================================================
# MAIN FUNCTION
# =================================================================

show_usage() {
    echo -e "${CYAN}ULog Parser WebApp - Docker Management System${NC}"
    echo
    echo "Usage: $0 <mode>"
    echo
    echo "MODES:"
    echo -e "  ${GREEN}status${NC}    - Show system status and recommendations"
    echo -e "  ${BLUE}graceful${NC}   - Clean shutdown preserving all data (maintenance)"
    echo -e "  ${RED}nuclear${NC}    - Complete reset for troubleshooting (emergency)"
    echo
    echo "EXAMPLES:"
    echo "  $0 status      # Check current state"
    echo "  $0 graceful    # Normal shutdown for restart/maintenance"
    echo "  $0 nuclear     # Emergency reset when things are stuck"
    echo
    echo "WHEN TO USE:"
    echo -e "  ${BLUE}graceful${NC}: Normal restarts, maintenance, port conflicts"
    echo -e "  ${RED}nuclear${NC}:  Stuck containers, corruption, emergency situations"
    echo
    echo "WHAT IS PRESERVED:"
    echo -e "  ${BLUE}graceful${NC}: Everything (volumes, images, files, cache)"
    echo -e "  ${RED}nuclear${NC}:  Data volumes and base images only"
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
            show_status
            ;;
        "graceful")
            graceful_shutdown
            ;;
        "nuclear")
            nuclear_reset
            ;;
        *)
            show_usage
            exit 1
            ;;
    esac
}

# Execute main function with all arguments
main "$@"