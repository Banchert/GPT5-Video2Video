@echo off
echo ========================================
echo GPT5 Video Translate - Fix Python 3.13
echo ========================================
echo.

echo [1/5] Deactivating virtual environment...
call .venv\Scripts\deactivate.bat 2>nul
echo.

echo [2/5] Removing existing virtual environment...
if exist .venv (
    echo Removing .venv directory...
    rmdir /s /q .venv
    echo Virtual environment removed.
) else (
    echo No existing virtual environment found.
)
echo.

echo [3/5] Creating new virtual environment...
python -m venv .venv
if errorlevel 1 (
    echo Error: Failed to create virtual environment
    pause
    exit /b 1
)
echo Virtual environment created successfully.
echo.

echo [4/5] Activating virtual environment...
call .venv\Scripts\activate.bat
if errorlevel 1 (
    echo Error: Failed to activate virtual environment
    pause
    exit /b 1
)
echo Virtual environment activated.
echo.

echo [5/5] Installing Python 3.13 compatible dependencies...
echo Upgrading pip...
python -m pip install --upgrade pip

echo Installing core dependencies first...
pip install numpy soundfile python-dotenv requests

echo Installing web framework...
pip install fastapi uvicorn[standard] python-multipart

echo Installing pydantic...
pip install pydantic

echo Installing other dependencies...
pip install -r requirements-python313.txt

if errorlevel 1 (
    echo Error: Failed to install dependencies
    echo.
    echo Trying alternative approach...
    echo Installing packages one by one...
    
    pip install typer rich pydub edge-tts yt-dlp faster-whisper
    pip install openai google-generativeai cryptography ffmpeg-python
    pip install gdown librosa scikit-learn python-magic
    pip install redis rq SQLAlchemy psycopg2-binary boto3 transformers
    
    if errorlevel 1 (
        echo Error: Still failed to install dependencies
        pause
        exit /b 1
    )
)
echo.

echo ========================================
echo Dependencies installation completed!
echo ========================================
echo.
echo To start the application:
echo 1. Activate virtual environment: .venv\Scripts\activate.bat
echo 2. Run the application: python -m gpt5_video_translate
echo.
pause
