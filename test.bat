@echo off
echo 🧪 Testing GPT5 Video Translate Installation
echo ========================================

echo.
echo 🐍 Activating virtual environment...
call .venv\Scripts\activate.bat

echo.
echo 🔍 Testing Python imports...
python -c "
try:
    import faster_whisper
    print('✅ faster_whisper - OK')
except ImportError as e:
    print('❌ faster_whisper - MISSING')
    print('   Error:', e)
"

python -c "
try:
    import openai
    print('✅ openai - OK')
except ImportError as e:
    print('❌ openai - MISSING')
    print('   Error:', e)
"

python -c "
try:
    import fastapi
    print('✅ fastapi - OK')
except ImportError as e:
    print('❌ fastapi - MISSING')
    print('   Error:', e)
"

python -c "
try:
    import uvicorn
    print('✅ uvicorn - OK')
except ImportError as e:
    print('❌ uvicorn - MISSING')
    print('   Error:', e)
"

python -c "
try:
    import google.generativeai
    print('✅ google-generativeai - OK')
except ImportError as e:
    print('❌ google-generativeai - MISSING')
    print('   Error:', e)
"

echo.
echo 🌐 Testing web modules...
python -c "
try:
    from gpt5_video_translate.config import Config
    print('✅ Config - OK')
except ImportError as e:
    print('❌ Config - MISSING')
    print('   Error:', e)
"

python -c "
try:
    from gpt5_video_translate.asr.whisper_asr import transcribe
    print('✅ ASR Module - OK')
except ImportError as e:
    print('❌ ASR Module - MISSING')  
    print('   Error:', e)
"

echo.
echo 📁 Checking directories...
if exist ".temp" (echo ✅ .temp directory exists) else (echo ❌ .temp directory missing)
if exist "outputs" (echo ✅ outputs directory exists) else (echo ❌ outputs directory missing)
if exist ".models" (echo ✅ .models directory exists) else (echo ❌ .models directory missing)

echo.
echo 🔑 Checking .env file...
if exist ".env" (echo ✅ .env file exists) else (echo ❌ .env file missing)

echo.
echo 📦 Frontend check...
if exist "frontend\node_modules" (echo ✅ Frontend dependencies installed) else (echo ❌ Frontend dependencies missing - run: cd frontend && npm install)

echo.
echo 🎯 Test completed!
pause
