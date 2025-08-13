@echo off
setlocal ENABLEEXTENSIONS
chcp 65001 >nul
title GPT5 Video Translate - Starter

REM Function to find and launch Chrome
set "CHROME_PATH="
if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" (
    set "CHROME_PATH=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
) else if exist "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" (
    set "CHROME_PATH=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
) else if exist "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe" (
    set "CHROME_PATH=%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"
)

echo ==================================================
echo  Starting GPT5 Video Translate (Backend+Frontend)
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
echo [BACKEND] Launching FastAPI server on 0.0.0.0:8000 ...
start "Backend" cmd /k "cd /d %CD% && set PYTHONPATH=. && .venv\Scripts\activate.bat && uvicorn gpt5_video_translate.web.app:app --host 0.0.0.0 --port 8000 --reload"

REM Small wait to let backend boot
timeout /t 2 /nobreak >nul

REM Open Backend UI as the primary entry point in Chrome
if defined CHROME_PATH (
    echo [BROWSER] Opening Backend in Google Chrome...
    start "" "%CHROME_PATH%" http://127.0.0.1:8000/
) else (
    echo [BROWSER] Chrome not found, using default browser...
    start "" http://127.0.0.1:8000/
)

REM Start Frontend (Vite) by default, unless "backend-only" is specified
if /I NOT "%1"=="backend-only" (
  echo [FRONTEND] Launching Vite dev server at http://localhost:5960 ...
  if exist "frontend" (
    start "Frontend" cmd /k "cd /d %CD%\frontend && npm install && npm run dev -- --host 0.0.0.0 --port 5960"
    REM Wait for frontend to start before opening browser
    timeout /t 5 /nobreak >nul
    if defined CHROME_PATH (
      echo [BROWSER] Opening Frontend in Google Chrome...
      start "" "%CHROME_PATH%" http://localhost:5960/
    ) else (
      echo [BROWSER] Chrome not found, using default browser...
      start "" http://localhost:5960/
    )
  ) else (
    echo [WARN] frontend folder not found. Skipping Vite dev server.
  )
) else (
  echo [INFO] Running in backend-only mode. Skipping Frontend.
)

echo.
echo ✅ Started.
echo    Backend:  http://127.0.0.1:8000
if /I NOT "%1"=="backend-only" (
    echo    Frontend: http://localhost:5960
)
if defined CHROME_PATH (
    echo    Browser:  Google Chrome ^(Auto-launched^)
) else (
    echo    Browser:  Default Browser ^(Chrome not found^)
)
echo.
echo Close this window to stop watching status. The servers run in their own windows.
echo.
pause
endlocal
