from __future__ import annotations
from fastapi import FastAPI, UploadFile, Form, BackgroundTasks, Response, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
import uuid
import shutil
import time
import os
import asyncio
import json
import traceback
import psutil
from cryptography.fernet import Fernet
from ..config import Config
from ..pipeline import run_pipeline
from .queue import get_queue, worker_run
from ..utils.ffmpeg import ensure_ffmpeg
from ..input_handler import get_input_handler, AudioQuality
from datetime import datetime

app = FastAPI(title="GPT5 Video Translate")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

JOBS: dict[str, dict] = {}

FERNET_KEY = os.getenv("FERNET_KEY", Fernet.generate_key())
fernet = Fernet(FERNET_KEY)


def _log(job_id: str, msg: str):
    job = JOBS.get(job_id)
    if job is None:
        return
    from datetime import datetime as _dt
    logs = job.setdefault("logs", [])
    ts = _dt.utcnow().strftime("%H:%M:%S")
    line = f"{ts} | {msg}"[:500]
    logs.append(line)
    # keep last 200 lines max
    if len(logs) > 200:
        del logs[:-200]


async def _count_edge_tts_voices() -> int:
    try:
        # Lazy import to avoid slowing startup if edge-tts missing network
        from edge_tts import VoicesManager  # type: ignore
        mgr = await VoicesManager.create()
        voices = await mgr.get_voices()
        return len(voices or [])
    except Exception:
        return 0


def _rvc_models_count() -> int:
    try:
        cfg = Config.load()
        # Heuristic locations
        candidates = [
            Path("rvc_models"),
            cfg.models_dir / "rvc",
            Path("models") / "rvc",
        ]
        for base in candidates:
            if base.exists():
                # Count folders/files that look like models
                return sum(1 for p in base.iterdir() if p.is_dir() or p.suffix in {".pth", ".index", ".onnx"})
    except Exception:
        pass
    return 0


def _progress_cb_factory(job_id: str):
    def _cb(stage: str, detail: str):
        job = JOBS.get(job_id)
        if job is not None:
            job["stage"] = stage
            job["detail"] = detail
            _log(job_id, f"stage={stage} detail={detail}")
    return _cb


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/system/summary")
async def system_summary():
    """สรุปสถานะระบบสำหรับโชว์ที่แดชบอร์ดหน้าแรก"""
    cfg = Config.load()
    # CPU / Memory
    cpu_count = psutil.cpu_count(logical=True) or 0
    cpu_percent = psutil.cpu_percent(interval=0.3)
    mem = psutil.virtual_memory()
    # Device/Backend
    device = cfg.device
    backend = cfg.translation_backend
    # TTS voices (Edge)
    tts_count = await _count_edge_tts_voices()
    # RVC models (heuristic)
    rvc_count = _rvc_models_count()
    # Jobs snapshot
    jobs_running = sum(1 for j in JOBS.values() if j.get("stage") not in ("done", "error"))
    jobs_total = len(JOBS)
    return {
        "device": device,
        "backend": backend,
        "cpu": {"count": cpu_count, "percent": cpu_percent},
        "memory": {"total": mem.total, "available": mem.available, "percent": mem.percent},
        "tts_models": tts_count,
        "rvc_models": rvc_count,
        "jobs": {"running": jobs_running, "total": jobs_total},
    }


@app.get("/favicon.ico")
async def favicon():
    return Response(content=b"", media_type="image/x-icon")


@app.get("/", response_class=HTMLResponse)
async def index():
    html = Path(__file__).with_name("index.html").read_text(encoding="utf-8")
    # Ensure Lao is visible in UI select even if cached older build is served somewhere else
    # (No-op here, UI already includes Lao option)
    return HTMLResponse(html)


@app.websocket("/ws/{job_id}")
async def websocket_endpoint(websocket: WebSocket, job_id: str):
    await websocket.accept()
    try:
        while True:
            data = JOBS.get(job_id, {})
            await websocket.send_json(data)
            await asyncio.sleep(1.0)
    except WebSocketDisconnect:
        return


