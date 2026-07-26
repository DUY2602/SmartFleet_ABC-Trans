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

:: Install dependencies if needed
echo [1/4] Checking dependencies...
python -m pip install -r requirements.txt -q 2>nul
echo       Done.

:: Start Backend (FastAPI) in a new window
echo [2/4] Starting Backend (FastAPI) on http://127.0.0.1:8000 ...
start "Backend - FastAPI" cmd /c "cd /d "%~dp0" && python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000"
timeout /t 3 /nobreak >nul

:: Start Frontend (Flask) in a new window
echo [3/4] Starting Frontend (Flask) on http://127.0.0.1:5000 ...
start "Frontend - Flask" cmd /c "cd /d "%~dp0" && python -m frontend"
timeout /t 2 /nobreak >nul

echo [4/4] Both servers are running!
echo.
echo ============================================
echo   Backend API:  http://127.0.0.1:8000
echo   Swagger Docs: http://127.0.0.1:8000/docs
echo   Frontend UI:  http://127.0.0.1:5000
echo ============================================
echo.
echo Close this window to stop both servers.
echo (Or close the individual server windows.)
pause