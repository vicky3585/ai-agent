#!/bin/bash

##############################################################################
# AI Agent Framework - Ubuntu Automated Setup Script
# 
# This script automates the installation and setup of the AI Agent Framework
# on Ubuntu 20.04+ systems.
#
# Usage: ./ubuntu_setup.sh [options]
# Options:
#   --skip-system-deps    Skip system dependency installation
#   --skip-docker         Skip Docker installation
#   --skip-nodejs         Skip Node.js installation
#   --dev-mode            Set up for development (not Docker)
#   --api-key KEY         Set OpenAI API key non-interactively
#   --help                Show this help message
##############################################################################

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration flags
SKIP_SYSTEM_DEPS=false
SKIP_DOCKER=false
SKIP_NODEJS=false
DEV_MODE=false
OPENAI_API_KEY=""

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --skip-system-deps)
            SKIP_SYSTEM_DEPS=true
            shift
            ;;
        --skip-docker)
            SKIP_DOCKER=true
            shift
            ;;
        --skip-nodejs)
            SKIP_NODEJS=true
            shift
            ;;
        --dev-mode)
            DEV_MODE=true
            shift
            ;;
        --api-key)
            OPENAI_API_KEY="$2"
            shift 2
            ;;
        --help)
            head -n 20 "$0" | grep "^#" | sed 's/^# //'
            exit 0
            ;;
        *)
            echo -e "${RED}Unknown option: $1${NC}"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

# Functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_root() {
    if [ "$EUID" -eq 0 ]; then 
        log_error "Please do not run this script as root or with sudo"
        log_info "The script will prompt for sudo when needed"
        exit 1
    fi
}

check_ubuntu() {
    if [ ! -f /etc/os-release ]; then
        log_error "Cannot detect OS. This script is designed for Ubuntu."
        exit 1
    fi
    
    . /etc/os-release
    if [ "$ID" != "ubuntu" ]; then
        log_warning "This script is designed for Ubuntu. You're running: $ID"
        read -p "Continue anyway? (y/N) " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
    
    log_success "OS Check passed: Ubuntu $VERSION_ID"
}

check_internet() {
    log_info "Checking internet connectivity..."
    if ! ping -c 1 google.com &> /dev/null; then
        log_error "No internet connection detected. Please check your network."
        exit 1
    fi
    log_success "Internet connectivity confirmed"
}

print_header() {
    echo ""
    echo "╔════════════════════════════════════════════════════════════╗"
    echo "║                                                            ║"
    echo "║        AI Agent Framework - Ubuntu Setup Script          ║"
    echo "║                                                            ║"
    echo "╚════════════════════════════════════════════════════════════╝"
    echo ""
}

update_system() {
    if [ "$SKIP_SYSTEM_DEPS" = true ]; then
        log_info "Skipping system update (--skip-system-deps)"
        return
    fi
    
    log_info "Updating system packages..."
    sudo apt update && sudo apt upgrade -y
    log_success "System updated successfully"
}

install_system_dependencies() {
    if [ "$SKIP_SYSTEM_DEPS" = true ]; then
        log_info "Skipping system dependencies (--skip-system-deps)"
        return
    fi
    
    log_info "Installing system dependencies..."
    sudo apt install -y \
        build-essential \
        libssl-dev \
        libffi-dev \
        python3-dev \
        curl \
        wget \
        git \
        vim \
        nano \
        htop \
        software-properties-common \
        apt-transport-https \
        ca-certificates \
        gnupg \
        lsb-release
    log_success "System dependencies installed"
}

install_python() {
    if [ "$SKIP_SYSTEM_DEPS" = true ]; then
        log_info "Skipping Python installation (--skip-system-deps)"
        return
    fi
    
    log_info "Checking Python version..."
    
    # Check if Python 3.11+ is already installed
    if command -v python3.11 &> /dev/null; then
        PYTHON_VERSION=$(python3.11 --version | cut -d' ' -f2)
        log_success "Python 3.11 already installed: $PYTHON_VERSION"
        return
    fi
    
    log_info "Installing Python 3.11..."
    sudo add-apt-repository -y ppa:deadsnakes/ppa
    sudo apt update
    sudo apt install -y python3.11 python3.11-venv python3.11-dev python3-pip
    
    log_success "Python 3.11 installed successfully"
}

install_nodejs() {
    if [ "$SKIP_NODEJS" = true ]; then
        log_info "Skipping Node.js installation (--skip-nodejs)"
        return
    fi
    
    log_info "Checking Node.js version..."
    
    # Check if Node.js 18+ is already installed
    if command -v node &> /dev/null; then
        NODE_VERSION=$(node --version | cut -d'v' -f2 | cut -d'.' -f1)
        if [ "$NODE_VERSION" -ge 18 ]; then
            log_success "Node.js $(node --version) already installed"
            return
        fi
    fi
    
    log_info "Installing Node.js 18..."
    curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
    sudo apt install -y nodejs
    
    log_success "Node.js $(node --version) installed successfully"
}

