#!/bin/bash
# AWS EC2 Reset and File Transfer Script
# This script runs on your local machine to:
# 1. Connect to your EC2 instance
# 2. Stop all services
# 3. Reset the instance to a clean state
# 4. Transfer files from your local machine to the EC2 instance
# 5. Start Docker services on port 3000

# Configuration (EDIT THESE VALUES)
EC2_USER="ec2-user"
EC2_HOST="ec2-3-92-184-184.compute-1.amazonaws.com"
EC2_IP="3.92.184.184"  # Added EC2 IP for access information
EC2_KEY="/home/viresh/Documents/repo/vdapps.pem"
LOCAL_FILES_PATH="/home/viresh/Documents/repo/ulog_parser_webapp/"
REMOTE_DESTINATION_PATH="/home/ec2-user/repo"

# Optional: Specific services to stop (add or remove as needed)
SERVICES_TO_STOP=("docker" "httpd" "nginx" "mysql" "postgresql")

# Shell colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to display progress messages
progress() {
  echo -e "${BLUE}[INFO]${NC} $1"
}

# Function to display success messages
success() {
  echo -e "${GREEN}[SUCCESS]${NC} $1"
}

# Function to display warning messages
warning() {
  echo -e "${YELLOW}[WARNING]${NC} $1"
}

