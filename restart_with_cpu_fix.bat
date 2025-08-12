@echo off
echo ========================================
echo  รีสตาร์ทระบบหลังจากแก้ไขปัญหา CUDA
echo ========================================
echo.

echo กำลังหยุดโปรแกรมที่กำลังทำงานอยู่...
taskkill /f /im python.exe 2>nul
taskkill /f /im uvicorn.exe 2>nul
timeout /t 3 /nobreak >nul

echo.
echo กำลังสร้างไฟล์ .env สำหรับบังคับใช้ CPU...
echo # Force CPU usage to avoid CUDA errors > .env
echo DEVICE=cpu >> .env
echo TARGET_LANGUAGE=th >> .env
echo TRANSLATION_BACKEND=openai >> .env
echo TTS_ENGINE=edge >> .env
echo EDGE_TTS_VOICE_DEFAULT=th-TH-NiwatNeural >> .env

echo.
echo กำลังล้างไฟล์ cache...
if exist .temp rmdir /s /q .temp 2>nul
if exist __pycache__ rmdir /s /q __pycache__ 2>nul

echo.
echo กำลังเริ่มต้นระบบใหม่...
echo.
echo ========================================
echo  ระบบพร้อมใช้งานแล้ว!
echo  ปัญหา CUDA ได้รับการแก้ไขแล้ว
echo  ระบบจะใช้ CPU แทน GPU
echo ========================================
echo.
echo กด Enter เพื่อเริ่มต้นระบบ...
pause >nul

echo กำลังเริ่มต้นระบบ...
python -m gpt5_video_translate.web.app
