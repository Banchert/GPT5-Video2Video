@echo off
setlocal
chcp 65001 >nul
title GPT5 Video Translate - Starter

echo ==================================================
echo  🚀 Starting GPT5 Video Translate (Backend+Frontend)
echo ==================================================
echo.

REM Go to project root (this script's directory)
cd /d "%~dp0"

REM Ensure Python venv is available
if not exist ".venv\Scripts\activate.bat" (
  echo [INFO] Creating virtual environment .venv ...
  py -3 -m venv .venv
)

REM Start Backend (Uvicorn) in a new CMD window
echo [BACKEND] Launching FastAPI server at http://127.0.0.1:8000 ...
start "Backend" cmd /k "cd /d %CD% && set PYTHONPATH=. && .venv\Scripts\activate.bat && uvicorn gpt5_video_translate.web.app:app --host 127.0.0.1 --port 8000 --reload"

REM Small wait to let backend boot
timeout /t 2 /nobreak >nul

REM Open Backend UI as the primary entry point
start "" http://127.0.0.1:8000/

REM Optionally start Frontend (Vite) only in DEV mode
if /I "%1"=="dev" (
  echo [FRONTEND] Launching Vite dev server at http://localhost:5173 ...
  if exist "frontend" (
    start "Frontend" cmd /k "cd /d %CD%\frontend && npm install && npm run dev"
    start "" http://localhost:5173/
  ) else (
    echo [WARN] frontend folder not found. Skipping Vite dev server.
  )
)

echo.
echo ✅ Started.
echo    Backend:  http://127.0.0.1:8000
echo    Frontend: http://localhost:5173
echo.
echo Close this window to stop watching status. The servers run in their own windows.
echo.
pause
endlocal
