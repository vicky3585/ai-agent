# Quick Start Guide

## 🚀 Get Started in 3 Steps

### Step 1: Navigate to the Project
```bash
cd /home/ubuntu/ai_agent_framework
```

### Step 2: Verify Environment
Your OpenAI API key is already configured. Verify it:
```bash
cat .env | grep OPENAI_API_KEY
```

### Step 3: Start the Application

#### Option A: Using Docker (Recommended)
```bash
# Start all services
./start.sh

# Or manually:
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

#### Option B: Development Mode
```bash
# Terminal 1 - Backend
cd backend
source venv/bin/activate  # (already created)
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2 - Frontend
cd frontend
npm install
npm run dev
```

### Step 4: Access the Application

- **Frontend**: http://localhost (Docker) or http://localhost:3000 (Dev)
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

## 🧪 Test the Agent

Once the application is running, try these example prompts:

### 1. File Operations
```
Create a file called "test.txt" with the content "Hello from AI Agent!"
```

### 2. Python Code Execution
```
Write Python code to calculate the first 10 Fibonacci numbers and execute it
```

### 3. Web Search
```
Search for the latest news about artificial intelligence
```

### 4. Combined Operations
```
Search for information about Python decorators, then create a file with examples
```

## 📊 Project Status

✅ Backend API fully functional
✅ Frontend chat interface working
✅ All 3 tools implemented and tested
✅ Database configured
✅ Docker deployment ready
✅ Documentation complete

## 🛠️ Common Commands

```bash
# View running containers
docker-compose ps

# Restart services
docker-compose restart

# View backend logs
docker-compose logs -f backend

# View frontend logs
docker-compose logs -f frontend

# Rebuild containers
docker-compose up -d --build

# Clean everything
docker-compose down -v
```

## 📁 Important Files

- `README.md` - Comprehensive documentation
- `ARCHITECTURE.md` - System architecture details
- `.env` - Environment configuration (already set up)
- `docker-compose.yml` - Docker orchestration
- `backend/app/main.py` - Backend entry point
- `frontend/src/App.jsx` - Frontend entry point

## 🔧 Adding Your First Custom Tool

1. Create `backend/app/tools/my_tool.py`
2. Inherit from `BaseTool`
3. Implement `name`, `description`, `parameters`, `execute()`
4. Register in `tool_registry.py`
5. Restart the backend

See `ARCHITECTURE.md` for detailed instructions.

## 🆘 Troubleshooting

### Port Already in Use
```bash
# Check what's using port 8000
sudo lsof -i :8000

# Or use different ports in .env
PORT=8001
```

### Frontend Can't Connect
```bash
# Check if backend is running
curl http://localhost:8000/health

# Should return: {"status":"healthy"}
```

### Database Issues
```bash
# Reset database
rm backend/data/agent.db

# It will be recreated on next start
```

## 🎓 Next Steps

1. **Explore the Code**: Start with `backend/app/main.py` and `frontend/src/App.jsx`
2. **Add Custom Tools**: Follow the guide in `ARCHITECTURE.md`
3. **Customize UI**: Modify styles in `frontend/src/styles/`
4. **Extend API**: Add endpoints in `backend/app/api/`
5. **Deploy**: Use Docker Compose for production deployment

## 📚 Additional Resources

- FastAPI Documentation: https://fastapi.tiangolo.com/
- React Documentation: https://react.dev/
- OpenAI API Reference: https://platform.openai.com/docs/api-reference
- Docker Documentation: https://docs.docker.com/

---

**You're all set! Start building amazing AI agents! 🎉**
