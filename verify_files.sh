#!/bin/bash
# Verification script to check all essential files exist

echo "Verifying project files..."
echo ""

errors=0

# Check root files
files=(
    "README.md"
    "QUICKSTART.md"
    "ARCHITECTURE.md"
    "DEPLOYMENT_GUIDE.md"
    "PROJECT_FILES.md"
    ".env.example"
    ".gitignore"
    "docker-compose.yml"
    "start.sh"
    "dev.sh"
    "ubuntu_setup.sh"
)

echo "Checking root files..."
for file in "${files[@]}"; do
    if [ -f "$file" ]; then
        echo "  ✓ $file"
    else
        echo "  ✗ $file (MISSING)"
        errors=$((errors + 1))
    fi
done

# Check backend files
backend_files=(
    "backend/Dockerfile"
    "backend/requirements.txt"
    "backend/app/main.py"
    "backend/app/api/agent.py"
    "backend/app/api/chat.py"
    "backend/app/api/conversations.py"
    "backend/app/core/config.py"
    "backend/app/core/logger.py"
    "backend/app/db/database.py"
    "backend/app/models/conversation.py"
    "backend/app/tools/base.py"
    "backend/app/tools/filesystem_tool.py"
    "backend/app/tools/code_execution_tool.py"
    "backend/app/tools/web_search_tool.py"
    "backend/app/tools/tool_registry.py"
)

echo ""
echo "Checking backend files..."
for file in "${backend_files[@]}"; do
    if [ -f "$file" ]; then
        echo "  ✓ $file"
    else
        echo "  ✗ $file (MISSING)"
        errors=$((errors + 1))
    fi
done

# Check frontend files
frontend_files=(
    "frontend/Dockerfile"
    "frontend/package.json"
    "frontend/vite.config.js"
    "frontend/index.html"
    "frontend/nginx.conf"
    "frontend/src/main.jsx"
    "frontend/src/App.jsx"
    "frontend/src/components/ChatInterface.jsx"
    "frontend/src/components/Sidebar.jsx"
    "frontend/src/services/api.js"
    "frontend/src/styles/index.css"
    "frontend/src/styles/App.css"
    "frontend/src/styles/ChatInterface.css"
    "frontend/src/styles/Sidebar.css"
)

echo ""
echo "Checking frontend files..."
for file in "${frontend_files[@]}"; do
    if [ -f "$file" ]; then
        echo "  ✓ $file"
    else
        echo "  ✗ $file (MISSING)"
        errors=$((errors + 1))
    fi
done

echo ""
echo "═══════════════════════════════════════════════════════"
if [ $errors -eq 0 ]; then
    echo "✅ All files verified successfully!"
    echo "Project is ready for transfer."
else
    echo "❌ $errors file(s) missing!"
    echo "Please ensure all files are present before transfer."
fi
echo "═══════════════════════════════════════════════════════"

exit $errors
