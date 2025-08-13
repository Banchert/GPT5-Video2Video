@echo off
cd /d "%~dp0"

echo Starting GPT5 Video Translate...

REM Activate virtual environment
if exist ".venv\Scripts\activate.bat" (
  call ".venv\Scripts\activate.bat"
) else (
  echo Creating virtual environment...
  py -3 -m venv .venv
  call ".venv\Scripts\activate.bat"
)

REM Set mode
set MODE=%1
if "%MODE%"=="" set MODE=web

echo Mode: %MODE%

REM Start Backend
echo Starting Backend...
start "Backend" cmd /k "cd /d %CD% && .venv\Scripts\activate.bat && set PYTHONPATH=. && uvicorn gpt5_video_translate.web.app:app --host 127.0.0.1 --port 8001 --reload"

REM Wait for backend
timeout /t 3 /nobreak >nul

REM Start Frontend if dev mode
if /I "%MODE%"=="dev" (
  echo Starting Frontend...
  if exist "frontend" (
    start "Frontend" cmd /k "cd /d %CD%\frontend && npm install && npm run dev"
  )
)

echo.
echo URLs:
echo Backend: http://127.0.0.1:8001
echo Settings: http://127.0.0.1:8001/settings
echo Frontend: http://localhost:5173
echo.

REM Open URLs
if /I "%MODE%"=="dev" (
  start "" http://localhost:5173
  timeout /t 2 /nobreak >nul
  start "" http://127.0.0.1:8001/settings
) else (
  start "" http://127.0.0.1:8001
)

echo Ready!
pause