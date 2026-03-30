@echo off
title Options Flow Tracker

echo.
echo  ==========================================
echo   Options Flow Tracker
echo  ==========================================
echo.

:: Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python from https://python.org
    pause
    exit /b 1
)

:: Get the directory of this script
set SCRIPT_DIR=%~dp0

:: Install dependencies if needed
echo [INFO] Checking dependencies...
cd /d "%SCRIPT_DIR%backend"

if not exist ".deps_installed" (
    echo [INFO] Installing Python packages...
    pip install -r requirements.txt --quiet
    echo. > .deps_installed
    echo [OK] Dependencies installed
) else (
    echo [OK] Dependencies already installed
)

echo.
echo [INFO] Starting servers...
echo.

:: Start the FastAPI backend in a new window
echo [OK] Starting API server on http://localhost:8080
start "Options Flow API" cmd /c "cd /d %SCRIPT_DIR%backend && python -m uvicorn app:app --host 0.0.0.0 --port 8080 --reload"

:: Wait a moment for backend to start
timeout /t 3 /nobreak >nul

:: Start the frontend server in a new window
echo [OK] Starting frontend on http://localhost:3000
start "Options Flow Frontend" cmd /c "cd /d %SCRIPT_DIR%frontend && python -m http.server 3000"

:: Wait a moment
timeout /t 2 /nobreak >nul

:: Open browser
echo.
echo [INFO] Opening browser...
start http://localhost:3000

echo.
echo  ==========================================
echo   Options Flow Tracker is running!
echo  ==========================================
echo.
echo   Frontend: http://localhost:3000
echo   API:      http://localhost:8080
echo   API Docs: http://localhost:8080/docs
echo.
echo   Close this window to keep servers running.
echo   Close the server windows to stop them.
echo  ==========================================
echo.

pause
