#!/bin/bash
# VeggieNose Web App Startup Script for Linux/Mac
# This script starts the FastAPI server locally

echo "========================================"
echo "VeggieNose Web Application Startup"
echo "========================================"
echo ""

# Check if virtual environment exists
if [ ! -d "veggiehtmlvenv" ]; then
    echo "ERROR: Virtual environment not found!"
    echo "Please create one first:"
    echo "    python3 -m venv veggiehtmlvenv"
    echo "    source veggiehtmlvenv/bin/activate"
    echo "    pip install -r backend/requirements.txt"
    exit 1
fi

# Activate virtual environment
echo "Activating virtual environment..."
source veggiehtmlvenv/bin/activate

# Check if dependencies are installed
python -c "import fastapi" 2>/dev/null
if [ $? -ne 0 ]; then
    echo ""
    echo "ERROR: Dependencies not installed!"
    echo "Please install them first:"
    echo "    pip install -r backend/requirements.txt"
    exit 1
fi

echo ""
echo "Starting VeggieNose Web Server..."
echo ""
echo "Server will be available at:"
echo "  Local: http://localhost:8000"
echo ""
echo "Press CTRL+C to stop the server"
echo ""

cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
