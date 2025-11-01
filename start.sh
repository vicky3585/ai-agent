
#!/bin/bash

# Flying Venture System Startup Script

echo "🚀 Starting Flying Venture System..."

# Check if .env file exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found. Creating from .env.example..."
    cp .env.example .env
    echo "⚠️  Please edit .env and add your OPENAI_API_KEY"
    exit 1
fi

# Check if OPENAI_API_KEY is set
if ! grep -q "OPENAI_API_KEY=sk-" .env 2>/dev/null; then
    echo "⚠️  OPENAI_API_KEY not configured in .env file"
    echo "Please edit .env and add your OpenAI API key"
    exit 1
fi

# Start services
echo "📦 Building and starting Docker containers..."
docker-compose up -d

echo ""
echo "✅ Flying Venture System is starting!"
echo ""
echo "🌐 Frontend: http://localhost"
echo "🔧 Backend API: http://localhost:8000"
echo "📚 API Docs: http://localhost:8000/docs"
echo ""
echo "📝 View logs with: docker-compose logs -f"
echo "🛑 Stop services with: docker-compose down"
echo ""
