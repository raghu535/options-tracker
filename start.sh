#!/bin/bash

# Options Flow Tracker - Startup Script
# =====================================

echo "🚀 Options Flow Tracker"
echo "========================"
echo ""

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Get the directory where the script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed."
    exit 1
fi

# Install dependencies if needed
echo -e "${BLUE}📦 Checking dependencies...${NC}"
cd "$SCRIPT_DIR/backend"

if [ ! -f ".deps_installed" ]; then
    echo -e "${YELLOW}Installing Python packages...${NC}"
    pip install -r requirements.txt --quiet
    touch .deps_installed
    echo -e "${GREEN}✓ Dependencies installed${NC}"
else
    echo -e "${GREEN}✓ Dependencies already installed${NC}"
fi

echo ""
echo -e "${BLUE}Starting servers...${NC}"
echo ""

# Start the FastAPI backend
echo -e "${GREEN}🔧 Starting API server on http://localhost:8080${NC}"
cd "$SCRIPT_DIR/backend"
python3 -m uvicorn app:app --host 0.0.0.0 --port 8080 --reload &
BACKEND_PID=$!

# Wait for backend to start
sleep 2

# Start a simple HTTP server for the frontend
echo -e "${GREEN}🌐 Starting frontend on http://localhost:3000${NC}"
cd "$SCRIPT_DIR/frontend"
python3 -m http.server 3000 &
FRONTEND_PID=$!

echo ""
echo "================================================"
echo -e "${GREEN}✅ Options Flow Tracker is running!${NC}"
echo ""
echo -e "   ${BLUE}Frontend:${NC} http://localhost:3000"
echo -e "   ${BLUE}API:${NC}      http://localhost:8080"
echo -e "   ${BLUE}API Docs:${NC} http://localhost:8080/docs"
echo ""
echo "Press Ctrl+C to stop all servers"
echo "================================================"

# Handle shutdown
trap "echo ''; echo 'Shutting down...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" SIGINT SIGTERM

# Wait for processes
wait
