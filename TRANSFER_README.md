# 🚀 Quick Transfer Guide - AI Agent Framework to Ubuntu

This is your quick reference guide for transferring the AI Agent Framework to your Ubuntu machine (12GB GPU, i7, 32GB RAM).

---

## 📦 What You Have

Your AI Agent Framework is **ready for transfer** with:

✅ **Complete source code** (Backend + Frontend)  
✅ **Comprehensive documentation** (4 detailed guides)  
✅ **Automated setup script** (ubuntu_setup.sh)  
✅ **Transfer helper script** (create_transfer_package.sh)  
✅ **Docker configuration** (Production-ready)  
✅ **All dependencies documented**

**Project Size**: ~440KB compressed (without dependencies)

---

## ⚡ Quick Start (3 Steps)

### Step 1: Create Transfer Package

**Easiest method** - Run the helper script:

```bash
cd /home/ubuntu/code_artifacts/ai_agent_framework
./create_transfer_package.sh
```

This creates `ai_agent_framework_transfer.tar.gz` in the parent directory.

### Step 2: Transfer to Ubuntu Machine

Choose your preferred method:

**Via SCP (if you have SSH access):**
```bash
scp ai_agent_framework_transfer.tar.gz user@your-ubuntu-ip:~/
```

**Via Cloud Storage:**
- Upload the .tar.gz file to Dropbox/Google Drive
- Download it on your Ubuntu machine

**Via USB:**
- Copy the .tar.gz file to USB drive
- Transfer to Ubuntu machine

### Step 3: Setup on Ubuntu Machine

```bash
# Extract
tar -xzf ai_agent_framework_transfer.tar.gz
cd ai_agent_framework

# Run automated setup (installs everything)
./ubuntu_setup.sh
```

That's it! The script will:
- Install Python 3.11, Node.js 18, Docker
- Set up the project
- Configure everything
- Guide you through adding your OpenAI API key

---

## 📚 Available Documentation

After transfer, you'll have these comprehensive guides:

| Document | Purpose | When to Use |
|----------|---------|-------------|
| **TRANSFER_README.md** | This file - Quick reference | Start here |
| **DEPLOYMENT_GUIDE.md** | Complete deployment guide (20KB) | Detailed setup instructions |
| **PROJECT_FILES.md** | Full file listing & structure | Understanding the project |
| **README.md** | Main project documentation | Features & API details |
| **QUICKSTART.md** | Quick start guide | After setup is complete |
| **ARCHITECTURE.md** | System architecture | Building custom tools |

---

## 🎯 Transfer Methods Summary

### Method 1: Helper Script (Recommended) ⭐
```bash
./create_transfer_package.sh
scp ai_agent_framework_transfer.tar.gz user@ubuntu-ip:~/
```
**Best for**: Quick and easy transfer

### Method 2: Git (If using GitHub/GitLab) ⭐
```bash
git push origin main
# On Ubuntu: git clone <your-repo-url>
```
**Best for**: Version control and collaboration

### Method 3: SCP (Direct)
```bash
# See DEPLOYMENT_GUIDE.md section "Method 2: SCP"
```
**Best for**: Direct machine-to-machine transfer

### Method 4: Cloud Storage
```bash
# Upload to Dropbox/Drive, download on Ubuntu
```
**Best for**: No direct network access

### Method 5: USB Drive
```bash
# Copy to USB, transfer physically
```
**Best for**: Physical access available

**Detailed instructions for all methods**: See `DEPLOYMENT_GUIDE.md`

---

## 🔧 Setup Options on Ubuntu

After extracting the project on Ubuntu, you have two setup options:

### Option A: Automated Setup (Recommended) ⭐

```bash
./ubuntu_setup.sh
```

**What it does:**
- ✅ Installs all system dependencies
- ✅ Installs Python 3.11, Node.js 18, Docker
- ✅ Sets up the project
- ✅ Configures environment
- ✅ Runs health checks
- ✅ Provides next steps

**Flags available:**
```bash
./ubuntu_setup.sh --help              # Show help
./ubuntu_setup.sh --dev-mode          # Setup for development (no Docker)
./ubuntu_setup.sh --skip-docker       # Skip Docker installation
./ubuntu_setup.sh --api-key sk-...    # Set API key non-interactively
```

### Option B: Manual Setup

Follow the detailed instructions in `DEPLOYMENT_GUIDE.md` sections:
- System Setup (pages 3-5)
- Project Installation (pages 6-8)
- Configuration (pages 9-10)

---

## 🎮 Running the Application

### Docker Mode (Production) ⭐

```bash
# Start
./start.sh
# or
docker compose up -d

# Access at:
# Frontend: http://localhost
# Backend: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

### Development Mode

```bash
# Start
./dev.sh

# Or manually:
# Terminal 1:
cd backend && source venv/bin/activate && python -m uvicorn app.main:app --reload

# Terminal 2:
cd frontend && npm run dev

# Access at:
# Frontend: http://localhost:5173
# Backend: http://localhost:8000
```

---

## 🔑 Important: OpenAI API Key

**CRITICAL**: You need to configure your OpenAI API key on the Ubuntu machine.

During `ubuntu_setup.sh`, you'll be prompted for your API key, or:

```bash
# Edit .env file
nano .env