# Function to display error messages
error() {
  echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if SSH connection is working
check_ssh_connection() {
  progress "Testing SSH connection to $EC2_USER@$EC2_HOST..."
  if ssh -i "$EC2_KEY" -o ConnectTimeout=10 -o BatchMode=yes -o StrictHostKeyChecking=accept-new $EC2_USER@$EC2_HOST 'echo "SSH connection successful"' &> /dev/null; then
    success "SSH connection successful."
    return 0
  else
    error "Cannot connect to EC2 instance. Please check your SSH key and instance details."
    return 1
  fi
}

# Function to stop services on the remote instance
stop_services() {
  progress "Stopping services on the remote instance..."
  
  # Stop specified services
  for service in "${SERVICES_TO_STOP[@]}"; do
    progress "Stopping $service service (if running)..."
    ssh -i "$EC2_KEY" $EC2_USER@$EC2_HOST "sudo systemctl stop $service 2>/dev/null || echo \"$service not running or not found.\""
  done
  
  # Stop all Docker containers if Docker is installed
  progress "Stopping all Docker containers (if any)..."
  ssh -i "$EC2_KEY" $EC2_USER@$EC2_HOST "command -v docker &>/dev/null && sudo docker ps -q | xargs -r sudo docker stop || echo 'No Docker containers running.'"
  
  success "Services stopped."
}

# Function to create and upload the reset script
create_reset_script() {
  progress "Creating EC2 reset script..."
  
  cat > /tmp/ec2_reset.sh << 'EOL'
#!/bin/bash
# Reset script for EC2 instance
# This will clean up the instance to a near-fresh state

# Exit on first error
set -e

echo "====================================================="
echo "  RESETTING EC2 INSTANCE TO CLEAN STATE"
echo "====================================================="
echo "Starting cleanup process..."

# Function to show disk usage
check_disk_space() {
  echo "Current disk usage:"
  df -h /
}

# Initial disk space check
echo "Initial system state:"
check_disk_space

# Stop all running services
echo "Stopping services..."
if command -v docker &> /dev/null; then
  echo "Stopping Docker services..."
  sudo systemctl stop docker || echo "Failed to stop Docker service."
  sudo docker ps -q | xargs -r sudo docker stop || echo "No Docker containers to stop."
fi

# Clean up user home directories
echo "Cleaning up user home directories..."

# Remove large Git repositories
echo "Removing Git repositories..."
find ~/ -name ".git" -type d -exec du -sh {} \; | sort -hr
find ~/ -name ".git" -type d -exec rm -rf {} \; 2>/dev/null || echo "No Git repositories found or could not remove some."

# Remove repository directory completely
echo "Removing repository directories..."
if [ -d ~/repo ]; then
  rm -rf ~/repo || echo "Failed to remove repo directory."
fi

# Remove node_modules directories (common space wasters)
echo "Removing node_modules directories..."
find ~/ -name "node_modules" -type d -exec rm -rf {} \; 2>/dev/null || echo "No node_modules directories found or could not remove some."

# Remove build and dist directories
echo "Removing build and dist directories..."
find ~/ -name "build" -type d -exec rm -rf {} \; 2>/dev/null || echo "No build directories found."
find ~/ -name "dist" -type d -exec rm -rf {} \; 2>/dev/null || echo "No dist directories found."

# Remove common cache directories
echo "Removing common cache directories..."
find ~/ -name ".cache" -type d -exec rm -rf {} \; 2>/dev/null
find ~/ -name ".npm" -type d -exec rm -rf {} \; 2>/dev/null
find ~/ -name ".yarn" -type d -exec rm -rf {} \; 2>/dev/null
find ~/ -name ".pip" -type d -exec rm -rf {} \; 2>/dev/null
find ~/ -name "__pycache__" -type d -exec rm -rf {} \; 2>/dev/null

# Clean Docker resources (if installed)
if command -v docker &> /dev/null; then
  echo "Cleaning Docker resources..."
  sudo docker system prune -a -f --volumes || echo "Docker cleanup failed."
fi

# Clean package caches
echo "Cleaning package caches..."
if command -v yum &> /dev/null; then
  sudo yum clean all || echo "Failed to clean YUM."
  sudo rm -rf /var/cache/yum || echo "Failed to remove YUM cache directory."
elif command -v dnf &> /dev/null; then
  sudo dnf clean all || echo "Failed to clean DNF."
  sudo rm -rf /var/cache/dnf || echo "Failed to remove DNF cache directory."
elif command -v apt-get &> /dev/null; then
  sudo apt-get clean || echo "Failed to clean APT."
  sudo rm -rf /var/cache/apt || echo "Failed to remove APT cache directory."
fi

# Remove temporary files
echo "Removing temporary files..."
sudo rm -rf /tmp/* || echo "Failed to clean /tmp."
sudo rm -rf /var/tmp/* || echo "Failed to clean /var/tmp."

# Clean log files
echo "Cleaning all log files..."
sudo find /var/log -type f -exec truncate -s 0 {} \; || echo "Failed to truncate logs."

# Clean up systemd journal
echo "Cleaning systemd journal..."
sudo journalctl --rotate
sudo journalctl --vacuum-time=1s || echo "Failed to vacuum journalctl."

# Final disk space check
echo "Cleanup complete. Final system state:"
check_disk_space

echo "====================================================="
echo "EC2 instance reset complete!"
echo "The system has been cleaned and is ready for new files."
echo "====================================================="
EOL

  progress "Uploading reset script to the EC2 instance..."
  scp -i "$EC2_KEY" /tmp/ec2_reset.sh $EC2_USER@$EC2_HOST:/home/$EC2_USER/ec2_reset.sh
  
  progress "Setting execute permissions on reset script..."
  ssh -i "$EC2_KEY" $EC2_USER@$EC2_HOST "chmod +x /home/$EC2_USER/ec2_reset.sh"
  
  success "Reset script created and uploaded."
}

# Function to execute the reset script on the remote instance
execute_reset() {
  progress "Executing reset script on the EC2 instance..."
  ssh -i "$EC2_KEY" $EC2_USER@$EC2_HOST "sudo /home/$EC2_USER/ec2_reset.sh"
  success "EC2 instance has been reset."
}

# Function to prepare the destination directory on the remote instance
prepare_destination() {
  progress "Preparing destination directory on the EC2 instance..."
  ssh -i "$EC2_KEY" $EC2_USER@$EC2_HOST "mkdir -p $REMOTE_DESTINATION_PATH"
  success "Destination directory prepared."
}

# Function to transfer files to the EC2 instance
transfer_files() {
  progress "Transferring files from $LOCAL_FILES_PATH to the EC2 instance at $REMOTE_DESTINATION_PATH..."
  
  # Check if source path exists
  if [ ! -d "$LOCAL_FILES_PATH" ]; then
    error "Local files path does not exist: $LOCAL_FILES_PATH"
    return 1
  fi
  
  # Use rsync for efficient file transfer, excluding .git directory
  if command -v rsync &> /dev/null; then
    rsync -avz --progress --exclude='.git/' -e "ssh -i $EC2_KEY" "$LOCAL_FILES_PATH/" $EC2_USER@$EC2_HOST:"$REMOTE_DESTINATION_PATH/"
  else
    # Fallback to scp if rsync is not available
    warning "rsync not found, falling back to scp (less efficient)"
    # Create a temporary directory without .git
    TMP_DIR=$(mktemp -d)
    cp -r "$LOCAL_FILES_PATH/"* "$TMP_DIR/"
    rm -rf "$TMP_DIR/.git"
    scp -i "$EC2_KEY" -r "$TMP_DIR/"* $EC2_USER@$EC2_HOST:"$REMOTE_DESTINATION_PATH/"
    rm -rf "$TMP_DIR"
  fi
  
  success "Files transferred successfully."
}

# Function to set up the transferred files (e.g., set permissions)
setup_files() {
  progress "Setting up the transferred files on the EC2 instance..."
  
  ssh -i "$EC2_KEY" $EC2_USER@$EC2_HOST "
    # Set proper permissions
    find $REMOTE_DESTINATION_PATH -type f -exec chmod 644 {} \;
    find $REMOTE_DESTINATION_PATH -type d -exec chmod 755 {} \;
    
    # Make any shell scripts executable
    find $REMOTE_DESTINATION_PATH -name '*.sh' -exec chmod +x {} \;
  "
  
  success "Files set up correctly."
}

# Function to start Docker services
start_docker_services() {
  progress "Starting Docker services..."
  
  ssh -i "$EC2_KEY" $EC2_USER@$EC2_HOST "
    # Make sure Docker is running
    sudo systemctl start docker
    
    # Navigate to the application directory and build/start Docker containers
    cd $REMOTE_DESTINATION_PATH
    sudo docker-compose up --build -d
    
    # Check if containers are running
    echo 'Docker containers status:'
    sudo docker ps
  "
  
  success "Docker services started."
}

# Function to verify port 3000 is accessible
check_port_access() {
  progress "Checking if port 3000 is accessible..."
  
  ssh -i "$EC2_KEY" $EC2_USER@$EC2_HOST "
    # Check if port 3000 is listening
    if sudo netstat -tuln | grep ':3000 '; then
      echo 'Port 3000 is active and listening.'
    else
      echo 'Warning: Port 3000 does not appear to be listening. Check your application configuration.'
    fi
    
    # Ensure port 3000 is allowed through the firewall
    if command -v firewall-cmd &> /dev/null; then
      sudo firewall-cmd --add-port=3000/tcp --permanent
      sudo firewall-cmd --reload
    elif command -v ufw &> /dev/null; then
      sudo ufw allow 3000/tcp
    fi
  "
  
  success "Port access check completed."
}

# Main function
main() {
  echo "====================================================="
  echo "  AWS EC2 RESET AND FILE TRANSFER SCRIPT"
  echo "====================================================="
  echo "This script will:"
  echo "1. Connect to your EC2 instance"
  echo "2. Stop all services"
  echo "3. Reset the instance to a clean state"
  echo "4. Transfer files from your local machine to the EC2 instance (excluding .git)"
  echo "5. Start Docker services with docker-compose up --build"
  echo "====================================================="
  echo "EC2 Host: $EC2_HOST"
  echo "EC2 User: $EC2_USER"
  echo "Local Files Path: $LOCAL_FILES_PATH"
  echo "Remote Destination: $REMOTE_DESTINATION_PATH"
  echo "====================================================="
  echo "Press CTRL+C within 5 seconds to abort."
  sleep 5
  
  # Check SSH connection
  check_ssh_connection || exit 1
  
  # Stop services
  stop_services
  
  # Create and upload reset script
  create_reset_script
  
  # Execute reset script
  execute_reset
  
  # Prepare destination directory
  prepare_destination
  
  # Transfer files (excluding .git)
  transfer_files || exit 1
  
  # Set up files
  setup_files
  
  # Start Docker services
  start_docker_services
  
  # Check port access
  check_port_access
  
  success "Process completed successfully!"
  echo "====================================================="
  echo "Your EC2 instance has been reset and the application is running."
  echo "Application Access Information:"
  echo "- Web Application URL: http://$EC2_IP:3000"
  echo "- SSH access: ssh -i $EC2_KEY $EC2_USER@$EC2_HOST"
  echo "- Application directory: $REMOTE_DESTINATION_PATH"
  echo ""
  echo "If you need to restart the application, run:"
  echo "  ssh -i $EC2_KEY $EC2_USER@$EC2_HOST \"cd $REMOTE_DESTINATION_PATH && sudo docker-compose restart\""
  echo "====================================================="
}

# Run the main function
main
