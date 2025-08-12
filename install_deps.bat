@echo off
echo 🔧 Installing Python Dependencies...
echo ========================================

echo.
echo 📍 Activating virtual environment...
call .venv\Scripts\activate.bat

echo.
echo 📦 Installing core packages...
pip install --upgrade pip

echo.
echo 🚀 Installing faster-whisper...
pip install faster-whisper==1.0.3

echo.
echo 🤖 Installing AI packages...
pip install openai>=1.30.0
pip install google-generativeai>=0.3.0

echo.
echo 🌐 Installing FastAPI and web packages...
pip install fastapi>=0.104.0
pip install uvicorn>=0.24.0
pip install python-multipart>=0.0.6

echo.
echo 📊 Installing audio/video packages...
pip install pydub==0.25.1
pip install soundfile==0.12.1
pip install ffmpeg-python==0.2.0
pip install yt-dlp==2024.07.07

echo.
echo 🎵 Installing TTS packages...
pip install edge-tts==6.1.14

echo.
echo 📋 Installing utility packages...
pip install typer==0.12.3
pip install rich==13.7.1
pip install python-dotenv==1.0.1
pip install cryptography>=3.4.8
pip install numpy>=1.23

echo.
echo ✅ Testing imports...
python -c "import faster_whisper; print('✅ faster_whisper OK')"
python -c "import openai; print('✅ openai OK')" 2>nul
python -c "import fastapi; print('✅ fastapi OK')"
python -c "import uvicorn; print('✅ uvicorn OK')"

echo.
echo 🎉 Installation completed!
echo.
pause
