# FVS-Agent
## Flying Venture System

A complete, production-ready autonomous AI coding assistant with a modern chat interface, tool calling capabilities, and easy extensibility. Built with FastAPI (backend) and React (frontend).

## 🌟 Features

### Core Capabilities (Phase 1)
- **🤖 Intelligent Chat Interface**: Clean, modern UI for FVS-Agent similar to ChatGPT/DeepAgent
- **🔧 Tool Calling System**: Extensible plugin architecture for adding custom tools
- **💾 Conversation Management**: SQLite database for persistent chat history
- **⚡ Real-time Responses**: Fast and responsive autonomous coding assistance
- **📋 Plan → Edit → Run → Test Cycle**: Autonomous coding workflow in sandboxed environment

### Phase 2: Git Integration & Approval Workflows ⭐ NEW
- **🔀 Git Operations**: Complete Git integration (init, clone, branch, commit, push, PR)
- **✅ Approval Gate System**: Safety mechanism for critical operations
- **🎛️ Approvals Panel UI**: Real-time approval requests with approve/reject actions
- **🔒 Risk Management**: Color-coded risk levels (low/medium/high)
- **🚀 Version Control Workflow**: Automatic feature branches, commits, and PR creation
- **📝 Operation Transparency**: Detailed context for every approval request

### Built-in Tools
1. **File System Operations**: Read, write, list, and manage files in a sandboxed environment
2. **Python Code Execution**: Execute Python code safely with timeout protection
3. **Web Search**: Search the web using DuckDuckGo API
4. **Git Operations** ⭐: Clone, branch, commit, push, and create PRs programmatically
5. **Approval Gate** ⭐: Request user approval for critical operations

### Technical Features
- RESTful API with FastAPI
- OpenAI GPT integration with function calling
- Modular tool system for easy extension
- Docker containerization for easy deployment
- CORS-enabled for frontend communication
- Comprehensive error handling and logging
- Environment-based configuration

## 📁 Project Structure

```
ai_agent_framework/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/            # API endpoints
│   │   │   ├── agent.py    # AI agent logic
│   │   │   ├── chat.py     # Chat endpoints
│   │   │   └── conversations.py  # Conversation management
│   │   ├── core/           # Core configuration
│   │   │   ├── config.py   # Settings
│   │   │   └── logger.py   # Logging setup
│   │   ├── db/             # Database layer
│   │   │   └── database.py # SQLite operations
│   │   ├── models/         # Data models
│   │   │   └── conversation.py
│   │   ├── tools/          # Tool implementations
│   │   │   ├── base.py     # Base tool class
│   │   │   ├── filesystem_tool.py
│   │   │   ├── code_execution_tool.py
│   │   │   ├── web_search_tool.py
│   │   │   └── tool_registry.py
│   │   └── main.py         # Application entry point
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/               # React frontend
│   ├── src/
│   │   ├── components/     # React components
│   │   │   ├── ChatInterface.jsx
│   │   │   └── Sidebar.jsx
│   │   ├── services/       # API services
│   │   │   └── api.js
│   │   ├── styles/         # CSS styles
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── docker-compose.yml      # Docker orchestration
├── .env.example           # Environment variables template
└── README.md              # This file
```

## 🚀 Quick Start

### Prerequisites

- Docker and Docker Compose
- OpenAI API key
- (Optional for local development) Python 3.11+, Node.js 18+

### 1. Clone and Setup

```bash
cd /home/ubuntu/ai_agent_framework

# Copy environment file
cp .env.example .env

# Edit .env and add your OpenAI API key
nano .env
```

### 2. Configure Environment

Edit the `.env` file and set your OpenAI API key:

```env
OPENAI_API_KEY=sk-your-actual-openai-api-key-here
```

### 3. Deploy with Docker

```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

FVS-Agent will be available at:
- **Frontend**: http://localhost
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

## 💻 Local Development Setup

### Backend Development

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variable
export OPENAI_API_KEY=sk-your-key-here

# Run development server
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Development

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

The development server will run on http://localhost:3000

## 🔧 Configuration

### Environment Variables

Key configuration options in `.env`:

```env
# OpenAI Configuration
OPENAI_API_KEY=your_key_here
OPENAI_MODEL=gpt-4o-mini
OPENAI_TEMPERATURE=0.7
OPENAI_MAX_TOKENS=4096

# Server Configuration
HOST=0.0.0.0
PORT=8000
LOG_LEVEL=INFO

# Tool Settings
ENABLE_FILE_OPERATIONS=True
ENABLE_CODE_EXECUTION=True
ENABLE_WEB_SEARCH=True

# Security
CODE_EXECUTION_TIMEOUT=30
```

### Database

- SQLite database stored in `backend/data/agent.db`
- Automatically created on first run
- Persists conversations and messages

### Logs

Application logs are stored in `backend/logs/agent.log`

## 🛠️ Adding Custom Tools

The framework uses a plugin-style architecture for tools. Here's how to add a new tool:

### 1. Create a new tool file

```python
# backend/app/tools/my_custom_tool.py

from typing import Dict, Any
from .base import BaseTool, ToolResult

