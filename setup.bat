@echo off
echo 🚀 GPT5 Video Translate Setup
echo ========================================

echo.
echo � Setting up Python virtual environment...
python -m venv .venv

if %ERRORLEVEL% neq 0 (
    echo ❌ Failed to create virtual environment
    echo 💡 Make sure Python is installed and in PATH
    pause
    exit /b 1
)

echo.
echo ⚡ Activating virtual environment...
call .venv\Scripts\activate.bat

echo.
echo �📦 Upgrading pip...
python -m pip install --upgrade pip

echo.
echo 📦 Installing Python dependencies...
pip install -r requirements.txt

if %ERRORLEVEL% neq 0 (
    echo ❌ Failed to install Python dependencies
    echo 💡 Try running install_deps.bat manually
    pause
    exit /b 1
)

echo.
echo 📦 Installing frontend dependencies...
cd frontend
npm install

if %ERRORLEVEL% neq 0 (
    echo ❌ Failed to install frontend dependencies
    pause
    exit /b 1
)

cd ..

echo.
echo 📁 Creating directories...
if not exist ".temp" mkdir .temp
if not exist "outputs" mkdir outputs
if not exist ".models" mkdir .models

echo.
echo ✅ Testing Python imports...
call .venv\Scripts\activate.bat
python -c "import faster_whisper; print('✅ faster_whisper OK')"
python -c "import fastapi; print('✅ fastapi OK')"
python -c "import openai; print('✅ openai OK')" 2>nul

echo.
echo 🎉 Setup completed successfully!
echo.
echo 📋 Next steps:
echo 1. Edit .env file with your API keys
echo 2. Run start.bat to start both servers
echo.
pause