install_docker() {
    if [ "$SKIP_DOCKER" = true ]; then
        log_info "Skipping Docker installation (--skip-docker)"
        return
    fi
    
    log_info "Checking Docker installation..."
    
    if command -v docker &> /dev/null; then
        log_success "Docker already installed: $(docker --version)"
        
        # Check if user is in docker group
        if groups $USER | grep &>/dev/null '\bdocker\b'; then
            log_success "User already in docker group"
        else
            log_info "Adding user to docker group..."
            sudo usermod -aG docker $USER
            log_warning "You'll need to log out and back in for docker group changes to take effect"
        fi
        return
    fi
    
    log_info "Installing Docker..."
    
    # Remove old versions
    sudo apt remove -y docker docker-engine docker.io containerd runc 2>/dev/null || true
    
    # Set up Docker repository
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
    
    # Install Docker
    sudo apt update
    sudo apt install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
    
    # Add user to docker group
    sudo usermod -aG docker $USER
    
    # Start and enable Docker
    sudo systemctl start docker
    sudo systemctl enable docker
    
    log_success "Docker installed successfully: $(docker --version)"
    log_warning "You'll need to log out and back in for docker group changes to take effect"
}

setup_project() {
    log_info "Setting up project..."
    
    # Check if we're in the project directory
    if [ ! -f "README.md" ] || [ ! -d "backend" ] || [ ! -d "frontend" ]; then
        log_error "Not in the AI Agent Framework directory"
        log_error "Please run this script from the project root directory"
        exit 1
    fi
    
    log_success "Project directory confirmed"
}

setup_environment_file() {
    log_info "Setting up environment file..."
    
    if [ -f ".env" ]; then
        log_warning ".env file already exists"
        read -p "Do you want to overwrite it? (y/N) " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            log_info "Keeping existing .env file"
            return
        fi
    fi
    
    # Copy example file
    cp .env.example .env
    log_success ".env file created from .env.example"
    
    # Get OpenAI API key
    if [ -z "$OPENAI_API_KEY" ]; then
        echo ""
        echo "════════════════════════════════════════════════════════════"
        echo "OpenAI API Key Configuration"
        echo "════════════════════════════════════════════════════════════"
        echo ""
        echo "You need an OpenAI API key to use this application."
        echo "Get your API key from: https://platform.openai.com/api-keys"
        echo ""
        read -p "Enter your OpenAI API key (or press Enter to skip): " OPENAI_API_KEY
        echo ""
    fi
    
    if [ -n "$OPENAI_API_KEY" ]; then
        # Update .env file with API key
        if [[ "$OSTYPE" == "darwin"* ]]; then
            # macOS
            sed -i '' "s/OPENAI_API_KEY=your_openai_api_key_here/OPENAI_API_KEY=$OPENAI_API_KEY/" .env
        else
            # Linux
            sed -i "s/OPENAI_API_KEY=your_openai_api_key_here/OPENAI_API_KEY=$OPENAI_API_KEY/" .env
        fi
        log_success "OpenAI API key configured in .env file"
    else
        log_warning "OpenAI API key not provided. You'll need to add it manually to .env file"
    fi
}

setup_backend_dev() {
    log_info "Setting up backend for development..."
    
    cd backend
    
    # Create virtual environment if it doesn't exist
    if [ ! -d "venv" ]; then
        log_info "Creating Python virtual environment..."
        python3.11 -m venv venv
        log_success "Virtual environment created"
    else
        log_info "Virtual environment already exists"
    fi
    
    # Activate virtual environment and install dependencies
    log_info "Installing Python dependencies..."
    source venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt
    deactivate
    
    log_success "Backend dependencies installed"
    cd ..
}

setup_frontend_dev() {
    log_info "Setting up frontend for development..."
    
    cd frontend
    
    # Install npm dependencies
    log_info "Installing npm dependencies..."
    npm install
    
    log_success "Frontend dependencies installed"
    cd ..
}

setup_docker() {
    log_info "Setting up Docker containers..."
    
    # Check if Docker is available
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed or not in PATH"
        log_info "Please install Docker first or run with --skip-docker to set up dev mode"
        exit 1
    fi
    
    # Build and start containers
    log_info "Building Docker images (this may take a few minutes)..."
    docker compose build
    
    log_success "Docker images built successfully"
}

create_directories() {
    log_info "Creating necessary directories..."
    
    # Create backend directories
    mkdir -p backend/data
    mkdir -p backend/logs
    
    # Create sandbox directories for tools
    mkdir -p /tmp/agent_files
    mkdir -p /tmp/agent_sandbox
    
    log_success "Directories created"
}

make_scripts_executable() {
    log_info "Making scripts executable..."
    
    chmod +x start.sh dev.sh ubuntu_setup.sh 2>/dev/null || true
    
    log_success "Scripts are now executable"
}