class MyCustomTool(BaseTool):
    @property
    def name(self) -> str:
        return "my_custom_tool"
    
    @property
    def description(self) -> str:
        return "Description of what your tool does"
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "param1": {
                    "type": "string",
                    "description": "Description of parameter"
                }
            },
            "required": ["param1"]
        }
    
    async def execute(self, **kwargs) -> ToolResult:
        try:
            param1 = kwargs.get("param1")
            # Your tool logic here
            result = f"Processed: {param1}"
            
            return ToolResult(
                success=True,
                output=result
            )
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=str(e)
            )
```

### 2. Register the tool

Add to `backend/app/tools/tool_registry.py`:

```python
from .my_custom_tool import MyCustomTool

def _register_default_tools(self):
    self.register_tool(FileSystemTool())
    self.register_tool(CodeExecutionTool())
    self.register_tool(WebSearchTool())
    self.register_tool(MyCustomTool())  # Add your tool
```

### 3. Export the tool

Add to `backend/app/tools/__init__.py`:

```python
from .my_custom_tool import MyCustomTool

__all__ = [
    "BaseTool",
    "ToolResult",
    "FileSystemTool",
    "CodeExecutionTool",
    "WebSearchTool",
    "MyCustomTool",  # Add here
    "ToolRegistry"
]
```

That's it! The AI agent will automatically have access to your new tool.

## 📡 API Endpoints

### Conversations

- `GET /api/conversations/` - Get all conversations
- `POST /api/conversations/` - Create new conversation
- `GET /api/conversations/{id}` - Get conversation with messages
- `PUT /api/conversations/{id}` - Update conversation title
- `DELETE /api/conversations/{id}` - Delete conversation

### Chat

- `POST /api/chat/` - Send message and get AI response

### Other

- `GET /` - API information
- `GET /health` - Health check
- `GET /docs` - Interactive API documentation

## 🐳 Docker Deployment

### Ubuntu with GPU Support

If you want to leverage your GPU for faster inference:

1. Install NVIDIA Container Toolkit:
```bash
# Add NVIDIA package repositories
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | sudo tee /etc/apt/sources.list.d/nvidia-docker.list

# Install nvidia-docker2
sudo apt-get update
sudo apt-get install -y nvidia-docker2
sudo systemctl restart docker
```

2. Modify `docker-compose.yml` to use GPU:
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

### Production Deployment

For production, consider:

1. Use a reverse proxy (nginx/Traefik) for SSL termination
2. Set `RELOAD=False` in production
3. Use a production WSGI server like gunicorn
4. Set up proper logging and monitoring
5. Regular database backups
6. Implement rate limiting
7. Use secrets management for API keys

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

## 🔒 Security Considerations

- File operations are sandboxed to `/tmp/agent_files`
- Code execution has timeout limits
- No system-level operations allowed in tools
- API keys should be stored securely
- Consider implementing authentication for production use

## 🐛 Troubleshooting

### Backend won't start
- Check if OpenAI API key is set correctly
- Verify port 8000 is not in use
- Check logs: `docker-compose logs backend`

### Frontend can't connect to backend
- Ensure both containers are running
- Check CORS settings in `backend/app/core/config.py`
- Verify network connectivity: `docker-compose ps`

### Database errors
- Delete `backend/data/agent.db` to reset
- Check file permissions on data directory

### Tool execution errors
- Check tool-specific logs in `backend/logs/agent.log`
- Verify tool parameters match schema
- Ensure timeout settings are appropriate

## 📚 Technology Stack

**Backend:**
- FastAPI - Modern, fast web framework
- OpenAI API - GPT models with function calling
- SQLite - Lightweight database
- Pydantic - Data validation
- Uvicorn - ASGI server

**Frontend:**
- React 18 - UI framework
- Vite - Build tool
- Axios - HTTP client
- Lucide React - Icons

**Deployment:**
- Docker & Docker Compose
- Nginx - Frontend web server

## 📚 Phase 2 Documentation

Comprehensive guides for Git integration and approval workflows:

- **[PHASE2_QUICKSTART.md](PHASE2_QUICKSTART.md)** - Get started in 5 minutes
- **[PHASE2_DOCUMENTATION.md](PHASE2_DOCUMENTATION.md)** - Complete reference guide
- **[PHASE2_EXAMPLES.md](PHASE2_EXAMPLES.md)** - Detailed workflow examples
- **[PHASE2_SUMMARY.md](PHASE2_SUMMARY.md)** - Implementation summary

### Quick Examples

**Git Workflow**:
```
"Create a hello.js file, commit it to a feature branch, and create a PR"
```

**With Approval Gate**:
```
"Deploy to production (request approval first)"
```

**Run Tests**:
```bash
python test_phase2.py
```

## 🤝 Contributing

This is a starter framework designed to be extended! Some ideas for contributions:

- Additional tools (email, calendar, database access)
- Authentication and user management
- Message streaming support
- Voice input/output
- Image generation integration
- Multi-model support
- Plugin marketplace

## 📄 License

MIT License - feel free to use this framework for your own projects!

## 🙏 Acknowledgments

Built with inspiration from:
- Replit Agent
- DeepAgent
- ChatGPT
- Open source AI agent frameworks

## 📞 Support

For issues and questions:
1. Check the troubleshooting section
2. Review logs in `backend/logs/`
3. Check Docker container status: `docker-compose ps`
4. View container logs: `docker-compose logs -f`

---

**Happy Building! 🚀**

Start chatting with FVS-Agent and extend it with your own custom tools!
