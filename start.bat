@echo off
setlocal ENABLEEXTENSIONS
chcp 65001 >nul
title VICTOR Video Translate - Starter

REM Default ports
set BACKEND_PORT=8181
set FRONTEND_PORT=5959

REM Parse command line arguments for port customization
if not "%1"=="" (
    if /i "%1"=="port" (
        if not "%2"=="" (
            set BACKEND_PORT=%2
            set /a FRONTEND_PORT=%2+1
        )
    )
)

echo ==================================================
echo  Starting VICTOR Video Translate
echo ==================================================
echo  Backend Port: %BACKEND_PORT%
echo  Frontend Port: %FRONTEND_PORT%
echo ==================================================
echo.

REM Go to project root
cd /d "%~dp0"

REM Check if Python venv exists
if not exist ".venv\Scripts\activate.bat" (
    echo [INFO] Creating virtual environment .venv ...
    py -3 -m venv .venv
)

REM Set environment variables
set PYTHONPATH=.
set BACKEND_PORT=%BACKEND_PORT%
set FRONTEND_PORT=%FRONTEND_PORT%

REM Start Backend
echo [BACKEND] Starting FastAPI server on port %BACKEND_PORT% ...
start "Backend" cmd /k "cd /d %CD% && set PYTHONPATH=. && set BACKEND_PORT=%BACKEND_PORT% && .venv\Scripts\activate.bat && uvicorn victor_video_translate.web.app:app --host 0.0.0.0 --port %BACKEND_PORT% --reload"

REM Wait for backend to start
echo [WAIT] Waiting for backend to start...
timeout /t 5 /nobreak >nul

REM Start Frontend (if frontend folder exists)
if exist "frontend" (
    echo [FRONTEND] Starting Vite dev server on port %FRONTEND_PORT% ...
    start "Frontend" cmd /k "cd /d %CD%\frontend && npm install && npm run dev -- --host 0.0.0.0 --port %FRONTEND_PORT% --strictPort"
    
    REM Wait for frontend to start
    timeout /t 3 /nobreak >nul
    
    REM Open browser to frontend
    echo [BROWSER] Opening frontend in browser...
    start "" http://localhost:%FRONTEND_PORT%
) else (
    echo [INFO] Frontend folder not found. Opening backend only.
    start "" http://localhost:%BACKEND_PORT%
)

echo.
echo ✅ Started VICTOR Video Translate
echo    Backend:  http://localhost:%BACKEND_PORT%
if exist "frontend" (
    echo    Frontend: http://localhost:%FRONTEND_PORT%
)
echo.
echo ℹ️ Usage:
echo    start.bat           - Start with default ports
echo    start.bat port 3000 - Use custom ports (backend:3000, frontend:3001)
echo.
echo Press any key to close this window...
pause
endlocal
