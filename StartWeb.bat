@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

REM Ensure venv exists
if not exist ".venv\Scripts\activate.bat" (
  echo [INFO] Creating virtual environment .venv ...
  py -3 -m venv .venv
)
call ".venv\Scripts\activate.bat"

REM Ensure backend deps (install if missing)
python -c "import fastapi, uvicorn, rq, redis, multipart, psutil, cryptography" >nul 2>&1
if errorlevel 1 (
  echo [INFO] Installing backend dependencies (this may take a while)...
  python -m pip install --upgrade pip
  pip install -r requirements-mvp.txt
)

REM Check FFmpeg in PATH
where ffmpeg >nul 2>&1
if errorlevel 1 (
  echo [WARN] FFmpeg not found in PATH. Install from: https://www.gyan.dev/ffmpeg/
)

REM Usage: StartWeb.bat [cli|web]
set MODE=%1
if "%MODE%"=="" set MODE=web

if /I "%MODE%"=="cli" (
  echo Running CLI mode...
  shift
  set PYTHONPATH=.
  python -m gpt5_video_translate %*
  goto :eof
)

REM WEB MODE
REM Start worker (optional)
start "Worker" cmd /k "cd /d %CD% && .venv\Scripts\activate.bat && set PYTHONPATH=. && python worker_rq.py"

REM Start API (serves main UI at http://127.0.0.1:8000/)
start "API" cmd /k "cd /d %CD% && .venv\Scripts\activate.bat && set PYTHONPATH=. && uvicorn gpt5_video_translate.web.app:app --host 127.0.0.1 --port 8000 --reload"

REM Default open backend UI as the main page
start "" http://127.0.0.1:8000/

REM In dev mode, also run Vite frontend (optional)
if /I "%MODE%"=="dev" (
  if exist "frontend" (
    start "Frontend" cmd /k "cd /d %CD%\frontend && npm install && npm run dev"
    start "" http://localhost:5173/
  )
)

endlocal