@app.post("/submit")
async def submit(
    background_tasks: BackgroundTasks,
    url: str = Form(""),
    target_language: str = Form("th"),
    api_key: str = Form(""),
    translation_backend: str = Form("openai"),
    diarization: str = Form("False"),
    openrouter_model: str | None = Form(None),
    openai_model: str | None = Form(None),
    gemini_model: str | None = Form(None),
    processing_mode: str = Form("offline"),  # offline|online
    enable_audio_separation: str = Form("true"),
    demucs_model: str = Form("htdemucs"),
    music_level: str = Form("-18"),
    force_direct: str = Form("false"),  # new flag
    file: UploadFile | None = None,
):
    try:
        cfg = Config.load()
        cfg.target_language = target_language or cfg.target_language
        cfg.translation_backend = translation_backend or cfg.translation_backend
        cfg.enable_diarization = diarization.lower() == "true"
        cfg.processing_mode = processing_mode or cfg.processing_mode
        
        if translation_backend == "openrouter" and openrouter_model:
            cfg.openrouter_model = openrouter_model
        if translation_backend == "openai" and openai_model:
            cfg.openai_model = openai_model
        if translation_backend == "gemini" and gemini_model:
            cfg.gemini_model = gemini_model
        if api_key:
            if translation_backend == "gemini":
                cfg.gemini_api_key = api_key
            elif translation_backend == "openrouter":
                cfg.openrouter_api_key = api_key
            else:
                cfg.openai_api_key = api_key
        job_id = uuid.uuid4().hex
        work_dir = cfg.temp_dir / f"web_{job_id}"
        work_dir.mkdir(parents=True, exist_ok=True)
        
        # Use Enhanced Input Handler
        input_handler = get_input_handler(work_dir)
        
        if file and file.filename:
            # Process uploaded file
            dest = work_dir / file.filename
            with dest.open("wb") as f:
                shutil.copyfileobj(file.file, f)
            
            # Validate and process file
            is_valid, errors = input_handler.validate_file(dest)
            if not is_valid:
                return JSONResponse({"error": f"Invalid file: {'; '.join(errors)}"}, status_code=400)
            
            input_source = str(dest)
            _log(job_id, f"File uploaded: {file.filename}, size: {dest.stat().st_size} bytes")
            
        elif url:
            # Process URL input
            try:
                input_info = await input_handler.process_input(url, target_format="mp4")
                if input_info.error_message:
                    return JSONResponse({"error": f"URL processing failed: {input_info.error_message}"}, status_code=400)
                
                input_source = input_info.processed_path
                _log(job_id, f"URL processed: {url}, type: {input_info.input_type.value}, quality: {input_info.audio_quality.value}")
                
            except Exception as e:
                return JSONResponse({"error": f"URL processing error: {str(e)}"}, status_code=400)
        else:
            return JSONResponse({"error": "Provide file or URL"}, status_code=400)
        JOBS[job_id] = {"stage": "queued", "detail": "", "result": None, "logs": []}
        _log(job_id, f"created job backend={cfg.translation_backend} target={cfg.target_language}")
        # Force direct mode bypass queue
        if force_direct.lower() in ("1", "true", "yes"):  # DIRECT
            JOBS[job_id]["stage"] = "start"
            _log(job_id, "force_direct start")
            def _run_direct_force():
                cb = _progress_cb_factory(job_id)
                try:
                    out = run_pipeline(input_source, cfg, progress_cb=cb, job_id=job_id)
                    JOBS[job_id]["stage"] = "done"
                    JOBS[job_id]["result"] = str(out)
                    JOBS[job_id]["detail"] = ""
                    _log(job_id, "force_direct done")
                except Exception as ex:
                    JOBS[job_id]["stage"] = "error"
                    JOBS[job_id]["detail"] = f"DIRECT_FAIL: {str(ex)}"[:1200]
                    _log(job_id, f"force_direct error {ex}")
            background_tasks.add_task(_run_direct_force)
            return {"job_id": job_id, "mode": "direct"}
        # Try enqueue on Redis; fallback to direct execution if fails
        try:
            q = get_queue()
            _log(job_id, "enqueue try")
            cfg_dict = cfg.to_jsonable_dict()
            cfg_dict["temp_dir"] = str(cfg.temp_dir)
            rq_job = q.enqueue(worker_run, input_source, cfg_dict)
            def _poll_rq():
                watchdog_fired = False
                start_time = time.time()
                _log(job_id, f"poll_rq start id={rq_job.get_id()}")
                while True:
                    j = q.fetch_job(rq_job.get_id())
                    if not j:
                        JOBS[job_id]["stage"] = "error"
                        JOBS[job_id]["detail"] = "Job not found"
                        _log(job_id, "job not found in queue")
                        break
                    status = j.get_status(refresh=True)
                    if (not watchdog_fired) and (time.time() - start_time > 8) and status in ("queued", "deferred"):
                        watchdog_fired = True
                        JOBS[job_id]["stage"] = "start"
                        _log(job_id, "watchdog fired -> direct fallback")
                        def _run_direct_after_queue():
                            cb = _progress_cb_factory(job_id)
                            try:
                                out = run_pipeline(input_source, cfg, progress_cb=cb, job_id=job_id)
                                JOBS[job_id]["stage"] = "done"
                                JOBS[job_id]["result"] = str(out)
                                JOBS[job_id]["detail"] = ""
                                _log(job_id, "fallback direct done")
                            except Exception as ex:
                                JOBS[job_id]["stage"] = "error"
                                JOBS[job_id]["detail"] = f"FALLBACK_FAIL: {str(ex)}"[:1200]
                                _log(job_id, f"fallback direct error {ex}")
                        import threading
                        threading.Thread(target=_run_direct_after_queue, daemon=True).start()
                        break
                    if j.is_failed:
                        JOBS[job_id]["stage"] = "error"
                        JOBS[job_id]["detail"] = str(j.exc_info) if j.exc_info else "Unknown error"
                        _log(job_id, "rq job failed")
                        break
                    if j.result:
                        JOBS[job_id]["stage"] = "done"
                        JOBS[job_id]["detail"] = ""
                        JOBS[job_id]["result"] = j.result
                        _log(job_id, "rq job done")
                        break
                    time.sleep(1.5)
            background_tasks.add_task(_poll_rq)
        except Exception as e:
            JOBS[job_id]["stage"] = "start"
            _log(job_id, f"enqueue failed {e} -> direct")
            def _run_direct():
                cb = _progress_cb_factory(job_id)
                try:
                    out = run_pipeline(input_source, cfg, progress_cb=cb, job_id=job_id)
                    JOBS[job_id]["stage"] = "done"
                    JOBS[job_id]["result"] = str(out)
                    JOBS[job_id]["detail"] = ""
                    _log(job_id, "direct done")
                except Exception as ex:
                    JOBS[job_id]["stage"] = "error"
                    JOBS[job_id]["detail"] = f"DIRECT_FAIL: {str(ex)}"[:1200]
                    _log(job_id, f"direct error {ex}")
            background_tasks.add_task(_run_direct)
        return {"job_id": job_id, "mode": "queue"}
    except Exception as e:
        tb = traceback.format_exc(limit=5)
        return JSONResponse({"error": str(e), "trace": tb}, status_code=500)


