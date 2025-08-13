@echo off
title GPT5 Video Translate Server
cls

echo.
echo ====================================================
echo   🚀 GPT5 Video Translation Server (Production)
echo ====================================================
echo.

REM Change to script directory
cd /d "%~dp0"

REM Kill any existing python processes
echo 🔄 หยุด server เก่า (ถ้ามี)...
tasklist /fi "imagename eq python.exe" 2>nul | find /i "python.exe" >nul
if %ERRORLEVEL%==0 (
    taskkill /f /im python.exe >nul 2>&1
    timeout /t 2 >nul
)

REM Set environment variables for GPU optimization
echo ⚙️ ตั้งค่า GPU และ environment...
set CUDA_VISIBLE_DEVICES=0
set CUDA_DEVICE_ORDER=PCI_BUS_ID
set PYTORCH_CUDA_ALLOC_CONF=max_split_size_mb:128
set OMP_NUM_THREADS=4
set MKL_NUM_THREADS=4
set TOKENIZERS_PARALLELISM=false
set SUPPRESS_DIARIZATION_WARNING=true

REM Suppress warnings
set PYTHONWARNINGS=ignore::UserWarning,ignore::FutureWarning,ignore::DeprecationWarning

REM Set cache directories (use HF_HOME instead of deprecated TRANSFORMERS_CACHE)
set WHISPER_CACHE_DIR=.cache\whisper
set HF_HOME=.cache\huggingface

REM Create cache directories
if not exist .cache mkdir .cache
if not exist .cache\whisper mkdir .cache\whisper
if not exist .cache\huggingface mkdir .cache\huggingface

echo ✅ การตั้งค่าเสร็จสิ้น
echo 🎮 GPU: RTX 4090 D พร้อมใช้งาน
echo 💾 Cache: .cache\
echo.

echo 🔥 เริ่มต้น server...
echo 📡 Server จะรันที่: http://localhost:8001
echo 🌐 เปิด browser ไปที่ URL ข้างต้นเมื่อเห็นข้อความ "Application startup complete"
echo.
echo 💡 กด Ctrl+C เพื่อหยุด server
echo.

REM Start the server (without --reload flag = stable mode)
python -m uvicorn gpt5_video_translate.web.app:app --host 0.0.0.0 --port 8001 --log-level warning

echo.
echo 🔚 Server หยุดทำงานแล้ว
pause
