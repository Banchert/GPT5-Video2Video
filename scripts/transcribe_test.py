import os
import sys
import time
import json
import socket
import threading
from pathlib import Path

import requests


def start_simple_http_server(serve_dir: Path, host: str = "127.0.0.1", port: int = 0) -> tuple[str, int, threading.Thread]:
    """Start a simple HTTP server in a background thread serving files from serve_dir.
    Returns (host, port, thread). Port 0 selects a free port automatically.
    """
    import http.server
    import socketserver

    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, format, *args):
            return

    # Change working directory for the handler context only
    Handler = QuietHandler
    httpd = socketserver.TCPServer((host, port), Handler, bind_and_activate=False)
    httpd.allow_reuse_address = True
    httpd.server_bind()
    httpd.server_activate()

    # Switch CWD so the handler serves from serve_dir
    cwd_before = os.getcwd()
    os.chdir(str(serve_dir))

    def _serve():
        try:
            httpd.serve_forever()
        finally:
            httpd.server_close()
            os.chdir(cwd_before)

    t = threading.Thread(target=_serve, daemon=True)
    t.start()
    host, port = httpd.server_address
    return host, port, t


def ensure_model(model_name: str = "medium", device: str = "cpu"):
    from faster_whisper import WhisperModel
    # The first initialization will download the model if needed
    return WhisperModel(model_name, device=device)


def transcribe_file(model, audio_path: str, beam_size: int = 5, vad_filter: bool = True):
    segments, info = model.transcribe(
        audio_path,
        beam_size=beam_size,
        vad_filter=vad_filter,
        language=None,
        word_timestamps=True,
    )
    out_segments = []
    for seg in segments:
        out_segments.append({
            "start": float(seg.start),
            "end": float(seg.end),
            "text": seg.text.strip(),
            "words": [
                {
                    "word": w.word,
                    "start": float(w.start if w.start is not None else seg.start),
                    "end": float(w.end if w.end is not None else seg.end),
                }
                for w in (seg.words or [])
            ],
        })
    return {
        "language": info.language,
        "language_probability": float(info.language_probability or 0.0),
        "segments": out_segments,
        "text_preview": "\n".join(s["text"] for s in out_segments[:10]),
    }


def save_result(out_dir: Path, name: str, result: dict):
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{name}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / f"{name}.txt").write_text("\n".join(s["text"] for s in result["segments"]), encoding="utf-8")


def generate_thai_tts(text: str, out_path: Path, voice: str = "th-TH-NiwatNeural"):
    import asyncio
    import edge_tts

    async def _run():
        communicate = edge_tts.Communicate(text=text, voice=voice)
        await communicate.save(str(out_path))

    asyncio.run(_run())


def download_file(url: str, out_path: Path):
    with requests.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        with open(out_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)
    return out_path


def main():
    root = Path.cwd()
    work = root / ".temp" / "transcribe_test"
    audio_dir = work / "audio"
    result_dir = work / "results"
    audio_dir.mkdir(parents=True, exist_ok=True)
    result_dir.mkdir(parents=True, exist_ok=True)

    # 1) Try external English sample; if network fails, fall back to TTS
    eng_path = audio_dir / "english_sample.wav"
    tried_external = False
    try:
        eng_url = "https://file-examples.com/storage/fe3f3013b1cfd4f5d3fe02d/2017/11/file_example_WAV_1MG.wav"
        print(f"Downloading EN sample: {eng_url}")
        download_file(eng_url, eng_path)
        tried_external = True
    except Exception as e:
        print(f"External EN download failed, using TTS fallback: {e}")
        generate_thai_tts(
            text="Hello, this is an English speech transcription test. The system should detect English correctly.",
            out_path=eng_path,
            voice="en-US-GuyNeural",
        )

    # 2) Generate a Thai sample via Edge TTS (tests Thai accuracy)
    thai_text = "สวัสดีครับ นี่คือการทดสอบการถอดเสียงภาษาไทย ระบบควรตรวจจับภาษาไทยได้ถูกต้อง"
    thai_local_path = audio_dir / "thai_tts.wav"
    print("Generating TH sample via Edge TTS ...")
    generate_thai_tts(thai_text, thai_local_path)

    # 3) Serve directory locally and re-download via URL to test URL pipeline
    print("Starting local HTTP server for URL download test ...")
    host, port, _t = start_simple_http_server(audio_dir)
    time.sleep(0.3)
    # Thai via URL
    thai_url = f"http://{host}:{port}/{thai_local_path.name}"
    thai_dl_path = audio_dir / "thai_from_url.wav"
    print(f"Downloading TH sample via URL: {thai_url}")
    download_file(thai_url, thai_dl_path)
    # English via URL
    eng_url_local = f"http://{host}:{port}/{eng_path.name}"
    eng_dl_path = audio_dir / "english_from_url.wav"
    print(f"Downloading EN sample via URL: {eng_url_local}")
    download_file(eng_url_local, eng_dl_path)

    # 4) Initialize model
    device = os.getenv("DEVICE", "cpu")
    print(f"Initializing faster-whisper model on device={device} ...")
    model = ensure_model("medium", device=device)

    # 5) Transcribe all samples
    tests = [
        ("english_local", str(eng_path)),
        ("english_url", str(eng_dl_path)),
        ("thai_local", str(thai_local_path)),
        ("thai_url", str(thai_dl_path)),
    ]

    summary = []
    for name, path in tests:
        print(f"Transcribing: {name} -> {path}")
        try:
            result = transcribe_file(model, path)
            save_result(result_dir, name, result)
            summary.append({
                "name": name,
                "path": path,
                "language": result["language"],
                "language_probability": result["language_probability"],
                "text_preview": result["text_preview"],
            })
            print(f"  Detected language: {result['language']} (p={result['language_probability']:.2f})")
            print(f"  Preview: {result['text_preview'][:120].replace('\n',' ')}")
        except Exception as e:
            print(f"  ERROR: {e}")
            summary.append({"name": name, "path": path, "error": str(e)})

    (result_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nResults saved to: {result_dir}")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()