run_health_check() {
    log_info "Running health checks..."
    
    # Check Python
    if command -v python3.11 &> /dev/null; then
        log_success "✓ Python 3.11: $(python3.11 --version)"
    else
        log_warning "✗ Python 3.11 not found"
    fi
    
    # Check Node.js
    if command -v node &> /dev/null; then
        log_success "✓ Node.js: $(node --version)"
    else
        log_warning "✗ Node.js not found"
    fi
    
    # Check npm
    if command -v npm &> /dev/null; then
        log_success "✓ npm: $(npm --version)"
    else
        log_warning "✗ npm not found"
    fi
    
    # Check Docker
    if command -v docker &> /dev/null; then
        log_success "✓ Docker: $(docker --version)"
    else
        log_warning "✗ Docker not found"
    fi
    
    # Check Docker Compose
    if docker compose version &> /dev/null; then
        log_success "✓ Docker Compose: $(docker compose version)"
    else
        log_warning "✗ Docker Compose not found"
    fi
    
    # Check Git
    if command -v git &> /dev/null; then
        log_success "✓ Git: $(git --version)"
    else
        log_warning "✗ Git not found"
    fi
    
    # Check .env file
    if [ -f ".env" ] && grep -q "sk-" .env 2>/dev/null; then
        log_success "✓ OpenAI API key configured in .env"
    else
        log_warning "✗ OpenAI API key not configured in .env"
    fi
}

print_next_steps() {
    echo ""
    echo "╔════════════════════════════════════════════════════════════╗"
    echo "║                                                            ║"
    echo "║                    Setup Complete! 🎉                     ║"
    echo "║                                                            ║"
    echo "╚════════════════════════════════════════════════════════════╝"
    echo ""
    
    if [ "$DEV_MODE" = true ]; then
        echo -e "${GREEN}Development Mode Setup Complete${NC}"
        echo ""
        echo "To start the application in development mode:"
        echo ""
        echo "  Terminal 1 (Backend):"
        echo "  $ cd backend"
        echo "  $ source venv/bin/activate"
        echo "  $ python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
        echo ""
        echo "  Terminal 2 (Frontend):"
        echo "  $ cd frontend"
        echo "  $ npm run dev"
        echo ""
        echo "Or use the helper script:"
        echo "  $ ./dev.sh"
        echo ""
        echo "Access the application:"
        echo "  • Frontend: http://localhost:5173"
        echo "  • Backend:  http://localhost:8000"
        echo "  • API Docs: http://localhost:8000/docs"
    else
        echo -e "${GREEN}Docker Setup Complete${NC}"
        echo ""
        echo "To start the application:"
        echo ""
        echo "  $ docker compose up -d"
        echo ""
        echo "Or use the helper script:"
        echo "  $ ./start.sh"
        echo ""
        echo "Access the application:"
        echo "  • Frontend: http://localhost"
        echo "  • Backend:  http://localhost:8000"
        echo "  • API Docs: http://localhost:8000/docs"
        echo ""
        echo "Useful Docker commands:"
        echo "  $ docker compose logs -f       # View logs"
        echo "  $ docker compose ps            # Check status"
        echo "  $ docker compose down          # Stop services"
        echo "  $ docker compose restart       # Restart services"
    fi
    
    echo ""
    echo "════════════════════════════════════════════════════════════"
    echo ""
    
    # Check if API key is set
    if [ ! -f ".env" ] || ! grep -q "sk-" .env 2>/dev/null; then
        log_warning "Don't forget to add your OpenAI API key to .env file!"
        echo ""
        echo "  1. Open .env file: nano .env"
        echo "  2. Set OPENAI_API_KEY=sk-your-key-here"
        echo "  3. Save and restart the application"
        echo ""
    fi
    
    # Check if user needs to re-login for docker group
    if groups $USER | grep -q '\bdocker\b'; then
        :  # User already in docker group
    else
        log_warning "You need to log out and back in for docker group changes to take effect"
        echo "  Or run: newgrp docker"
        echo ""
    fi
    
    echo "For more information, see:"
    echo "  • README.md - Main documentation"
    echo "  • DEPLOYMENT_GUIDE.md - Detailed deployment guide"
    echo "  • QUICKSTART.md - Quick start guide"
    echo "  • ARCHITECTURE.md - System architecture"
    echo ""
    echo "Happy building! 🚀"
    echo ""
}

# Main execution
main() {
    print_header
    
    log_info "Starting AI Agent Framework setup..."
    echo ""
    
    # Pre-flight checks
    check_root
    check_ubuntu
    check_internet
    
    # System setup
    update_system
    install_system_dependencies
    install_python
    
    if [ "$DEV_MODE" = true ]; then
        install_nodejs
    else
        install_docker
    fi
    
    # Project setup
    setup_project
    create_directories
    setup_environment_file
    make_scripts_executable
    
    if [ "$DEV_MODE" = true ]; then
        install_nodejs  # Ensure Node.js is installed for dev mode
        setup_backend_dev
        setup_frontend_dev
    else
        setup_docker
    fi
    
    # Final checks
    echo ""
    run_health_check
    
    # Show next steps
    print_next_steps
}

# Run main function
main

