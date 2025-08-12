@echo off
echo Starting GPT5 Video Translate...

REM Activate virtual environment
call .venv\Scripts\activate.bat

REM Start the web application
python -m gpt5_video_translate.web.app

pause