@app.get("/status/{job_id}")
async def status(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        return JSONResponse({"error": "not found"}, status_code=404)
    return job


@app.get("/logs/{job_id}")
async def job_logs(job_id: str, limit: int = 200):
    """ดึง log ล่าสุดของงาน สำหรับ UI แผง Logs"""
    job = JOBS.get(job_id)
    if not job:
        return JSONResponse({"error": "not found"}, status_code=404)
    logs = job.get("logs", [])
    if not isinstance(logs, list):
        logs = [str(logs)]
    return {"logs": logs[-max(1, min(limit, 1000)):]}


@app.get("/download/{job_id}")
async def download(job_id: str):
    job = JOBS.get(job_id)
    if not job or not job.get("result"):
        return JSONResponse({"error": "not ready"}, status_code=404)
    path = Path(job["result"])  # type: ignore[index]
    if not path.exists():
        return JSONResponse({"error": "file missing"}, status_code=404)
    return FileResponse(str(path), filename=path.name)


@app.get("/artifacts/{job_id}")
async def artifacts(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        return JSONResponse({"error": "not found"}, status_code=404)
    cfg = Config.load()
    work = cfg.temp_dir / f"web_{job_id}"
    if not work.exists():
        return {"files": []}
    srt_files = [str(p) for p in work.glob("*.srt")]
    return {"files": srt_files}


@app.post("/set-api-key")
async def set_api_key(api_key: str = Form(...)):
    try:
        token = fernet.encrypt(api_key.encode("utf-8"))
        return {"status": "ok", "token": token.decode("utf-8")}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=400)


@app.post("/upload")
async def upload(file: UploadFile):
    cfg = Config.load()
    job_id = uuid.uuid4().hex
    work_dir = cfg.temp_dir / f"web_{job_id}"
    work_dir.mkdir(parents=True, exist_ok=True)
    dest = work_dir / file.filename
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    return {"file_id": f"{job_id}:{file.filename}", "path": str(dest)}


@app.get("/download/file/{job_and_name}")
async def download_by_id(job_and_name: str):
    cfg = Config.load()
    try:
        job_id, name = job_and_name.split(":", 1)
    except ValueError:
        return JSONResponse({"error": "bad id"}, status_code=400)
    path = cfg.temp_dir / f"web_{job_id}" / name
    if not path.exists():
        return JSONResponse({"error": "file missing"}, status_code=404)
    return FileResponse(str(path), filename=path.name)


@app.get("/audio/{job_id}")
async def audio_segment(job_id: str, start: float = 0.0, end: float = 0.0):
    cfg = Config.load()
    work = cfg.temp_dir / f"web_{job_id}"
    audio = work / "audio_16k_mono.wav"
    if not audio.exists():
        return JSONResponse({"error": "audio not ready"}, status_code=404)
    ensure_ffmpeg()
    import subprocess, tempfile
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
    tmp.close()
    dur = max(0.01, end - start) if end > start else 5.0
    cmd = [
        "ffmpeg","-y","-ss", f"{start}", "-t", f"{dur}", "-i", str(audio),
        "-ac","1","-ar","16000", tmp.name
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return FileResponse(tmp.name, media_type="audio/wav") 


@app.get("/models/openrouter")
async def list_openrouter_models():
    path = Path("openrouter_models.json")
    if not path.exists():
        return {"models": {}, "default_model": None}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data
    except Exception as e:
        return {"error": str(e)}


@app.get("/models/openai")
async def list_openai_models():
    # Static shortlist of commonly used OpenAI chat models for translation tasks
    models = {
        "default": "gpt-4o-mini",
        "list": [
            "gpt-4o-mini",
            "gpt-4o",
            "gpt-4.1-mini",
            "gpt-4.1",
            "o3-mini",
        ],
    }
    return models


@app.get("/models/gemini")
async def list_gemini_models():
    # Static shortlist; fetching from Google requires auth and is slower
    models = {
        "default": "gemini-pro",
        "list": [
            "gemini-pro",
            "gemini-1.5-flash",
            "gemini-1.5-pro",
        ],
    }
    return models


@app.get("/selftest")
async def selftest():
    tests = []
    def add(name, status, detail=""):
        tests.append({"name": name, "status": status, "detail": detail})
    # ffmpeg
    try:
        ensure_ffmpeg(); add("ffmpeg", "pass")
    except Exception as e:
        add("ffmpeg", "fail", str(e))
    # write permissions
    try:
        cfg = Config.load()
        p = cfg.temp_dir / "_selftest_write.txt"
        p.write_text("ok", encoding="utf-8"); p.unlink(missing_ok=True)
        add("write_permissions", "pass")
    except Exception as e:
        add("write_permissions", "fail", str(e))
    # redis
    try:
        q = get_queue(); q.connection.ping(); add("redis", "pass")
    except Exception as e:
        add("redis", "fail", str(e))
    # whisper model load
    try:
        from faster_whisper import WhisperModel
        WhisperModel("medium", device=cfg.device)
        add("whisper_model", "pass", "medium")
    except Exception as e:
        add("whisper_model", "fail", str(e))
    # backend key presence
    backend = cfg.translation_backend
    key_ok = True
    if backend == "openai" and not cfg.openai_api_key: key_ok = False
    if backend == "gemini" and not cfg.gemini_api_key: key_ok = False
    if backend == "openrouter" and not cfg.openrouter_api_key: key_ok = False
    add("backend_key", "pass" if key_ok else "fail", backend)
    overall = "pass" if all(t["status"] == "pass" for t in tests if t["name"] != "redis") else "fail"
    return {"tests": tests, "overall": overall, "timestamp": datetime.utcnow().isoformat()}


@app.get("/selftest/pipeline-dryrun")
async def selftest_pipeline():
    cfg = Config.load()
    tmp = cfg.temp_dir / "_dryrun"
    tmp.mkdir(parents=True, exist_ok=True)
    tone = tmp / "tone.wav"
    # generate 1s silent audio via ffmpeg
    try:
        ensure_ffmpeg()
        import subprocess
        subprocess.run(["ffmpeg","-y","-f","lavfi","-i","anullsrc=r=16000:cl=mono","-t","1","-q:a","9","-ac","1", str(tone)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        return {"error": f"audio_gen_fail:{e}"}
    # run partial pipeline (ASR+Translate only)
    try:
        from .queue import worker_run  # reuse
    except Exception:
        pass
    try:
        out = run_pipeline(str(tone), cfg, progress_cb=None)
        return {"result": str(out)}
    except Exception as e:
        return {"error": str(e)}


@app.get("/debug/jobs")
async def debug_jobs():
    return [{"job_id": jid, "stage": d.get("stage"), "detail": d.get("detail"), "logs_len": len(d.get("logs", []))} for jid, d in JOBS.items()]


@app.get("/debug/job/{job_id}")
async def debug_job(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        return JSONResponse({"error": "not found"}, status_code=404)
    return job


@app.post("/analyze-input")
async def analyze_input(
    file: UploadFile = None,
    url: str = Form("")
):
    """Analyze input file or URL for quality and compatibility"""
    try:
        cfg = Config.load()
        work_dir = cfg.temp_dir / f"analyze_{uuid.uuid4().hex}"
        work_dir.mkdir(parents=True, exist_ok=True)
        
        input_handler = get_input_handler(work_dir)
        
        if file and file.filename:
            # Analyze uploaded file
            dest = work_dir / file.filename
            with dest.open("wb") as f:
                shutil.copyfileobj(file.file, f)
            
            # Validate file
            is_valid, errors = input_handler.validate_file(dest)
            if not is_valid:
                return JSONResponse({"error": f"Invalid file: {'; '.join(errors)}"}, status_code=400)
            
            # Get format info
            format_info = input_handler._get_format_info(dest)
            
            # Analyze audio quality if applicable
            audio_quality = AudioQuality.UNKNOWN
            if input_handler._is_audio_video(dest):
                audio_quality = await input_handler._analyze_audio_quality(dest)
            
            result = {
                "file_name": file.filename,
                "file_size": dest.stat().st_size,
                "format_info": format_info,
                "audio_quality": audio_quality.value if audio_quality else "unknown",
                "is_valid": True,
                "errors": []
            }
            
        elif url:
            # Analyze URL
            try:
                input_info = await input_handler.process_input(url, target_format="mp4")
                if input_info.error_message:
                    return JSONResponse({"error": f"URL processing failed: {input_info.error_message}"}, status_code=400)
                
                result = {
                    "url": url,
                    "input_type": input_info.input_type.value,
                    "file_size": input_info.file_size,
                    "duration": input_info.duration,
                    "audio_quality": input_info.audio_quality.value,
                    "format_info": input_info.format_info,
                    "metadata": input_info.metadata,
                    "is_valid": True,
                    "errors": []
                }
                
            except Exception as e:
                return JSONResponse({"error": f"URL analysis failed: {str(e)}"}, status_code=400)
        else:
            return JSONResponse({"error": "Provide file or URL"}, status_code=400)
        
        # Cleanup
        try:
            input_handler.cleanup_temp_files()
        except:
            pass
            
        return result
        
    except Exception as e:
        tb = traceback.format_exc(limit=5)
        return JSONResponse({"error": str(e), "trace": tb}, status_code=500)


@app.get("/supported-formats")
async def get_supported_formats():
    """Get list of supported file formats"""
    cfg = Config.load()
    work_dir = cfg.temp_dir / "formats"
    input_handler = get_input_handler(work_dir)
    return input_handler.get_supported_formats()


@app.post("/cleanup/old-files")
async def cleanup_old_files(
    days_old: int = Form(7, description="ลบไฟล์ที่เก่ากว่า X วัน"),
    include_outputs: bool = Form(False, description="รวมไฟล์ผลลัพธ์ด้วย"),
    dry_run: bool = Form(True, description="ดูรายการไฟล์ที่จะลบก่อน (ไม่ลบจริง)")
):
    """ทำความสะอาดไฟล์การทำงานเก่าที่ไม่ใช้แล้ว"""
    try:
        cfg = Config.load()
        temp_dir = cfg.temp_dir
        outputs_dir = cfg.output_dir
        
        from datetime import datetime, timedelta
        cutoff_time = datetime.now() - timedelta(days=days_old)
        
        files_to_delete = []
        total_size = 0
        
        # Scan temp directory
        if temp_dir.exists():
            for item in temp_dir.iterdir():
                if item.is_dir():
                    # Check if directory is old enough
                    try:
                        mtime = datetime.fromtimestamp(item.stat().st_mtime)
                        if mtime < cutoff_time:
                            dir_size = sum(f.stat().st_size for f in item.rglob('*') if f.is_file())
                            files_to_delete.append({
                                "path": str(item),
                                "type": "directory",
                                "size": dir_size,
                                "modified": mtime.isoformat(),
                                "age_days": (datetime.now() - mtime).days
                            })
                            total_size += dir_size
                    except Exception as e:
                        _log("cleanup", f"Error checking {item}: {e}")
        
        # Scan outputs directory if requested
        if include_outputs and outputs_dir.exists():
            for item in outputs_dir.iterdir():
                if item.is_file():
                    try:
                        mtime = datetime.fromtimestamp(item.stat().st_mtime)
                        if mtime < cutoff_time:
                            files_to_delete.append({
                                "path": str(item),
                                "type": "file",
                                "size": item.stat().st_size,
                                "modified": mtime.isoformat(),
                                "age_days": (datetime.now() - mtime).days
                            })
                            total_size += item.stat().st_size
                    except Exception as e:
                        _log("cleanup", f"Error checking {item}: {e}")
        
        # Sort by age (oldest first)
        files_to_delete.sort(key=lambda x: x["age_days"], reverse=True)
        
        if dry_run:
            return {
                "action": "dry_run",
                "files_found": len(files_to_delete),
                "total_size_bytes": total_size,
                "total_size_mb": round(total_size / (1024 * 1024), 2),
                "files": files_to_delete,
                "message": f"พบไฟล์เก่า {len(files_to_delete)} รายการ (ขนาดรวม {round(total_size / (1024 * 1024), 2)} MB)"
            }
        
        # Actually delete files
        deleted_count = 0
        deleted_size = 0
        errors = []
        
        for file_info in files_to_delete:
            try:
                path = Path(file_info["path"])
                if path.is_dir():
                    shutil.rmtree(path)
                else:
                    path.unlink()
                deleted_count += 1
                deleted_size += file_info["size"]
            except Exception as e:
                errors.append(f"Error deleting {file_info['path']}: {e}")
        
        return {
            "action": "deleted",
            "deleted_count": deleted_count,
            "deleted_size_bytes": deleted_size,
            "deleted_size_mb": round(deleted_size / (1024 * 1024), 2),
            "errors": errors,
            "message": f"ลบไฟล์สำเร็จ {deleted_count} รายการ (ขนาดรวม {round(deleted_size / (1024 * 1024), 2)} MB)"
        }
        
    except Exception as e:
        tb = traceback.format_exc(limit=5)
        return JSONResponse({"error": str(e), "trace": tb}, status_code=500)


@app.get("/cleanup/status")
async def cleanup_status():
    """ดูสถานะการใช้งาน storage และไฟล์เก่า"""
    try:
        cfg = Config.load()
        temp_dir = cfg.temp_dir
        outputs_dir = cfg.output_dir
        
        from datetime import datetime, timedelta
        
        # Get directory sizes
        temp_size = 0
        temp_count = 0
        if temp_dir.exists():
            temp_size = sum(f.stat().st_size for f in temp_dir.rglob('*') if f.is_file())
            temp_count = len(list(temp_dir.iterdir()))
        
        outputs_size = 0
        outputs_count = 0
        if outputs_dir.exists():
            outputs_size = sum(f.stat().st_size for f in outputs_dir.iterdir() if f.is_file())
            outputs_count = len(list(outputs_dir.iterdir()))
        
        # Check for old files (older than 7 days)
        cutoff_time = datetime.now() - timedelta(days=7)
        old_files = []
        
        for base_dir, dir_name in [(temp_dir, "temp"), (outputs_dir, "outputs")]:
            if base_dir.exists():
                for item in base_dir.iterdir():
                    try:
                        mtime = datetime.fromtimestamp(item.stat().st_mtime)
                        if mtime < cutoff_time:
                            old_files.append({
                                "path": str(item),
                                "type": "directory" if item.is_dir() else "file",
                                "size": item.stat().st_size if item.is_file() else sum(f.stat().st_size for f in item.rglob('*') if f.is_file()),
                                "modified": mtime.isoformat(),
                                "age_days": (datetime.now() - mtime).days,
                                "location": dir_name
                            })
                    except Exception:
                        pass
        
        # Get disk usage
        import psutil
        disk_usage = psutil.disk_usage(str(temp_dir))
        
        return {
            "storage": {
                "temp_dir": {
                    "path": str(temp_dir),
                    "size_bytes": temp_size,
                    "size_mb": round(temp_size / (1024 * 1024), 2),
                    "item_count": temp_count
                },
                "outputs_dir": {
                    "path": str(outputs_dir),
                    "size_bytes": outputs_size,
                    "size_mb": round(outputs_size / (1024 * 1024), 2),
                    "item_count": outputs_count
                },
                "total_size_mb": round((temp_size + outputs_size) / (1024 * 1024), 2),
                "disk_free_gb": round(disk_usage.free / (1024**3), 2),
                "disk_total_gb": round(disk_usage.total / (1024**3), 2)
            },
            "old_files": {
                "count": len(old_files),
                "total_size_mb": round(sum(f["size"] for f in old_files) / (1024 * 1024), 2),
                "files": old_files[:20]  # Show first 20
            },
            "recommendations": [
                "ลบไฟล์เก่ากว่า 7 วันเพื่อประหยัดพื้นที่" if len(old_files) > 10 else "พื้นที่ใช้งานปกติ",
                "ตรวจสอบไฟล์ temp ที่ไม่ใช้แล้ว" if temp_size > 1024 * 1024 * 100 else "พื้นที่ temp ปกติ"
            ]
        }
        
    except Exception as e:
        tb = traceback.format_exc(limit=5)
        return JSONResponse({"error": str(e), "trace": tb}, status_code=500)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)