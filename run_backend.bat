@echo off
setlocal
chcp 65001 >nul
title GPT5 Video Translate - Backend
echo ==========================================
echo  🚀 Starting Backend (FastAPI + Uvicorn)
echo ==========================================
echo.
cd /d "%~dp0"

if not exist ".venv\Scripts\activate.bat" (
  echo [INFO] Creating virtual environment .venv ...
  py -3 -m venv .venv
)

call .venv\Scripts\activate.bat
echo [CHECK] Verifying backend dependencies ...
python -c "import fastapi, uvicorn, rq, redis, multipart, psutil, cryptography" >nul 2>&1
if errorlevel 1 (
  echo [INFO] Installing backend dependencies ...
  python -m pip install --upgrade pip
  pip install -r requirements-mvp.txt
)
set PYTHONPATH=.
echo Backend: http://127.0.0.1:8000
uvicorn gpt5_video_translate.web.app:app --host 127.0.0.1 --port 8000 --reload

endlocal
