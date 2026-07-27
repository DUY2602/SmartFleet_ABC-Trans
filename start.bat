@echo off
title ABC-Trans SmartFM Platform
cd /d "%~dp0"

echo ============================================
echo   ABC-Trans SmartFM Platform
echo   Starting Backend + Frontend
echo ============================================
echo.

:: Check if virtual environment exists
if exist ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
) else (
    echo [INFO] No virtual environment found. Using system Python.
)

:: Install Python dependencies
echo [1/5] Checking Python dependencies...
python -m pip install -r requirements.txt -q 2>nul
echo       Done.

:: Install Node dependencies and build Tailwind CSS
echo [2/5] Building Tailwind CSS...
where node >nul 2>nul
if errorlevel 1 (
    echo       [SKIP] Node.js not found. Using previously built CSS.
) else (
    if not exist "node_modules" (
        call npm install --silent
    )
    call npm run css:build
    echo       Done.
)

set "BACKEND_PORT=8000"
netstat -ano | findstr /r /c:":8000 .*LISTENING" >nul 2>nul
if not errorlevel 1 (
    set "BACKEND_PORT=8001"
    echo [WARN] Port 8000 is busy. Starting backend on http://127.0.0.1:8001 instead.
)
set "FASTAPI_URL=http://127.0.0.1:%BACKEND_PORT%"

:: Start Backend (FastAPI) in a new window
echo [3/5] Starting Backend (FastAPI) on http://127.0.0.1:%BACKEND_PORT% ...
start "Backend - FastAPI" cmd /c "cd /d ""%~dp0"" && python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port %BACKEND_PORT%"
timeout /t 3 /nobreak >nul

:: Start Frontend (Flask) in a new window
echo [4/5] Starting Frontend (Flask) on http://127.0.0.1:5000 ...
start "Frontend - Flask" cmd /c "cd /d ""%~dp0"" && python -m frontend"
timeout /t 2 /nobreak >nul

echo [5/5] Both servers are running!
echo.
echo ============================================
echo   Backend API:  http://127.0.0.1:%BACKEND_PORT%
echo   Swagger Docs: http://127.0.0.1:%BACKEND_PORT%/docs
echo   Frontend UI:  http://127.0.0.1:5000
echo ============================================
echo.
echo Close this window to stop both servers.
echo (Or close the individual server windows.)
pause
