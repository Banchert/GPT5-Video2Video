# 🎬 GPT5 Video Translate

> แปลวิดีโอและสร้างเสียงพากย์อัตโนมัติด้วย AI - ใช้งานง่าย ได้ผลลัพธ์คุณภาพสูง

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![React](https://img.shields.io/badge/React-18+-61dafb.svg)](https://reactjs.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-Latest-green.svg)](https://fastapi.tiangolo.com)

## ✨ Features

- 🎯 **แปลภาษาอัตโนมัติ** - รองรับหลายภาษา (ไทย, อังกฤษ, จีน, ญี่ปุ่น, เกาหลี, ฯลฯ)
- 🤖 **หลาย AI Models** - OpenAI GPT, Google Gemini, OpenRouter (GPT-4, Claude, Llama)
- 🎵 **TTS พากย์เสียง** - สังเคราะห์เสียงพากย์อัตโนมัติด้วย Edge TTS
- 🗣️ **Speaker Diarization** - แยกผู้พูดหลายคนได้
- 📱 **UI สวยงาม** - Modern React UI พร้อม Animations
- 🌐 **รองรับหลายแหล่ง** - YouTube, ไฟล์วิดีโอ, URL ต่างๆ
- 📄 **Export Subtitles** - ไฟล์ SRT สำหรับคำบรรยาย

## 🚀 Quick Start

### 1. ติดตั้งระบบ

**Windows (แนะนำ):**
```cmd
# รันไฟล์ setup ใหม่
.\start.bat dev
```
- Validate file size and duration with `ffprobe`
- Language detection and ASR via `faster-whisper`
- Optional translation via OpenAI API (context-aware). Fallback: copy original text if no API key
- TTS via Edge TTS (fast/free); speaker-to-voice mapping
- Re-time synthesized audio to match original segment timestamps; remux back into the video using FFmpeg
- Chunk processing (configurable chunk duration)
- Rich progress and logging; automatic temp cleanup

## Planned/optional (stubs included)
- SeamlessM4T / NLLB translation
- Pyannote-based speaker diarization and attribute heuristics
- Advanced segmentation using GPT/Gemini
- Background music preservation and multi-track output

## Requirements
- Python 3.10
- FFmpeg in PATH (`ffmpeg`, `ffprobe`). Windows users can install from https://www.gyan.dev/ffmpeg/ or via `choco install ffmpeg`.

## Install
```bash
python -m venv .venv
. .venv/Scripts/activate  # Windows PowerShell: . .venv/Scripts/Activate.ps1
pip install -r requirements-mvp.txt
```

## Environment
Copy `.env.example` to `.env` and edit as needed.

- `OPENAI_API_KEY`: optional, for high-quality translation
- `TARGET_LANGUAGE`: default target language (e.g., `th`, `en`)
- `CHUNK_SECONDS`: chunk size (default 300)
- `MAX_FILE_MB` / `MAX_DURATION_MIN`: validation limits
- `EDGE_TTS_VOICE_DEFAULT`: default Edge TTS voice (e.g., `th-TH-NiwatNeural`)
- `HUGGINGFACE_TOKEN`: optional for diarization (not required for MVP)

## Usage
```bash
python -m gpt5_video_translate process "<input_file_or_url>" --target-language th --keep-music false
```

Common options:
- `--target-language/-t`: ISO code of target language (e.g., `th`, `en`, `zh`)
- `--tts-engine`: `edge` (default) or `openai` (stub)
- `--diarization/--no-diarization`: enable diarization (requires Hugging Face models; stub by default)
- `--keep-music`: try to preserve/mix original music (basic mix in MVP)
- `--output`: explicit output path

## Notes
- If OpenAI API key is not set, translation falls back to source text.
- For large files, chunks are processed sequentially to control memory. Temporary files are cleaned up at the end.

## Example
```bash
python -m gpt5_video_translate process \
  "https://www.youtube.com/watch?v=dQw4w9WgXcQ" \
  -t th \
  --tts-engine edge \
  --no-diarization
```

## License
MIT 

## Web UI
- Start API: `StartWeb.bat` (opens http://localhost:8000)
- Start Worker: `StartWorker.bat`
- Redis: install locally or run via Docker (recommended):
  ```bash
  docker run -p 6379:6379 --name redis -d redis:7-alpine
  ```
- Set `REDIS_URL` in environment if using non-default: `redis://localhost:6379/0`

Notes:
- Web UI supports URL/file input, target language, API key (stored in browser if chosen), real-time status, transcript preview, and result download.
- For production, use the provided RQ worker and Redis to process jobs off the API thread. 

