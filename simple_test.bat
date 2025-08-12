@echo off
echo Testing Python environment...

REM Activate virtual environment
call .venv\Scripts\activate.bat

REM Test Python
python --version
echo.

REM Test faster_whisper import
python -c "import faster_whisper; print('faster_whisper: OK')"

REM Test other imports
python -c "import fastapi; print('fastapi: OK')"
python -c "import openai; print('openai: OK')"

pause
