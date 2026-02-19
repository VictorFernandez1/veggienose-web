@echo off
REM VeggieNose Web App Startup Script for Windows
REM This script starts the FastAPI server locally

REM Change to the directory where this batch file is located
cd /d "%~dp0"

echo ========================================
echo VeggieNose Web Application Startup
echo ========================================
echo.

REM Check if virtual environment exists
if not exist "veggiehtmlvenv" (
    echo ERROR: Virtual environment not found!
    echo Please create one first in the parent directory:
    echo    cd ..
    echo    python -m venv veggiehtmlvenv
    echo    veggiehtmlvenv\Scripts\activate
    echo    pip install -r veggienose-web\backend\requirements.txt
    pause
    exit /b 1
)

REM Activate virtual environment
echo Activating virtual environment...
call veggiehtmlvenv\Scripts\activate.bat

REM Check if dependencies are installed
python -c "import fastapi" 2>nul
if errorlevel 1 (
    echo.
    echo ERROR: Dependencies not installed!
    echo Please install them first:
    echo    pip install -r backend\requirements.txt
    pause
    exit /b 1
)

echo.
echo Starting VeggieNose Web Server...
echo.
echo Server will be available at:
echo   Local: http://localhost:8000
echo.
echo Press CTRL+C to stop the server
echo.

cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload

pause