# Set this line:
OPENAI_API_KEY=sk-your-actual-key-here

# Save and restart the application
```

**Get your API key**: https://platform.openai.com/api-keys

---

## ✅ Verification Checklist

After setup on Ubuntu, verify:

- [ ] Extract successful: `ls -la ~/ai_agent_framework`
- [ ] Setup script completed: `./ubuntu_setup.sh` ran successfully
- [ ] API key configured: `cat .env | grep "sk-"`
- [ ] Docker running (if using Docker): `docker compose ps`
- [ ] Backend healthy: `curl http://localhost:8000/health`
- [ ] Frontend accessible: Open browser to http://localhost
- [ ] Can create conversation and chat with AI
- [ ] All tools work (file ops, code exec, web search)

---

## 🐛 Troubleshooting

### Common Issues

**"Permission denied"** when running scripts:
```bash
chmod +x ubuntu_setup.sh start.sh dev.sh create_transfer_package.sh
```

**Port already in use:**
```bash
sudo lsof -i :8000
sudo lsof -i :80
# Kill the process or change ports in .env and docker-compose.yml
```

**Docker not found:**
```bash
# Run setup script, it will install Docker
./ubuntu_setup.sh
```

**Frontend can't connect:**
```bash
# Check backend is running
curl http://localhost:8000/health
# Check logs
docker compose logs -f backend
```

**More troubleshooting**: See `DEPLOYMENT_GUIDE.md` section "Troubleshooting" (pages 11-13)

---

## 📊 What Gets Transferred

### Included ✅
- All source code (Backend + Frontend)
- Configuration files (.env.example, docker-compose.yml)
- Documentation (all .md files)
- Setup scripts (*.sh)
- Dockerfiles

### Excluded ❌ (Will be regenerated)
- Python virtual environment (venv/)
- Node modules (node_modules/)
- Git history (.git/)
- Database file (agent.db)
- Cache files (__pycache__/)
- Your .env file with API key (for security)
- PDF files (optional)

**Size**: ~440KB compressed without dependencies

---

## 🚀 Performance on Your Ubuntu Machine

Your specs: **12GB GPU, i7 processor, 32GB RAM**

This is excellent for running the AI Agent Framework! 

**Recommended optimizations** (see DEPLOYMENT_GUIDE.md page 14):
1. Enable GPU acceleration (optional - for local LLM inference)
2. Use Docker for production
3. Consider multi-worker setup for high load
4. Monitor resources with `htop` and `docker stats`

---

## 📞 Need Help?

### Quick References
- **This file**: Quick transfer overview
- **DEPLOYMENT_GUIDE.md**: Complete deployment instructions (20KB, very detailed)
- **PROJECT_FILES.md**: File structure and descriptions
- **README.md**: Main project documentation

### Logs and Debugging
```bash
# View application logs
docker compose logs -f

# View backend logs directly
tail -f backend/logs/agent.log

# Check Docker status
docker compose ps

# Backend health check
curl http://localhost:8000/health
```

### Script Help
```bash
./ubuntu_setup.sh --help
./create_transfer_package.sh --help
```

---

## 📋 Project Files Summary

**Total**: 43 core files + 3 new deployment files

**Structure**:
```
ai_agent_framework/
├── 📄 Documentation (7 files)
│   ├── README.md (main docs)
│   ├── DEPLOYMENT_GUIDE.md (★ transfer & setup)
│   ├── PROJECT_FILES.md (file listing)
│   ├── TRANSFER_README.md (this file)
│   ├── QUICKSTART.md (quick start)
│   └── ARCHITECTURE.md (architecture)
│
├── 🔧 Scripts (4 files)
│   ├── start.sh (Docker startup)
│   ├── dev.sh (Dev startup)
│   ├── ubuntu_setup.sh (★ automated setup)
│   └── create_transfer_package.sh (★ package creator)
│
├── ⚙️ Config (4 files)
│   ├── .env.example (template)
│   ├── .gitignore
│   └── docker-compose.yml
│
├── 🐍 Backend (26 files)
│   └── Python/FastAPI application
│
└── ⚛️ Frontend (13 files)
    └── React/Vite application
```

**Detailed file listing**: See `PROJECT_FILES.md`

---

## 🎉 You're All Set!

Your AI Agent Framework is ready for transfer to Ubuntu!

### Next Steps:

1. **Create package**: `./create_transfer_package.sh`
2. **Transfer**: Use SCP, cloud storage, or USB
3. **Setup on Ubuntu**: `./ubuntu_setup.sh`
4. **Configure API key**: Edit `.env` file
5. **Start app**: `./start.sh`
6. **Start building**: Add custom tools and features!

---

## 📚 Additional Resources

- **OpenAI Platform**: https://platform.openai.com
- **FastAPI Docs**: https://fastapi.tiangolo.com
- **React Docs**: https://react.dev
- **Docker Docs**: https://docs.docker.com

---

**Happy Building! 🚀**

*Generated: October 31, 2025*  
*AI Agent Framework v1.0*

For detailed instructions, see **DEPLOYMENT_GUIDE.md** (comprehensive, 20KB)
