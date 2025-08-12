@echo off
echo Fixing CUDA issues by forcing CPU usage...
echo.

REM Create .env file to force CPU usage
echo # Force CPU usage to avoid CUDA errors > .env
echo DEVICE=cpu >> .env
echo TARGET_LANGUAGE=th >> .env
echo TRANSLATION_BACKEND=openai >> .env
echo TTS_ENGINE=edge >> .env
echo EDGE_TTS_VOICE_DEFAULT=th-TH-NiwatNeural >> .env

echo .env file created successfully!
echo.
echo Now you can run your application without CUDA errors.
echo The system will use CPU instead of GPU.
echo.
pause
