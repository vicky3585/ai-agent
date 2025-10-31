# 🚀 AI Agent Framework - Complete Deployment Guide for Ubuntu

This comprehensive guide will help you transfer and deploy your AI Agent Framework to your Ubuntu machine (12GB GPU, i7 processor, 32GB RAM).

## 📋 Table of Contents

1. [Prerequisites](#prerequisites)
2. [Transfer Methods](#transfer-methods)
3. [System Setup](#system-setup)
4. [Project Installation](#project-installation)
5. [Configuration](#configuration)
6. [Running the Application](#running-the-application)
7. [Troubleshooting](#troubleshooting)
8. [Performance Optimization](#performance-optimization)

---

## 📦 Prerequisites

### On Your Ubuntu Machine

Ensure your Ubuntu machine has the following installed:

#### Required Software
- **Ubuntu 20.04 LTS or later** (22.04 recommended)
- **Python 3.11+** (for local development)
- **Node.js 18+** (for frontend development)
- **Docker 24.0+** (for containerized deployment)
- **Docker Compose 2.0+**
- **Git** (for version control)

#### Optional (for GPU acceleration)
- **NVIDIA Drivers** (if using GPU for inference)
- **NVIDIA Container Toolkit** (for Docker GPU support)

---

## 🔄 Transfer Methods

### Method 1: Git Repository (Recommended)

This is the cleanest and most version-controlled method.

#### Step 1: Initialize Git Repository (if not already done)

On the **current machine** where the project exists:

```bash
cd /home/ubuntu/code_artifacts/ai_agent_framework

# Initialize git if not already initialized
git init

# Add all files
git add .

# Commit the project
git commit -m "Initial commit - AI Agent Framework"
```

#### Step 2: Push to Remote Repository

**Option A: GitHub/GitLab/Bitbucket**

```bash
# Create a new repository on GitHub/GitLab
# Then add it as remote
git remote add origin https://github.com/YOUR_USERNAME/ai-agent-framework.git
git branch -M main
git push -u origin main
```

**Option B: Direct Git Server (if you have SSH access to Ubuntu machine)**

```bash
# On your Ubuntu machine, create a bare repository
ssh user@ubuntu-machine-ip
mkdir -p ~/git/ai-agent-framework.git
cd ~/git/ai-agent-framework.git
git init --bare
exit

# On current machine, push to Ubuntu machine
git remote add ubuntu ssh://user@ubuntu-machine-ip/~/git/ai-agent-framework.git
git push ubuntu main
```

#### Step 3: Clone on Ubuntu Machine

```bash
# On your Ubuntu machine
cd ~
git clone https://github.com/YOUR_USERNAME/ai-agent-framework.git
# OR for direct git server:
# git clone ssh://user@ubuntu-machine-ip/~/git/ai-agent-framework.git

cd ai-agent-framework
```

### Method 2: SCP (Secure Copy)

Transfer the entire project directory using SCP.

#### From Current Machine to Ubuntu Machine:

```bash
# On current machine, compress the project
cd /home/ubuntu/code_artifacts
tar -czf ai_agent_framework.tar.gz ai_agent_framework/ \
    --exclude='ai_agent_framework/backend/venv' \
    --exclude='ai_agent_framework/frontend/node_modules' \
    --exclude='ai_agent_framework/.git' \
    --exclude='ai_agent_framework/**/__pycache__' \
    --exclude='ai_agent_framework/backend/data/*.db' \
    --exclude='ai_agent_framework/.env'

# Or use the helper script:
# ./create_transfer_package.sh

# Transfer to Ubuntu machine
scp ai_agent_framework.tar.gz user@ubuntu-machine-ip:~/

# On Ubuntu machine, extract
ssh user@ubuntu-machine-ip
cd ~
tar -xzf ai_agent_framework.tar.gz
cd ai_agent_framework
```

### Method 3: SFTP (GUI Method)

Use an SFTP client like FileZilla, WinSCP, or Cyberduck.

1. **Connect to your Ubuntu machine** using SFTP
   - Host: `ubuntu-machine-ip`
   - Port: `22`
   - Username: your Ubuntu username
   - Password/Key: your authentication method

2. **Navigate** to `/home/ubuntu/code_artifacts/ai_agent_framework`

3. **Download/Upload** the entire project folder (exclude `venv`, `node_modules`, `__pycache__`)

### Method 4: Cloud Storage (Dropbox, Google Drive, etc.)

1. **Compress the project:**
   ```bash
   cd /home/ubuntu/code_artifacts
   tar -czf ai_agent_framework.tar.gz ai_agent_framework/ \
       --exclude='ai_agent_framework/backend/venv' \
       --exclude='ai_agent_framework/frontend/node_modules'
   ```

2. **Upload** `ai_agent_framework.tar.gz` to your cloud storage

3. **Download** on Ubuntu machine and extract:
   ```bash
   cd ~
   # Download from cloud storage
   wget "YOUR_CLOUD_STORAGE_LINK" -O ai_agent_framework.tar.gz
   tar -xzf ai_agent_framework.tar.gz
   cd ai_agent_framework
   ```

### Method 5: USB Drive (Physical Access)

If you have physical access to the Ubuntu machine:

1. Copy the project folder to a USB drive
2. Plug the USB drive into the Ubuntu machine
3. Copy from USB to home directory:
   ```bash
   cp -r /media/usb-drive-name/ai_agent_framework ~/
   cd ~/ai_agent_framework
   ```

---

## 🔧 System Setup

Once the project is transferred, set up your Ubuntu environment.

### Step 1: Update System

```bash
sudo apt update && sudo apt upgrade -y
```

### Step 2: Install Python 3.11+

```bash
# Check Python version
python3 --version

# If Python 3.11+ is not installed:
sudo apt install -y software-properties-common
sudo add-apt-repository -y ppa:deadsnakes/ppa
sudo apt update
sudo apt install -y python3.11 python3.11-venv python3.11-dev python3-pip

# Set Python 3.11 as default (optional)
sudo update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.11 1
```

### Step 3: Install Node.js 18+

```bash
# Using NodeSource repository
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt install -y nodejs

# Verify installation
node --version  # Should be v18.x or higher
npm --version
```

### Step 4: Install Docker and Docker Compose

```bash
# Install Docker
sudo apt install -y apt-transport-https ca-certificates curl software-properties-common
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin

# Add your user to docker group (avoid using sudo with docker)
sudo usermod -aG docker $USER
newgrp docker

# Verify installation
docker --version
docker compose version
```

### Step 5: Install Git (if not installed)

```bash
sudo apt install -y git
git config --global user.name "Your Name"
git config --global user.email "your.email@example.com"
```

### Step 6: Install Additional Dependencies

```bash
# Build essentials (for some Python packages)
sudo apt install -y build-essential libssl-dev libffi-dev

# For development
sudo apt install -y curl wget vim nano htop
```

### Step 7: (Optional) GPU Setup for Faster Inference

If you want to use your GPU with Docker:

```bash
# Install NVIDIA Docker runtime
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | sudo tee /etc/apt/sources.list.d/nvidia-docker.list

sudo apt update
sudo apt install -y nvidia-container-toolkit nvidia-docker2
sudo systemctl restart docker

# Test GPU access
docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu22.04 nvidia-smi
```

---

## 📥 Project Installation

### Step 1: Navigate to Project Directory

```bash
cd ~/ai_agent_framework
# Or wherever you extracted/cloned the project
```

### Step 2: Set Up Environment File

```bash
# Copy the example environment file
cp .env.example .env

# Edit the .env file to add your OpenAI API key
nano .env
```

**Important:** Add your OpenAI API key:
```env
OPENAI_API_KEY=sk-your-actual-openai-api-key-here
```

Save and exit (Ctrl+O, Enter, Ctrl+X in nano).

### Step 3: Choose Deployment Method

You have two options:

#### Option A: Docker Deployment (Recommended for Production)

**Advantages:**
- ✅ Isolated environment
- ✅ Easy to manage
- ✅ Consistent across systems
- ✅ No dependency conflicts
- ✅ Easy to scale

```bash
# Build and start containers
docker compose up -d

# View logs
docker compose logs -f

# Check status
docker compose ps
```

**That's it!** Your application is now running:
- Frontend: http://localhost
- Backend: http://localhost:8000
- API Docs: http://localhost:8000/docs

#### Option B: Local Development Setup (Recommended for Development)

**Advantages:**
- ✅ Faster development cycle
- ✅ Direct code editing
- ✅ Better debugging
- ✅ Hot reload support

##### Backend Setup:

```bash
cd backend

# Create Python virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Copy .env file to backend directory
cp ../.env .env

# Start backend server
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Keep this terminal open. The backend is now running on http://localhost:8000

##### Frontend Setup (Open a new terminal):

```bash
cd ~/ai_agent_framework/frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

The frontend is now running on http://localhost:5173

---

## ⚙️ Configuration

### Environment Variables

The `.env` file contains all configuration options:

```env
# OpenAI Configuration
OPENAI_API_KEY=sk-your-key-here          # REQUIRED: Your OpenAI API key
OPENAI_MODEL=gpt-4o-mini                  # Model to use (gpt-4, gpt-4o-mini, gpt-3.5-turbo)
OPENAI_TEMPERATURE=0.7                    # Response creativity (0.0 - 1.0)
OPENAI_MAX_TOKENS=4096                    # Max response length

# Backend Configuration
DATABASE_PATH=data/agent.db               # SQLite database location
LOG_LEVEL=INFO                            # Logging level (DEBUG, INFO, WARNING, ERROR)
HOST=0.0.0.0                              # Server host
PORT=8000                                 # Server port
RELOAD=True                               # Auto-reload on code changes (dev only)

# Tool Settings
ENABLE_FILE_OPERATIONS=True               # Enable file system tools
ENABLE_CODE_EXECUTION=True                # Enable code execution
ENABLE_WEB_SEARCH=True                    # Enable web search

# Security Settings
CODE_EXECUTION_TIMEOUT=30                 # Timeout for code execution (seconds)
```

### Database Configuration

The SQLite database is automatically created at `backend/data/agent.db`. No additional configuration needed.

### Port Configuration

If ports 80 or 8000 are already in use, modify:

**For Docker:**
Edit `docker-compose.yml`:
```yaml
services:
  backend:
    ports:
      - "8001:8000"  # Change 8000 to 8001
  frontend:
    ports:
      - "8080:80"    # Change 80 to 8080
```

**For Local Development:**
Change `PORT=8000` in `.env` to another port.

---

## 🏃 Running the Application

### Docker Deployment

```bash
# Start services
docker compose up -d

# View logs (all services)
docker compose logs -f

# View logs (specific service)
docker compose logs -f backend
docker compose logs -f frontend

# Restart services
docker compose restart

# Stop services
docker compose down

# Stop and remove volumes
docker compose down -v

# Rebuild and restart
docker compose up -d --build
```

### Local Development

**Start Backend:**
```bash
cd ~/ai_agent_framework/backend
source venv/bin/activate
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Start Frontend (new terminal):**
```bash
cd ~/ai_agent_framework/frontend
npm run dev
```

### Using the Startup Scripts

The project includes helper scripts:

```bash
# Production startup (Docker)
./start.sh

# Development startup (Local)
./dev.sh
```

Make them executable if needed:
```bash
chmod +x start.sh dev.sh
```

---

## 🧪 Testing the Deployment

### 1. Health Check

```bash
# Test backend health
curl http://localhost:8000/health

# Should return: {"status":"healthy"}
```

### 2. API Test

```bash
# Test API endpoint
curl -X POST http://localhost:8000/api/chat/ \
  -H "Content-Type: application/json" \
  -d '{
    "conversation_id": null,
    "message": "Hello, AI agent!"
  }'
```

### 3. Frontend Test

Open your browser and navigate to:
- **Docker:** http://localhost
- **Local Dev:** http://localhost:5173

Try chatting with the agent!

### 4. Test Each Tool

**File Operations:**
```
Create a file called test.txt with the content "Hello World!"
```

**Code Execution:**
```
Write Python code to calculate factorial of 5 and execute it
```

**Web Search:**
```
Search for the latest AI news
```

---

## 🐛 Troubleshooting

### Common Issues and Solutions

#### 1. Port Already in Use

**Problem:** `Error: bind: address already in use`

**Solution:**
```bash
# Check what's using the port
sudo lsof -i :8000
sudo lsof -i :80

# Kill the process
sudo kill -9 <PID>

# Or use different ports (see Configuration section)
```

#### 2. Docker Permission Denied

**Problem:** `permission denied while trying to connect to the Docker daemon`

**Solution:**
```bash
# Add user to docker group
sudo usermod -aG docker $USER
newgrp docker

# Or restart your session
```

#### 3. OpenAI API Key Not Found

**Problem:** `OpenAI API key not configured`

**Solution:**
```bash
# Check if .env file exists
cat .env | grep OPENAI_API_KEY

# Ensure the key is properly set (no quotes, no spaces)
OPENAI_API_KEY=sk-your-key-here

# For Docker, rebuild containers
docker compose down
docker compose up -d
```

#### 4. Frontend Can't Connect to Backend

**Problem:** Frontend shows "Connection Error"

**Solution:**
```bash
# Check if backend is running
curl http://localhost:8000/health

# Check Docker networks
docker network ls
docker compose ps

# Check CORS settings in backend/app/core/config.py
# Ensure frontend URL is in CORS_ORIGINS
```

#### 5. Module Not Found Errors

**Problem:** `ModuleNotFoundError: No module named 'X'`

**Solution:**
```bash
# For local development
cd backend
source venv/bin/activate
pip install -r requirements.txt

# For Docker
docker compose down
docker compose up -d --build
```

#### 6. Database Locked

**Problem:** `sqlite3.OperationalError: database is locked`

**Solution:**
```bash
# Stop all services
docker compose down  # or Ctrl+C for local

# Delete database (will be recreated)
rm backend/data/agent.db

# Restart services
```

#### 7. npm Install Failures

**Problem:** `npm ERR! code EACCES`

**Solution:**
```bash
# Clean npm cache
npm cache clean --force

# Remove node_modules and reinstall
cd frontend
rm -rf node_modules package-lock.json
npm install
```

#### 8. Python Version Mismatch

**Problem:** `ERROR: This package requires Python >=3.11`

**Solution:**
```bash
# Check Python version
python3 --version

# Install Python 3.11 (see System Setup section)
# Then recreate virtual environment
cd backend
rm -rf venv
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

#### 9. GPU Not Detected (if using GPU)

**Problem:** GPU not being used by containers

**Solution:**
```bash
# Test GPU access
nvidia-smi

# Install nvidia-docker2 (see GPU Setup section)

# Modify docker-compose.yml to use GPU:
# Add to backend service:
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
```

#### 10. File Permission Issues

**Problem:** `Permission denied` when accessing files

**Solution:**
```bash
# Fix ownership
sudo chown -R $USER:$USER ~/ai_agent_framework

# Fix permissions
chmod +x start.sh dev.sh
chmod -R 755 ~/ai_agent_framework
```

---

## 🚀 Performance Optimization

### For Your Ubuntu Machine (12GB GPU, i7, 32GB RAM)

#### 1. Use GPU Acceleration (Recommended)

Your 12GB GPU can significantly speed up inference. To enable:

**Install NVIDIA Container Toolkit:**
```bash
# (See GPU Setup in System Setup section)
```

**Modify docker-compose.yml:**
```yaml
services:
  backend:
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
```

**For local development:**
Install PyTorch with CUDA support:
```bash
cd backend
source venv/bin/activate
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

#### 2. Optimize OpenAI Settings

In `.env`, adjust for better performance:

```env
# Use faster models for quick responses
OPENAI_MODEL=gpt-4o-mini  # Faster than gpt-4

# Reduce max tokens for faster responses
OPENAI_MAX_TOKENS=2048

# Lower temperature for more focused responses
OPENAI_TEMPERATURE=0.5
```

#### 3. Database Optimization

For better database performance:

```bash
# In backend/app/core/config.py, you can switch to PostgreSQL for production
# But SQLite is fine for development and moderate use
```

#### 4. Increase Worker Processes

For production with Docker:

Edit `backend/Dockerfile` to add:
```dockerfile
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

#### 5. Enable Response Caching

Implement caching for repeated queries to save API calls and improve response time.

#### 6. Monitor Resource Usage

```bash
# Monitor Docker containers
docker stats

# Monitor system resources
htop

# Monitor GPU usage (if using GPU)
watch -n 1 nvidia-smi
```

---

## 📚 Additional Resources

### Documentation Files
- `README.md` - Main project documentation
- `ARCHITECTURE.md` - System architecture and design
- `QUICKSTART.md` - Quick start guide
- `DEPLOYMENT_GUIDE.md` - This file

### Useful Commands

```bash
# View API documentation
# Open browser to: http://localhost:8000/docs

# Check logs
tail -f backend/logs/agent.log

# Database inspection
sqlite3 backend/data/agent.db
# > .tables
# > .schema conversations
# > SELECT * FROM conversations;

# Docker debugging
docker compose exec backend bash
docker compose exec frontend sh
```

### External Links
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [React Documentation](https://react.dev/)
- [OpenAI API Reference](https://platform.openai.com/docs/api-reference)
- [Docker Documentation](https://docs.docker.com/)
- [Uvicorn Documentation](https://www.uvicorn.org/)

---

## 🎯 Quick Reference

### Start Application
```bash
docker compose up -d
```

### Stop Application
```bash
docker compose down
```

### View Logs
```bash
docker compose logs -f
```

### Restart After Changes
```bash
docker compose restart
```

### Rebuild Containers
```bash
docker compose up -d --build
```

### Access URLs
- Frontend: http://localhost (Docker) or http://localhost:5173 (Dev)
- Backend: http://localhost:8000
- API Docs: http://localhost:8000/docs

---

## ✅ Deployment Checklist

Use this checklist to ensure everything is set up correctly:

- [ ] Ubuntu system updated (`sudo apt update && sudo apt upgrade`)
- [ ] Python 3.11+ installed and verified
- [ ] Node.js 18+ installed and verified
- [ ] Docker and Docker Compose installed
- [ ] Git installed and configured
- [ ] Project transferred to Ubuntu machine
- [ ] `.env` file created from `.env.example`
- [ ] OpenAI API key added to `.env` file
- [ ] Startup scripts made executable (`chmod +x start.sh dev.sh`)
- [ ] Docker containers built successfully
- [ ] Backend health check passes (`curl http://localhost:8000/health`)
- [ ] Frontend accessible in browser
- [ ] Test chat conversation successful
- [ ] All three tools (file ops, code exec, web search) tested
- [ ] (Optional) GPU setup completed for acceleration
- [ ] Logs directory writable and logging working
- [ ] Database created and writable

---

## 🎉 Success!

If you've followed this guide, your AI Agent Framework should now be running on your Ubuntu machine!

**Next Steps:**
1. Start building custom tools (see `ARCHITECTURE.md`)
2. Customize the UI (see `frontend/src/`)
3. Add authentication for production use
4. Set up monitoring and logging
5. Configure backups for your database
6. Consider SSL/HTTPS for production deployment

**Need Help?**
- Check the Troubleshooting section above
- Review the logs: `docker compose logs -f`
- Inspect the code in the project directories
- Test individual components separately

Happy building! 🚀
