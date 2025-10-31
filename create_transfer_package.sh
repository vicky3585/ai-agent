#!/bin/bash

##############################################################################
# Create Transfer Package Script
# 
# This script creates a compressed archive of the AI Agent Framework
# for easy transfer to another machine.
#
# Usage: ./create_transfer_package.sh [output-name]
##############################################################################

set -e

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Default output name
OUTPUT_NAME="${1:-ai_agent_framework_transfer.tar.gz}"

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║      AI Agent Framework - Create Transfer Package         ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Check if we're in the project directory
if [ ! -f "README.md" ] || [ ! -d "backend" ] || [ ! -d "frontend" ]; then
    echo -e "${YELLOW}[WARNING]${NC} Not in the AI Agent Framework directory"
    echo "Please run this script from the project root directory"
    exit 1
fi

echo -e "${BLUE}[INFO]${NC} Creating transfer package..."
echo -e "${BLUE}[INFO]${NC} Output file: $OUTPUT_NAME"
echo ""

# Check if .env file exists and contains API key
if [ -f ".env" ] && grep -q "sk-" .env 2>/dev/null; then
    echo -e "${YELLOW}[WARNING]${NC} .env file contains API key"
    echo -e "${YELLOW}[WARNING]${NC} It will NOT be included in the transfer package for security"
    echo "          You'll need to configure it on the target machine"
    echo ""
fi

# Get current directory name
CURRENT_DIR=$(basename "$PWD")

# Go to parent directory
cd ..

# Create archive
echo -e "${BLUE}[INFO]${NC} Compressing project files..."
tar -czf "$OUTPUT_NAME" \
  --exclude="$CURRENT_DIR/backend/venv" \
  --exclude="$CURRENT_DIR/frontend/node_modules" \
  --exclude="$CURRENT_DIR/.git" \
  --exclude="$CURRENT_DIR/**/__pycache__" \
  --exclude="$CURRENT_DIR/**/*.pyc" \
  --exclude="$CURRENT_DIR/backend/data/*.db" \
  --exclude="$CURRENT_DIR/**/*.pdf" \
  --exclude="$CURRENT_DIR/.env" \
  --exclude="$CURRENT_DIR/verify_files.sh" \
  "$CURRENT_DIR/"

# Get file size
SIZE=$(du -h "$OUTPUT_NAME" | cut -f1)

echo ""
echo -e "${GREEN}[SUCCESS]${NC} Transfer package created!"
echo ""
echo "══════════════════════════════════════════════════════════"
echo "  Package: $OUTPUT_NAME"
echo "  Size: $SIZE"
echo "  Location: $(pwd)/$OUTPUT_NAME"
echo "══════════════════════════════════════════════════════════"
echo ""
echo "What's included:"
echo "  ✓ All source code (backend + frontend)"
echo "  ✓ Configuration files (.env.example, docker-compose.yml)"
echo "  ✓ Documentation (README, guides)"
echo "  ✓ Setup scripts (start.sh, dev.sh, ubuntu_setup.sh)"
echo ""
echo "What's excluded (will be regenerated):"
echo "  ✗ Python virtual environment (venv/)"
echo "  ✗ Node modules (node_modules/)"
echo "  ✗ Git history (.git/)"
echo "  ✗ Database file (*.db)"
echo "  ✗ Cache files (__pycache__/, *.pyc)"
echo "  ✗ .env file (for security - configure on target)"
echo "  ✗ PDF files (optional documentation)"
echo ""
echo "Transfer this file to your Ubuntu machine using:"
echo ""
echo "  Method 1 - SCP:"
echo "    $ scp $OUTPUT_NAME user@ubuntu-ip:~/"
echo ""
echo "  Method 2 - SFTP:"
echo "    Use FileZilla, WinSCP, or Cyberduck"
echo ""
echo "  Method 3 - Cloud Storage:"
echo "    Upload to Dropbox/Google Drive and download on target"
echo ""
echo "On the Ubuntu machine, extract and setup:"
echo "  $ tar -xzf $OUTPUT_NAME"
echo "  $ cd $CURRENT_DIR"
echo "  $ ./ubuntu_setup.sh"
echo ""

# Go back to project directory
cd "$CURRENT_DIR"

echo -e "${GREEN}Ready for transfer! 🚀${NC}"
echo ""
