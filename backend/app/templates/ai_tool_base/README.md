
# AI Tool Base Template

A minimal FastAPI-based AI tool with LLM API integration, local model support, and a simple testing frontend.

## Features

- 🤖 **LLM Integration**: OpenAI API integration (GPT-4, GPT-3.5)
- 🏠 **Local Model Support**: Integration with local models (Ollama, etc.)
- 🚀 **FastAPI Backend**: High-performance async API
- 🎨 **Simple Frontend**: Testing interface for API endpoints
- ✅ **Tests**: Comprehensive pytest suite
- 📝 **Auto-generated Docs**: OpenAPI/Swagger documentation

## Tech Stack

- **Backend**: Python + FastAPI
- **LLM**: OpenAI API / Local models
- **Frontend**: Vanilla JavaScript (minimal)
- **Testing**: Pytest

## Quick Start

### Prerequisites
- Python 3.9+
- OpenAI API key (optional, for OpenAI models)
- Ollama (optional, for local models)

### Installation

1. **Create Virtual Environment:**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. **Install Dependencies:**
```bash
pip install -r requirements.txt
```

3. **Configure Environment:**
```bash
cp .env.example .env
# Add your OpenAI API key and other settings
```

4. **Run Application:**
```bash
uvicorn main:app --reload --port 8000
```

5. **Open Frontend:**
Open `http://localhost:8000` in your browser

6. **Run Tests:**
```bash
pytest tests/ -v --cov=app
```

## Project Structure

```
.
├── app/
│   ├── api/             # API endpoints
│   │   ├── chat.py      # Chat endpoint
│   │   └── models.py    # Model management
│   ├── services/        # Business logic
│   │   ├── openai_service.py   # OpenAI integration
│   │   └── local_model_service.py  # Local model integration
│   └── utils/           # Utilities
├── frontend/            # Simple test frontend
│   └── index.html
├── tests/               # Test suite
├── main.py              # Application entry
└── .env.example         # Environment template
```

## API Endpoints

### Chat
- `POST /api/chat` - Send message to AI model
  ```json
  {
    "message": "Your question here",
    "model": "gpt-4",  // or "gpt-3.5-turbo", "local"
    "temperature": 0.7,
    "max_tokens": 1000
  }
  ```

### Models
- `GET /api/models` - List available models
- `GET /api/models/status` - Check model availability

### Health
- `GET /health` - Health check

## LLM Integration

### OpenAI Models

Configure your API key in `.env`:
```env
OPENAI_API_KEY=your_api_key_here
```

Available models:
- `gpt-4`: Most capable model
- `gpt-3.5-turbo`: Fast and cost-effective

### Local Models

To use local models with Ollama:

1. Install Ollama: https://ollama.ai
2. Pull a model: `ollama pull llama2`
3. Set in `.env`:
```env
LOCAL_MODEL_ENABLED=true
LOCAL_MODEL_NAME=llama2
OLLAMA_BASE_URL=http://localhost:11434
```

## API Documentation

Once running, visit:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

## Testing

Run tests with coverage:
```bash
# All tests
pytest tests/ -v --cov=app --cov-report=html

# Specific test file
pytest tests/test_chat.py -v

# With output
pytest tests/ -v -s
```

Coverage report: `htmlcov/index.html`

## Example Usage

### Python Client
```python
import requests

response = requests.post(
    "http://localhost:8000/api/chat",
    json={
        "message": "Explain quantum computing",
        "model": "gpt-4",
        "temperature": 0.7
    }
)
print(response.json()["response"])
```

### cURL
```bash
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What is AI?",
    "model": "gpt-3.5-turbo"
  }'
```

### JavaScript (Frontend)
```javascript
const response = await fetch('/api/chat', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    message: 'Hello AI!',
    model: 'gpt-3.5-turbo'
  })
});
const data = await response.json();
console.log(data.response);
```

## Configuration

All configuration in `.env`:
- `OPENAI_API_KEY`: Your OpenAI API key
- `DEFAULT_MODEL`: Default model to use
- `MAX_TOKENS`: Maximum tokens per response
- `TEMPERATURE`: Default temperature (0-1)
- `LOCAL_MODEL_ENABLED`: Enable local models
- `OLLAMA_BASE_URL`: Ollama server URL

## Production Deployment

1. Set `DEBUG=False` in environment
2. Use production ASGI server:
```bash
gunicorn main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```
3. Set up proper API key management
4. Configure rate limiting
5. Enable CORS for specific origins
6. Set up monitoring and logging

## Next Steps

- [ ] Add conversation memory/history
- [ ] Implement streaming responses
- [ ] Add user authentication
- [ ] Create more sophisticated frontend
- [ ] Add more model providers (Anthropic, Cohere, etc.)
- [ ] Implement prompt templates
- [ ] Add fine-tuning capabilities
- [ ] Create admin dashboard

## Troubleshooting

### OpenAI API Errors
- Check your API key is valid
- Verify you have credits
- Check rate limits

### Local Model Issues
- Ensure Ollama is running
- Check model is downloaded: `ollama list`
- Verify base URL is correct

## License

MIT
