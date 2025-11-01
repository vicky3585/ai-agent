
#!/bin/bash

# Development startup script

echo "🔧 Starting Flying Venture System in Development Mode..."

# Check for .env
if [ ! -f backend/.env ]; then
    if [ -f .env ]; then
        cp .env backend/.env
    else
        echo "⚠️  No .env file found"
        exit 1
    fi
fi

# Start backend in background
echo "Starting backend..."
cd backend
source venv/bin/activate 2>/dev/null || python -m venv venv && source venv/bin/activate
pip install -q -r requirements.txt
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
cd ..

# Start frontend
echo "Starting frontend..."
cd frontend
npm install --silent
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo "✅ Development servers started!"
echo "🌐 Frontend: http://localhost:3000"
echo "🔧 Backend: http://localhost:8000"
echo ""
echo "Press Ctrl+C to stop all services"

# Wait for interrupt
trap "kill $BACKEND_PID $FRONTEND_PID; exit" INT
wait
