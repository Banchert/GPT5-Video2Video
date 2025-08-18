from __future__ import annotations
from fastapi import FastAPI, UploadFile, File, Form, BackgroundTasks, Response, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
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
from ..input_handler import get_input_handler, AudioQuality, EnhancedInputHandler, YT_DLP_AVAILABLE, GDOWN_AVAILABLE, LIBROSA_AVAILABLE
from ..asr.speaker_analyzer import analyze_speakers_from_audio, SpeakerProfile
from ..utils.background_tasks import initialize_background_tasks, cleanup_background_tasks, schedule_file_cleanup
from datetime import datetime
from ..utils.checkpoint import CheckpointManager
from .model_download_api import router as model_download_router
from ..utils.device_manager import device_manager, get_device_info
from ..utils.credential_manager import get_credential_manager, store_api_key, store_oauth_credentials, get_api_key, get_oauth_credentials

app = FastAPI(title="GPT5 Video Translate")

# Include model_download_api router
app.include_router(model_download_router, prefix="/api/model", tags=["model-download"])

# Get the port from environment or default to 8181
import os
backend_port = os.environ.get("BACKEND_PORT", "8181")

# Configure CORS with explicit frontend URLs for better security
app.add_middleware(
    CORSMiddleware,
    # Allow both local development URLs and production URLs
    allow_origins=[
        f"http://localhost:{backend_port}",  # Same origin as backend
        "http://localhost:5959",              # Frontend port (Vite dev) ✅
        "http://127.0.0.1:5959",              # Alternative localhost notation ✅
        f"http://127.0.0.1:{backend_port}",   # Same origin, alternative notation
        f"http://localhost:{int(backend_port)+1}",  # Frontend at backend_port+1
        "http://0.0.0.0:5959",                # For some local network setups ✅
        "*",                                  # Fallback for other origins
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"]  # Expose all headers for better compatibility
)

# Background task manager
background_manager = None

@app.on_event("startup")
async def startup_event():
    """Initialize background tasks on startup"""
    global background_manager
    try:
        # Load TTS performance config
        config_path = Path(__file__).parent.parent / "config" / "tts_performance_config.json"
        config = {}
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                tts_config = json.load(f)
                config = {
                    "temp_cleanup_interval": tts_config.get("temp_cleanup_interval", 300),
                    "stats_report_interval": 600,
                    "max_temp_age_hours": 24,
                    "max_temp_size_gb": 5
                }
        
        background_manager = await initialize_background_tasks(config)
        print("🚀 Background tasks initialized")
    except Exception as e:
        print(f"⚠️ Failed to initialize background tasks: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup background tasks on shutdown"""
    global background_manager
    try:
        await cleanup_background_tasks()
        print("🛑 Background tasks cleaned up")
    except Exception as e:
        print(f"⚠️ Failed to cleanup background tasks: {e}")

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
            # Set progress based on stage
            if stage == "start":
                job["progress"] = 0
            elif stage == "prepare":
                job["progress"] = 10
            elif stage == "validate":
                job["progress"] = 15
            elif stage == "audio_extract":
                job["progress"] = 20
            elif stage == "separation":
                job["progress"] = 25
            elif stage == "diarization":
                job["progress"] = 30
            elif stage == "asr":
                job["progress"] = 40
            elif stage == "rebalance":
                job["progress"] = 50
            elif stage == "translation":
                job["progress"] = 60
            elif stage == "tts":
                job["progress"] = 80
            elif stage == "mux":
                job["progress"] = 90
            elif stage == "done":
                job["progress"] = 100
            elif stage == "error":
                job["progress"] = 0
            
            _log(job_id, f"stage={stage} detail={detail} progress={job.get('progress', 0)}")
    return _cb


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/settings", response_class=HTMLResponse)
async def settings_page():
    """หน้า Settings สำหรับการตั้งค่าการแปลภาษา"""
    settings_path = Path(__file__).parent / "settings.html"
    if settings_path.exists():
        return HTMLResponse(content=settings_path.read_text(encoding="utf-8"))
    else:
        return HTMLResponse(content="<h1>Settings page not found</h1>")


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

# New capabilities endpoint (multiple paths for compatibility)
@app.get("/capabilities")
@app.head("/capabilities")
@app.get("/api/capabilities")
@app.head("/api/capabilities")
async def capabilities():
    try:
        cfg = Config.load()
        # Queue/Redis availability
        queue_available = False
        try:
            q = get_queue()
            q.connection.ping()
            queue_available = True
        except Exception:
            queue_available = False
        # Supported formats
        formats = get_input_handler(cfg.temp_dir / "capabilities").get_supported_formats()
        # Models
        openai_models = await list_openai_models()  # type: ignore
        gemini_models = await list_gemini_models()  # type: ignore
        try:
            openrouter_models = await list_openrouter_models()  # type: ignore
        except Exception:
            openrouter_models = {"models": {}, "default_model": None}
        # Voices
        all_voices = await get_all_voices()  # type: ignore
        # System summary
        summary = await system_summary()
        # Inputs availability derived from optional deps
        inputs = {
            "local_file": True,
            "youtube": bool(YT_DLP_AVAILABLE),
            "facebook": bool(YT_DLP_AVAILABLE),
            "google_drive": bool(GDOWN_AVAILABLE),
            "generic_url": True,
        }
        # Feature flags from config
        features = {
            "enable_diarization": bool(getattr(cfg, "enable_diarization", False)),
            "enable_audio_separation": bool(getattr(cfg, "enable_audio_separation", False)),
            "autonarration": bool(getattr(cfg, "autonarration_enable", False)),
            "chunk_seconds": int(getattr(cfg, "chunk_seconds", 300)),
        }
        return {
            "device": cfg.device,
            "backend": cfg.translation_backend,
            "queue_available": queue_available,
            "inputs": inputs,
            "supported_formats": formats,
            "models": {
                "openai": openai_models,
                "gemini": gemini_models,
                "openrouter": openrouter_models,
            },
            "voices": all_voices,
            "summary": summary,
            "features": features,
            "rvc_models": _rvc_models_count(),
            "tts_models": summary.get("tts_models", 0),
            "endpoints": [
                "/submit","/status/{job_id}","/logs/{job_id}","/download/{job_id}",
                "/artifacts/{job_id}","/pause/{job_id}","/resume/{job_id}","/reset/{job_id}",
                "/voices","/models/openai","/models/gemini","/models/openrouter","/supported-formats","/selftest"
            ],
        }
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/favicon.ico")
async def favicon():
    return Response(content=b"", media_type="image/x-icon")


@app.get("/")
@app.head("/")
async def index():
    # Prefer built frontend if exists (frontend/dist/index.html)
    dist_index = Path("frontend") / "dist" / "index.html"
    if dist_index.exists():
        return HTMLResponse(dist_index.read_text(encoding="utf-8"))
    html = Path(__file__).with_name("index.html").read_text(encoding="utf-8")
    return HTMLResponse(html)

# Serve Vite build assets if present: /assets/*
@app.get("/assets/{path:path}")
async def static_assets(path: str):
    dist_assets = Path("frontend") / "dist" / "assets" / path
    if dist_assets.exists() and dist_assets.is_file():
        return FileResponse(str(dist_assets))
    return JSONResponse({"error": "asset not found"}, status_code=404)


# Serve PWA top-level files from Vite build output if present
@app.get("/manifest.json")
async def pwa_manifest():
    path = Path("frontend") / "dist" / "manifest.json"
    if path.exists():
        return FileResponse(str(path), media_type="application/manifest+json")
    return JSONResponse({"error": "manifest not found"}, status_code=404)


@app.get("/manifest.webmanifest")
async def pwa_webmanifest():
    path = Path("frontend") / "dist" / "manifest.webmanifest"
    if path.exists():
        return FileResponse(str(path), media_type="application/manifest+json")
    return JSONResponse({"error": "webmanifest not found"}, status_code=404)


@app.get("/sw.js")
async def pwa_sw():
    path = Path("frontend") / "dist" / "sw.js"
    if path.exists():
        # Service workers must be served with JS mime
        return FileResponse(str(path), media_type="application/javascript")
    return JSONResponse({"error": "sw not found"}, status_code=404)


@app.get("/registerSW.js")
async def pwa_register_sw():
    path = Path("frontend") / "dist" / "registerSW.js"
    if path.exists():
        return FileResponse(str(path), media_type="application/javascript")
    return JSONResponse({"error": "registerSW not found"}, status_code=404)


@app.get("/robots.txt")
async def robots_txt():
    path = Path("frontend") / "dist" / "robots.txt"
    if path.exists():
        return FileResponse(str(path), media_type="text/plain")
    return JSONResponse({"error": "robots not found"}, status_code=404)


@app.get("/sitemap.xml")
async def sitemap_xml():
    path = Path("frontend") / "dist" / "sitemap.xml"
    if path.exists():
        return FileResponse(str(path), media_type="application/xml")
    return JSONResponse({"error": "sitemap not found"}, status_code=404)


@app.get("/vite.svg")
async def vite_svg():
    path = Path("frontend") / "dist" / "vite.svg"
    if path.exists():
        return FileResponse(str(path), media_type="image/svg+xml")
    return JSONResponse({"error": "vite svg not found"}, status_code=404)


# Workbox runtime JS generated by Vite PWA plugin
@app.get("/workbox-{name}.js")
async def workbox_runtime(name: str):
    path = Path("frontend") / "dist" / f"workbox-{name}.js"
    if path.exists():
        return FileResponse(str(path), media_type="application/javascript")
    return JSONResponse({"error": "workbox not found"}, status_code=404)


# Optional Apple touch icon
@app.get("/apple-touch-icon.png")
async def apple_touch_icon():
    # Try dist first
    cand = [
        Path("frontend") / "dist" / "apple-touch-icon.png",
        Path("frontend") / "public" / "apple-touch-icon.png",
    ]
    for p in cand:
        if p.exists():
            return FileResponse(str(p), media_type="image/png")
    return JSONResponse({"error": "apple touch icon not found"}, status_code=404)


@app.websocket("/ws/{job_id}")
async def websocket_endpoint(websocket: WebSocket, job_id: str):
    await websocket.accept()
    try:
        while True:
            job = JOBS.get(job_id, {})
            if not job:
                # Job not found, send error and close
                await websocket.send_json({
                    "type": "error",
                    "message": "Job not found",
                    "stage": "error"
                })
                break
            
            # Send current job status
            await websocket.send_json({
                "type": "status",
                "stage": job.get("stage", "unknown"),
                "detail": job.get("detail", ""),
                "result": job.get("result", ""),
                "progress": job.get("progress", 0)
            })
            
            # If job is complete or failed, close connection
            if job.get("stage") in ("done", "error"):
                await websocket.send_json({
                    "type": "complete",
                    "stage": job.get("stage"),
                    "result": job.get("result", ""),
                    "detail": job.get("detail", "")
                })
                break
            
            await asyncio.sleep(1.0)
    except WebSocketDisconnect:
        return
    except Exception as e:
        try:
            await websocket.send_json({
                "type": "error",
                "message": f"WebSocket error: {str(e)}",
                "stage": "error"
            })
        except:
            pass
        return


@app.get("/api/openrouter-models")
async def get_openrouter_models(mode: str = "all"):
    """Get list of OpenRouter models (free, premium, or all)"""
    try:
        from ..translation.openrouter_translator import OpenRouterTranslator
        translator = OpenRouterTranslator("dummy_key")
        
        if mode == "free":
            models = translator.get_free_models()
        elif mode == "premium":  
            models = translator.get_premium_models()
        else:
            models = translator.get_all_models()
        
        # Convert to dict format for JSON response
        model_dicts = []
        for model in models:
            model_dicts.append({
                "id": model.id,
                "name": model.name,
                "description": model.description,
                "context_length": model.context_length,
                "is_free": model.is_free,
                "pricing": model.pricing
            })
            
        return {"success": True, "models": model_dicts}
    except Exception as e:
        logger.error(f"Error fetching OpenRouter models: {e}")
        return {"success": False, "error": str(e), "models": []}

@app.get("/api/openrouter-models-by-category")
async def get_openrouter_models_by_category(category: str = "free"):
    """Get OpenRouter models by category (free, fast, balanced, premium)"""
    try:
        from ..translation.openrouter_translator import OpenRouterTranslator
        translator = OpenRouterTranslator("dummy_key")
        models = translator.get_models_by_category(category)
        
        # Convert to dict format for JSON response
        model_dicts = []
        for model in models:
            model_dicts.append({
                "id": model.id,
                "name": model.name,
                "description": model.description,
                "context_length": model.context_length,
                "is_free": model.is_free,
                "pricing": model.pricing
            })
            
        return {"success": True, "category": category, "models": model_dicts}
    except Exception as e:
        logger.error(f"Error fetching OpenRouter models by category: {e}")
        return {"success": False, "error": str(e), "models": []}

# Legacy endpoint for backward compatibility
@app.get("/api/openrouter-free-models")
async def get_openrouter_free_models():
    """Get list of free OpenRouter models (legacy endpoint)"""
    return await get_openrouter_models("free")

@app.get("/device-info")
@app.head("/device-info")
@app.get("/api/device-info")
@app.head("/api/device-info")
async def get_device_information():
    """Get device information and capabilities for compute mode selection"""
    try:
        device_info = get_device_info()
        
        # Add performance estimates for common tasks
        estimates = {
            "whisper": device_manager.estimate_performance(5.0, "whisper"),
            "translation": device_manager.estimate_performance(5.0, "translation"),
            "tts": device_manager.estimate_performance(5.0, "tts"),
            "total": device_manager.estimate_performance(5.0, "total")
        }
        
        device_info["performance_estimates"] = estimates
        
        return {
            "success": True,
            "device_info": device_info
        }
        
    except Exception as e:
        logger.error(f"Error getting device info: {e}")
        return {
            "success": False,
            "error": str(e),
            "device_info": {
                "current_device": "cpu",
                "available_devices": {"cpu": True, "cuda": False, "mps": False, "rocm": False},
                "device_info": {"cpu": {"name": "CPU", "cores": 4, "available": True}},
                "recommendations": {"general": "Device detection failed, using CPU fallback"}
            }
        }

@app.get("/api/device-status")
async def get_current_device_status():
    """Get current device status and memory usage"""
    try:
        status = device_manager.get_device_status()
        return {"success": True, "status": status}
    except Exception as e:
        print(f"Error getting device status: {e}")
        return {"success": False, "error": str(e)}

@app.get("/api/scan-gpus")
async def scan_gpus():
    """Scan and return detailed GPU information"""
    try:
        from ..utils.device_manager import scan_available_gpus
        gpu_info = scan_available_gpus()
        
        return {
            'success': True,
            'gpu_list': gpu_info['gpu_list'],
            'cuda_available': gpu_info['cuda_available'],
            'mps_available': gpu_info['mps_available'],
            'rocm_available': gpu_info['rocm_available'],
            'device_info': gpu_info['device_info']
        }
        
    except Exception as e:
        print(f"Error scanning GPUs: {e}")
        return {
            'success': False,
            'error': str(e)
        }

@app.post("/api/set-device")
async def set_device(
    device_type: str = Form("auto"),
    gpu_id: int = Form(0)
):
    """Set device manually with specific GPU selection"""
    try:
        from ..utils.device_manager import set_manual_device
        
        # Set the device using device manager
        selected_device = set_manual_device(device_type, gpu_id)
        
        # Get updated device status
        device_status = device_manager.get_device_status()
        
        return {
            'success': True,
            'device': selected_device,
            'current_device': device_status['current_device'],
            'message': f'Device set to {selected_device}'
        }
        
    except Exception as e:
        print(f"Error setting device: {e}")
        return {
            'success': False,
            'error': str(e)
        }

@app.post("/api/device-performance")
async def get_device_performance(
    duration: float = Form(5.0),
    task: str = Form("general")
):
    """Get performance estimates for different devices"""
    try:
        estimates = device_manager.estimate_performance(duration, task)
        
        return {
            'success': True,
            'estimates': estimates,
            'duration': duration,
            'task': task
        }
        
    except Exception as e:
        print(f"Error getting performance estimates: {e}")
        return {
            'success': False,
            'error': str(e)
        }

@app.get("/api/device-memory")
async def get_device_memory():
    """Get current GPU memory usage"""
    try:
        device_status = device_manager.get_device_status()
        
        memory_info = {
            'current_device': device_status['current_device'],
            'memory_usage': device_status.get('memory_usage', None)
        }
        
        return {
            'success': True,
            'memory_info': memory_info
        }
        
    except Exception as e:
        print(f"Error getting memory info: {e}")
        return {
            'success': False,
            'error': str(e)
        }

@app.post("/api/device-test")
async def test_device(
    device_type: str = Form("auto"),
    gpu_id: int = Form(0)
):
    """Test device functionality with a simple operation"""
    try:
        from ..utils.device_manager import set_manual_device
        import torch
        import time
        
        # Set device
        selected_device = set_manual_device(device_type, gpu_id)
        torch_device = torch.device(selected_device)
        
        # Simple test operation
        test_tensor = torch.randn(100, 100).to(torch_device)
        result = torch.matmul(test_tensor, test_tensor.T)
        
        # Measure time for performance test
        start_time = time.time()
        for _ in range(10):
            _ = torch.matmul(test_tensor, test_tensor.T)
        end_time = time.time()
        
        test_time = (end_time - start_time) / 10 * 1000  # ms per operation
        
        return {
            'success': True,
            'device': selected_device,
            'test_passed': True,
            'test_time_ms': round(test_time, 2),
            'tensor_shape': list(result.shape),
            'message': f'Device {selected_device} is working correctly'
        }
        
    except Exception as e:
        print(f"Error testing device: {e}")
        return {
            'success': False,
            'error': str(e),
            'test_passed': False
        }

@app.post("/api/device-recommendations")
async def get_device_recommendations(
    duration: float = Form(5.0),
    size: float = Form(100.0),
    task: str = Form("general")
):
    """Get device recommendations based on task and file characteristics"""
    try:
        device_status = device_manager.get_device_status()
        recommendations = device_status['recommendations']
        
        # Add specific recommendations based on input
        custom_recommendations = []
        
        if duration > 15:
            custom_recommendations.append("GPU mode strongly recommended for files longer than 15 minutes")
        elif duration > 5:
            custom_recommendations.append("GPU mode recommended for better performance")
        else:
            custom_recommendations.append("CPU mode is sufficient for short files")
            
        if size > 500:
            custom_recommendations.append("Large file detected - ensure sufficient GPU memory")
            
        if task == 'whisper':
            custom_recommendations.append("Whisper ASR benefits significantly from GPU acceleration")
        elif task == 'translation':
            custom_recommendations.append("Translation models run efficiently on both CPU and GPU")
        elif task == 'tts':
            custom_recommendations.append("TTS processing can benefit from GPU for large batches")
        
        return {
            'success': True,
            'recommendations': recommendations,
            'custom_recommendations': custom_recommendations,
            'optimal_mode': 'gpu' if duration > 10 and device_status['available_devices'].get('cuda', False) else 'auto'
        }
        
    except Exception as e:
        print(f"Error getting recommendations: {e}")
        return {
            'success': False,
            'error': str(e)
        }

@app.get("/api/google-cloud-voices")
async def get_google_cloud_voices(language: str = "th-TH"):
    """Get list of Google Cloud TTS voices for a language"""
    try:
        from ..tts.google_cloud_tts import GoogleCloudTTS
        # Try to initialize with default credentials
        tts = GoogleCloudTTS()
        voices = tts.get_available_voices(language)
        return {"success": True, "voices": voices}
    except Exception as e:
        return {"success": False, "error": str(e), "voices": []}

@app.get("/api/processing-modes")
async def get_processing_modes():
    """Get available processing modes and their configurations"""
    return {
        "success": True,
        "modes": {
            "enhanced_offline": {
                "name": "Enhanced Offline Mode",
                "description": "การประมวลผลแบบออฟไลน์ด้วยเทคโนโลยีล่าสุด",
                "features": [
                    "ประมวลผลในเครื่องโดยไม่ต้องใช้อินเทอร์เน็ต",
                    "NLLB-200 สำหรับการแปลภาษาท้องถิ่น",
                    "Edge TTS + RVC Voice Cloning",
                    "Thonburian Whisper สำหรับภาษาไทย",
                    "ไม่มีค่าใช้จ่าย API"
                ],
                "recommended_for": [
                    "การใช้งานส่วนตัว",
                    "ข้อมูลที่เป็นความลับ",
                    "พื้นที่จำกัดอินเทอร์เน็ต",
                    "การประมวลผลขนาดใหญ่"
                ],
                "requirements": [
                    "RAM อย่างน้อย 8GB",
                    "พื้นที่จัดเก็บ 10GB+",
                    "GPU (แนะนำ) สำหรับความเร็ว"
                ],
                "asr_models": [
                    {"id": "whisper-base", "name": "Whisper Base (เร็ว)", "description": "รวดเร็ว แต่แม่นยำปานกลาง"},
                    {"id": "whisper-medium", "name": "Whisper Medium (สมดุล)", "description": "สมดุลระหว่างความเร็วและความแม่นยำ"},
                    {"id": "thonburian", "name": "Thonburian Whisper (ไทย)", "description": "เหมาะสำหรับภาษาไทยโดยเฉพาะ"},
                    {"id": "whisper-large", "name": "Whisper Large (แม่นยำ)", "description": "แม่นยำสูงสุด แต่ช้า"}
                ],
                "translation_engines": [
                    {"id": "nllb-local", "name": "NLLB-200 (Local, Free)", "description": "ประมวลผลในเครื่อง ฟรี"},
                    {"id": "openrouter-free", "name": "OpenRouter (Free Models)", "description": "โมเดลฟรีจาก OpenRouter"}
                ],
                "tts_providers": [
                    {"id": "edge-tts", "name": "Microsoft Edge TTS", "description": "TTS มาตรฐานจาก Microsoft"},
                    {"id": "edge-rvc", "name": "Edge TTS + RVC Voice Clone", "description": "Edge TTS พร้อม Voice Cloning"},
                    {"id": "victor", "name": "TTS-VICTOR Enhanced", "description": "TTS Engine ปรับปรุงสำหรับภาษาไทย"}
                ]
            },
            "online": {
                "name": "Online Mode",
                "description": "บริการคลาวด์พรีเมียมสำหรับคุณภาพสูงสุด",
                "features": [
                    "Gemini AI / GPT-4 สำหรับการแปลที่ฉลาด",
                    "Google Cloud TTS เสียงธรรมชาติ",
                    "Cultural Adaptation อัตโนมัติ",
                    "Multi-speaker TTS ขั้นสูง",
                    "คุณภาพระดับมืออาชีพ"
                ],
                "recommended_for": [
                    "งานพากย์เสียงมืออาชีพ",
                    "เนื้อหาสำหรับการตลาด",
                    "การแปลที่ต้องการความแม่นยำสูง",
                    "โปรเจ็กต์สำคัญ"
                ],
                "requirements": [
                    "API Keys (Gemini/OpenAI)",
                    "อินเทอร์เน็ตเสถียร",
                    "งบประมาณสำหรับ API"
                ],
                "asr_models": [
                    {"id": "whisper-base", "name": "Whisper Base (เร็ว)", "description": "รวดเร็ว แต่แม่นยำปานกลาง"},
                    {"id": "whisper-medium", "name": "Whisper Medium (สมดุล)", "description": "สมดุลระหว่างความเร็วและความแม่นยำ"},
                    {"id": "thonburian", "name": "Thonburian Whisper (ไทย)", "description": "เหมาะสำหรับภาษาไทยโดยเฉพาะ"},
                    {"id": "whisper-large", "name": "Whisper Large (แม่นยำ)", "description": "แม่นยำสุด แต่ช้า"}
                ],
                "translation_providers": [
                    {"id": "gemini", "name": "Google Gemini AI", "description": "AI ขั้นสูงจาก Google"},
                    {"id": "openai", "name": "OpenAI GPT", "description": "GPT models จาก OpenAI"},
                    {"id": "openrouter", "name": "OpenRouter (Premium)", "description": "Premium models ผ่าน OpenRouter"}
                ],
                "tts_providers": [
                    {"id": "google-cloud", "name": "Google Cloud TTS", "description": "เสียงธรรมชาติจาก Google Cloud"},
                    {"id": "edge-tts", "name": "Microsoft Edge TTS", "description": "TTS มาตรฐานจาก Microsoft"},
                    {"id": "gemini-tts", "name": "Gemini AI TTS", "description": "TTS ขั้นสูงจาก Gemini AI"}
                ],
                "content_types": [
                    {"id": "general", "name": "ทั่วไป", "description": "เนื้อหาทั่วไป"},
                    {"id": "movie", "name": "ภาพยนตร์", "description": "หนัง ละคร"},
                    {"id": "documentary", "name": "สารคดี", "description": "สารคดี การศึกษา"},
                    {"id": "news", "name": "ข่าว", "description": "ข่าวสาร รายงาน"},
                    {"id": "conversation", "name": "บทสนทนา", "description": "การสนทนา สัมภาษณ์"}
                ],
                "tone_styles": [
                    {"id": "natural", "name": "ธรรมชาติ", "description": "โทนเสียงธรรมชาติ"},
                    {"id": "formal", "name": "เป็นทางการ", "description": "โทนเสียงเป็นทางการ"},
                    {"id": "casual", "name": "สบาย ๆ", "description": "โทนเสียงสบาย ๆ"},
                    {"id": "dramatic", "name": "ดราม่า", "description": "โทนเสียงดราม่า"}
                ]
            }
        }
    }

@app.post("/api/validate-rvc-model")
async def validate_rvc_model(model_path: str = Form(...)):
    """Validate RVC model path or URL"""
    try:
        from ..tts.rvc_voice_cloning import is_rvc_model_valid
        is_valid = is_rvc_model_valid(model_path)
        return {"success": True, "valid": is_valid}
    except Exception as e:
        return {"success": False, "error": str(e), "valid": False}

@app.post("/download-video")
async def download_video(url: str = Form(...)):
    """Download video from URL and return the file path"""
    try:
        import tempfile
        import os
        from pathlib import Path
        
        # Create temp directory
        temp_dir = Path(".temp") / "downloads"
        temp_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate unique filename
        import uuid
        filename = f"video_{uuid.uuid4().hex[:8]}.mp4"
        filepath = temp_dir / filename
        
        # Download video using yt-dlp or similar
        try:
            import yt_dlp
            ydl_opts = {
                'outtmpl': str(filepath),
                'format': 'best[ext=mp4]/best',
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
        except ImportError:
            # Fallback: use wget or curl
            import subprocess
            try:
                subprocess.run(['wget', '-O', str(filepath), url], check=True)
            except (subprocess.CalledProcessError, FileNotFoundError):
                # Try curl
                subprocess.run(['curl', '-L', '-o', str(filepath), url], check=True)
        
        return {"success": True, "filepath": str(filepath), "filename": filename}
    except Exception as e:
        return {"success": False, "error": str(e)}

@app.post("/submit")
async def submit(
    background_tasks: BackgroundTasks,
    request: Request,
    url: str = Form(""),
    target_language: str = Form("lo"),
    api_key: str = Form(""),
    
    # Legacy parameters for backward compatibility
    translation_backend: str = Form("openai"),
    backend: str | None = Form(None),  # alias from FE
    diarization: str = Form("False"),
    openrouter_model: str | None = Form(None),
    openai_model: str | None = Form(None),
    gemini_model: str | None = Form(None),
    tts_engine: str = Form(""),
    processing_mode: str = Form("enhanced_offline"),  # enhanced_offline|online|legacy_offline
    
    # Enhanced Mode Parameters
    asr_model: str = Form("whisper-medium"),  # whisper-base|whisper-medium|thonburian|whisper-medium-en
    asr_device: str = Form("auto"),  # auto|cpu|cuda
    beam_size: int = Form(5),  # ASR beam size
    vad_filter: bool = Form(True),  # Voice activity detection filter
    offline_translation_engine: str = Form("nllb-local"),  # nllb-local|openrouter-free
    online_translation_provider: str = Form("gemini"),  # gemini|openai|openrouter
    online_tts_provider: str = Form("google-cloud"),  # google-cloud|edge-tts|auto
    tts_provider: str = Form("edge-tts"),  # edge-tts|edge-rvc|google-cloud
    
    # API Keys for different providers
    openai_api_key: str = Form(""),
    gemini_api_key: str = Form(""),
    openrouter_api_key: str = Form(""),
    google_cloud_credentials: str = Form(""),  # Path to credentials JSON
    
    # RVC Voice Cloning
    enable_rvc_cloning: str = Form("false"),
    rvc_model_path: str = Form(""),
    rvc_voice_upload_url: str = Form(""),
    
    # Audio and Output Settings
    enable_audio_separation: str = Form("true"),
    demucs_model: str = Form("htdemucs"),
    music_level: str = Form("-18"),
    force_direct: str = Form("false"),
    include_subtitle: str = Form("true"),
    subtitle_format: str = Form("srt"),
    subtitle_burn_in: str = Form("false"),  # New: burn subtitles into video
    audio_mixing: str = Form("true"),  # New: mix with background music
    
    # Translation & Adaptation (Online Mode)
    enable_adaptive_translation: str = Form("true"),
    content_type: str = Form("general"),  # general|movie|documentary|news|conversation
    tone_style: str = Form("natural"),  # formal|natural|casual|dramatic
    preserve_speaker_style: str = Form("true"),
    
    # Multi-Speaker TTS
    enable_multi_speaker_tts: str = Form("false"),
    huggingface_token: str = Form(""),  # For pyannote.audio models
    speaker_voice_mappings: str = Form("{}"),  # JSON string of voice mappings
    enable_localization: str = Form("true"),
    enable_cultural_adaptation: str = Form("true"),
    max_context_segments: int = Form(3),
    
    chunk_seconds: int = Form(300),
    # Autonomous Narration fields
    autonarration: str = Form("false"),
    autonarration_style: str = Form("drama"),
    autonarration_character_mode: str = Form("auto"),
    autonarration_narrator_voice: str = Form(""),
    vision_backend: str = Form("none"),
    vision_max_frames_per_scene: int = Form(2),
    # Custom Edge TTS options
    use_custom_edge_tts: str = Form("false"),
    custom_edge_tts_path: str = Form(""),
    edge_tts_max_concurrent: int = Form(6),
    # RVC options for TTS-VICTOR
    enable_rvc: str = Form("false"),
    rvc_model: str = Form(""),
    rvc_transpose: int = Form(0),
    rvc_index_ratio: float = Form(0.75),
    # Video trimming parameters
    trim_enabled: str = Form("false"),
    start_time: str = Form("00:00:00"),
    end_time: str = Form("00:10:00"),
    file: UploadFile | None = File(None),
):
    # Add debug logging
    print(f"DEBUG: Submit endpoint called")
    print(f"DEBUG: URL: {url}")
    # Inspect raw content-type and size
    try:
        ct = request.headers.get('content-type')
        print(f"DEBUG: Content-Type: {ct}")
    except Exception:
        pass
    try:
        # FastAPI UploadFile streams; size unknown before reading. Check presence of field names.
        form_names = []
        try:
            # Peek manually at form fields if UploadFile is None
            pass
        except Exception:
            pass
        
        # Wire video trimming settings
        try:
            cfg.trim_enabled = trim_enabled.lower() in ("1", "true", "yes")
            if cfg.trim_enabled:
                # Convert HH:MM:SS to seconds
                def time_to_seconds(time_str):
                    try:
                        parts = time_str.split(':')
                        if len(parts) == 3:
                            hours, minutes, seconds = map(int, parts)
                            return hours * 3600 + minutes * 60 + seconds
                        return 0
                    except:
                        return 0
                
                cfg.trim_start_time = time_to_seconds(start_time)
                cfg.trim_end_time = time_to_seconds(end_time)
                print(f"DEBUG: Trim start time (seconds): {cfg.trim_start_time}")
                print(f"DEBUG: Trim end time (seconds): {cfg.trim_end_time}")
        except Exception as e:
            print(f"DEBUG: Error processing trim settings: {e}")
            pass
    except Exception:
        pass
    print(f"DEBUG: File: {file.filename if file else 'None'}")
    print(f"DEBUG: Target language: {target_language}")
    print(f"DEBUG: Backend: {translation_backend}")
    print(f"DEBUG: API key length: {len(api_key) if api_key else 0}")
    print(f"DEBUG: Trim enabled: {trim_enabled}")
    print(f"DEBUG: Start time: {start_time}")
    print(f"DEBUG: End time: {end_time}")
    try:
        cfg = Config.load()
        cfg.target_language = target_language or cfg.target_language
        cfg.translation_backend = translation_backend or cfg.translation_backend
        # Accept alias 'backend' from frontend; map 'nllb' to 'offline'
        if backend:
            be = backend.strip().lower()
            if be == "nllb":
                be = "offline"
            cfg.translation_backend = be
        cfg.enable_diarization = diarization.lower() == "true"
        # Enhanced Mode Configuration
        cfg.processing_mode = processing_mode or cfg.processing_mode
        
        # ASR Model Selection
        if asr_model:
            cfg.asr_model = asr_model
            # Map ASR model to legacy settings for compatibility
            if asr_model == "thonburian":
                cfg.use_thonburian_whisper = True
        
        # ASR Device and Parameters
        cfg.asr_device = asr_device
        cfg.asr_beam_size = beam_size
        cfg.asr_vad_filter = vad_filter
        
        # Translation Configuration based on mode
        if cfg.processing_mode == "enhanced_offline":
            cfg.offline_translation_engine = offline_translation_engine
            # Map to legacy translation_backend for pipeline compatibility
            if offline_translation_engine == "nllb-local":
                cfg.translation_backend = "offline"
            elif offline_translation_engine == "openrouter-free":
                cfg.translation_backend = "openrouter"
                cfg.openrouter_api_key = openrouter_api_key or cfg.openrouter_api_key
                
        elif cfg.processing_mode == "online":
            cfg.online_translation_provider = online_translation_provider
            cfg.online_tts_provider = online_tts_provider
            # Map to legacy translation_backend for pipeline compatibility
            cfg.translation_backend = online_translation_provider
            
            # Set appropriate API keys
            if online_translation_provider == "gemini":
                cfg.gemini_api_key = gemini_api_key or cfg.gemini_api_key
            elif online_translation_provider == "openai":
                cfg.openai_api_key = openai_api_key or cfg.openai_api_key
            elif online_translation_provider == "openrouter":
                cfg.openrouter_api_key = openrouter_api_key or cfg.openrouter_api_key
        
        # TTS Configuration
        if tts_provider:
            cfg.tts_provider = tts_provider
            # Map to legacy tts_engine for compatibility
            if tts_provider == "edge-tts":
                cfg.tts_engine = "edge"
            elif tts_provider == "edge-rvc":
                cfg.tts_engine = "edge"
                cfg.enable_rvc_cloning = True
            elif tts_provider == "google-cloud":
                cfg.tts_engine = "google-cloud"
        
        # Google Cloud TTS Configuration
        if google_cloud_credentials:
            cfg.google_cloud_credentials = google_cloud_credentials
        
        # RVC Voice Cloning Configuration
        cfg.enable_rvc_cloning = enable_rvc_cloning.lower() in ("1", "true", "yes")
        if rvc_model_path:
            cfg.rvc_model_path = rvc_model_path
        if rvc_voice_upload_url:
            cfg.rvc_voice_upload_url = rvc_voice_upload_url
        
        # Output Configuration
        cfg.subtitle_burn_in = subtitle_burn_in.lower() in ("1", "true", "yes")
        cfg.audio_mixing = audio_mixing.lower() in ("1", "true", "yes")
        
        # Translation & Adaptation Configuration
        cfg.enable_adaptive_translation = enable_adaptive_translation.lower() in ("1", "true", "yes")
        if content_type:
            cfg.content_type = content_type
        if tone_style:
            cfg.tone_style = tone_style
        cfg.preserve_speaker_style = preserve_speaker_style.lower() in ("1", "true", "yes")
        cfg.enable_localization = enable_localization.lower() in ("1", "true", "yes")
        cfg.enable_cultural_adaptation = enable_cultural_adaptation.lower() in ("1", "true", "yes")
        try:
            cfg.max_context_segments = max(0, min(10, int(max_context_segments)))
        except:
            cfg.max_context_segments = 3
        
        # Multi-Speaker TTS Configuration
        cfg.enable_multi_speaker_tts = enable_multi_speaker_tts.lower() in ("1", "true", "yes")
        if huggingface_token:
            cfg.huggingface_token = huggingface_token
        
        # Save voice mappings for this job
        if speaker_voice_mappings and speaker_voice_mappings != "{}":
            try:
                mappings_data = json.loads(speaker_voice_mappings)
                cfg.speaker_voice_mappings = mappings_data
                # Also save to file for pipeline access
                mapping_file = cfg.temp_dir / f"voice_mappings_{job_id}.json"
                mapping_file.parent.mkdir(parents=True, exist_ok=True)
                with open(mapping_file, 'w', encoding='utf-8') as f:
                    json.dump(mappings_data, f, ensure_ascii=False, indent=2)
            except Exception as e:
                print(f"Warning: Failed to parse voice mappings: {e}")
        
        # Wire separation controls from form
        try:
            cfg.enable_audio_separation = enable_audio_separation.lower() in ("1", "true", "yes")
        except Exception:
            pass
        try:
            if chunk_seconds:
                try:
                    cfg.chunk_seconds = int(chunk_seconds)
                except Exception:
                    pass
            cfg.include_subtitle = include_subtitle.lower() in ("1", "true", "yes")
            if subtitle_format:
                cfg.subtitle_format = subtitle_format
        except Exception:
            pass
        # Wire autonarration settings
        try:
            cfg.autonarration_enable = autonarration.lower() in ("1", "true", "yes")
            cfg.autonarration_style = autonarration_style or cfg.autonarration_style
            cfg.autonarration_character_mode = autonarration_character_mode or cfg.autonarration_character_mode
            cfg.autonarration_narrator_voice = autonarration_narrator_voice or cfg.autonarration_narrator_voice
            cfg.vision_backend = vision_backend or cfg.vision_backend
            try:
                cfg.vision_max_frames_per_scene = int(vision_max_frames_per_scene)
            except Exception:
                pass
        except Exception:
            pass
        
        # Wire Custom Edge TTS settings
        try:
            cfg.use_custom_edge_tts = use_custom_edge_tts.lower() in ("1", "true", "yes")
            if custom_edge_tts_path.strip():
                cfg.custom_edge_tts_path = custom_edge_tts_path.strip()
            try:
                cfg.edge_tts_max_concurrent = max(1, min(12, int(edge_tts_max_concurrent)))  # Limit between 1-12
            except Exception:
                pass
        except Exception:
            pass
        # Wire RVC settings
        try:
            cfg.enable_rvc = enable_rvc.lower() in ("1", "true", "yes") if isinstance(enable_rvc, str) else bool(enable_rvc)
            if rvc_model:
                cfg.rvc_model = rvc_model
            try:
                cfg.rvc_transpose = int(rvc_transpose)
            except Exception:
                pass
            try:
                cfg.rvc_index_ratio = float(rvc_index_ratio)
            except Exception:
                pass
        except Exception:
            pass
        try:
            if demucs_model:
                cfg.demucs_model = demucs_model
        except Exception:
            pass
        try:
            if music_level:
                cfg.music_target_level_db = float(music_level)
        except Exception:
            pass
        
        if translation_backend == "openrouter" and openrouter_model:
            cfg.openrouter_model = openrouter_model
        if translation_backend == "openai" and openai_model:
            cfg.openai_model = openai_model
        if translation_backend == "gemini" and gemini_model:
            cfg.gemini_model = gemini_model
        # TTS engine preference (edge|victor)
        try:
            if tts_engine:
                if tts_engine.lower() in ("edge", "edge_tts"):
                    cfg.tts_engine = "edge"
                elif tts_engine.lower() in ("victor",):
                    cfg.tts_engine = "victor"
        except Exception:
            pass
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
            print(f"DEBUG: Processing uploaded file: {file.filename}")
            dest = work_dir / file.filename
            with dest.open("wb") as f:
                shutil.copyfileobj(file.file, f)
            
            print(f"DEBUG: File saved to: {dest}")
            print(f"DEBUG: File size: {dest.stat().st_size} bytes")
            
            # Validate and process file
            is_valid, errors = input_handler.validate_file(dest)
            print(f"DEBUG: File validation result: {is_valid}, errors: {errors}")
            
            if not is_valid:
                print(f"DEBUG: File validation failed: {errors}")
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
                    _log(job_id, "Starting direct pipeline execution...")
                    out = run_pipeline(input_source, cfg, progress_cb=cb, job_id=job_id)
                    JOBS[job_id]["stage"] = "completed"
                    JOBS[job_id]["status"] = "completed"
                    JOBS[job_id]["result"] = str(out)
                    JOBS[job_id]["output_path"] = str(out)
                    JOBS[job_id]["detail"] = "Translation completed successfully"
                    _log(job_id, "force_direct done")
                except Exception as ex:
                    JOBS[job_id]["stage"] = "failed"
                    JOBS[job_id]["status"] = "failed"
                    JOBS[job_id]["error"] = str(ex)
                    JOBS[job_id]["detail"] = f"DIRECT_FAIL: {str(ex)}"[:1200]
                    _log(job_id, f"force_direct error {ex}")
                    import traceback
                    traceback.print_exc()
            background_tasks.add_task(_run_direct_force)
            # Schedule cleanup of temp files after processing
            background_tasks.add_task(schedule_file_cleanup, str(cfg.temp_dir / f"web_{job_id}"), 1800)  # 30 minutes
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
            # Schedule cleanup of temp files after processing
            background_tasks.add_task(schedule_file_cleanup, str(cfg.temp_dir / f"web_{job_id}"), 1800)  # 30 minutes
        return {"job_id": job_id, "mode": "queue"}
    except Exception as e:
        print(f"DEBUG: Exception in submit: {e}")
        print(f"DEBUG: Exception type: {type(e)}")
        tb = traceback.format_exc(limit=5)
        print(f"DEBUG: Traceback: {tb}")
        return JSONResponse({"error": str(e), "trace": tb}, status_code=500)


@app.get("/status/{job_id}")
async def status(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        return JSONResponse({"error": "not found"}, status_code=404)
    
    # Ensure consistent status format
    result = {
        "job_id": job_id,
        "status": job.get("status", job.get("stage", "unknown")),
        "stage": job.get("stage", "unknown"),
        "progress": job.get("progress", 0),
        "detail": job.get("detail", ""),
        "error": job.get("error", ""),
        "result": job.get("result", ""),
        "output_path": job.get("output_path", ""),
        "logs": job.get("logs", [])[-10:]  # Last 10 log entries
    }
    
    return result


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
    media_type = None
    if path.suffix.lower() in (".mp4", ".m4v"):
        media_type = "video/mp4"
    elif path.suffix.lower() in (".wav", ".mp3"):
        media_type = "audio/wav" if path.suffix.lower() == ".wav" else "audio/mpeg"
    return FileResponse(str(path), filename=path.name, media_type=media_type)

@app.get("/temp/{filename}")
async def get_temp_file(filename: str):
    """Get temporary file (for downloaded videos)"""
    try:
        from pathlib import Path
        temp_dir = Path(".temp") / "downloads"
        filepath = temp_dir / filename
        
        if not filepath.exists():
            return JSONResponse({"error": "file not found"}, status_code=404)
        
        media_type = None
        if filepath.suffix.lower() in (".mp4", ".m4v"):
            media_type = "video/mp4"
        elif filepath.suffix.lower() in (".wav", ".mp3"):
            media_type = "audio/wav" if filepath.suffix.lower() == ".wav" else "audio/mpeg"
        
        return FileResponse(str(filepath), filename=filename, media_type=media_type)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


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
        # เพิ่มข้อมูลเพิ่มเติมสำหรับ frontend
        models_list = list(data.get("models", {}).keys())
        return {
            "models": data.get("models", {}),
            "models_list": models_list,
            "default_model": data.get("default_model", "openai/gpt-4o-mini"),
            "categories": data.get("categories", {}),
            "recommendations": data.get("recommendations", {})
        }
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

@app.get("/debug/performance")
async def debug_performance():
    """Get TTS performance statistics and system info"""
    try:
        # Get TTS rate limiter stats
        from ..tts.cooperative_rate_limiter import get_rate_limiter
        from ..tts.tts_cache import get_tts_cache
        rate_limiter = get_rate_limiter()
        tts_stats = rate_limiter.get_performance_stats()
        
        # Get TTS cache stats
        tts_cache = get_tts_cache()
        cache_stats = tts_cache.get_cache_stats()
        
        # Get system stats
        system_stats = {
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_usage": psutil.disk_usage('.').percent,
            "active_jobs": len([j for j in JOBS.values() if j.get("stage") not in ["done", "error"]])
        }
        
        # Get temp directory stats
        temp_stats = {}
        temp_dir = Path(".temp")
        if temp_dir.exists():
            total_size = sum(f.stat().st_size for f in temp_dir.rglob("*") if f.is_file())
            file_count = len(list(temp_dir.rglob("*")))
            temp_stats = {
                "temp_files": file_count,
                "temp_size_mb": total_size / (1024 * 1024),
                "temp_directories": len(list(temp_dir.glob("*")))
            }
        
        return {
            "tts_performance": tts_stats,
            "tts_cache": cache_stats,
            "system_performance": system_stats,
            "temp_directory": temp_stats,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        return {"error": str(e), "timestamp": datetime.utcnow().isoformat()}


@app.get("/debug/job/{job_id}")
async def debug_job(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        return JSONResponse({"error": "not found"}, status_code=404)
    return job

@app.post("/cancel/{job_id}")
async def cancel_job(job_id: str):
    """Cancel a running translation job"""
    try:
        job = JOBS.get(job_id)
        if not job:
            return JSONResponse({"error": "Job not found", "success": False}, status_code=404)
        
        current_stage = job.get("stage", "")
        
        # Check if job can be cancelled
        if current_stage in ["done", "error"]:
            return JSONResponse({"error": f"Job already {current_stage}", "success": False}, status_code=400)
        
        # Mark job as cancelled
        JOBS[job_id]["stage"] = "cancelled"
        JOBS[job_id]["detail"] = "Job cancelled by user"
        JOBS[job_id]["cancelled_at"] = datetime.utcnow().isoformat()
        
        # Try to cleanup temp files
        try:
            temp_dir = Path(".temp") / f"web_{job_id}"
            if temp_dir.exists():
                schedule_file_cleanup(str(temp_dir), 10)  # Cleanup in 10 seconds
        except Exception as cleanup_error:
            print(f"Warning: Cleanup error for job {job_id}: {cleanup_error}")
        
        print(f"🚫 Job {job_id} cancelled by user (was in stage: {current_stage})")
        
        return {
            "success": True, 
            "message": f"Job cancelled successfully (was in stage: {current_stage})",
            "job_id": job_id,
            "previous_stage": current_stage
        }
        
    except Exception as e:
        return JSONResponse({"error": str(e), "success": False}, status_code=500)


@app.post("/pause/{job_id}")
async def pause_job(job_id: str):
    try:
        cfg = Config.load()
        work_dir = cfg.temp_dir / f"web_{job_id}"
        work_dir.mkdir(parents=True, exist_ok=True)
        (work_dir / "PAUSED").write_text("1")
        JOBS.setdefault(job_id, {})["stage"] = "paused"
        JOBS[job_id]["detail"] = "Paused by user"
        return {"success": True}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/resume/{job_id}")
async def resume_job(job_id: str):
    try:
        cfg = Config.load()
        work_dir = cfg.temp_dir / f"web_{job_id}"
        paused = work_dir / "PAUSED"
        if paused.exists():
            paused.unlink(missing_ok=True)
        JOBS.setdefault(job_id, {})["stage"] = "resuming"
        JOBS[job_id]["detail"] = "Resuming job"
        return {"success": True}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/reset/{job_id}")
async def reset_job(job_id: str):
    try:
        cfg = Config.load()
        work_dir = cfg.temp_dir / f"web_{job_id}"
        work_dir.mkdir(parents=True, exist_ok=True)
        ck = CheckpointManager(work_dir, job_id)
        # Mark reset flag and clear checkpoint
        (work_dir / "RESET").write_text("1")
        try:
            (work_dir / "checkpoint.json").unlink(missing_ok=True)
        except Exception:
            pass
        # Remove PAUSED flag if any
        (work_dir / "PAUSED").unlink(missing_ok=True)
        JOBS.setdefault(job_id, {})["stage"] = "reset"
        JOBS[job_id]["detail"] = "Reset requested by user"
        return {"success": True}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

@app.get("/voices/{language}")
async def get_voices(language: str):
    """Get available voices for a specific language"""
    try:
        # Voice mappings for different languages
        voice_options = {
            "lo": {  # Lao
                "male": [
                    {"id": "lo-LA-ChanthavongNeural", "name": "Chanthavong (ຊາຍ)", "gender": "male", "description": "เสียงลาวชาย - เป็นทางการ"},
                ],
                "female": [
                    {"id": "lo-LA-KeomanyNeural", "name": "Keomany (ຍິງ)", "gender": "female", "description": "เสียงลาวหญิง - นุ่มนวล"},
                ]
            },
            "th": {  # Thai
                "male": [
                    {"id": "th-TH-NiwatNeural", "name": "นิวัต (ชาย)", "gender": "male", "description": "เสียงไทยชาย - เป็นทางการ"},
                ],
                "female": [
                    {"id": "th-TH-PremwadeeNeural", "name": "เปรมวดี (หญิง)", "gender": "female", "description": "เสียงไทยหญิง - นุ่มนวล"},
                    {"id": "th-TH-AcharaNeural", "name": "อัจฉรา (หญิง)", "gender": "female", "description": "เสียงไทยหญิง - สดใส"},
                ]
            },
            "en": {  # English
                "male": [
                    {"id": "en-US-ChristopherNeural", "name": "Christopher (Male)", "gender": "male", "description": "American English - Professional"},
                    {"id": "en-US-EricNeural", "name": "Eric (Male)", "gender": "male", "description": "American English - Friendly"},
                ],
                "female": [
                    {"id": "en-US-JennyNeural", "name": "Jenny (Female)", "gender": "female", "description": "American English - Clear"},
                    {"id": "en-US-AriaNeural", "name": "Aria (Female)", "gender": "female", "description": "American English - Natural"},
                ]
            },
            "zh": {  # Chinese
                "male": [
                    {"id": "zh-CN-YunxiNeural", "name": "云希 (男)", "gender": "male", "description": "中文男声 - 标准普通话"},
                ],
                "female": [
                    {"id": "zh-CN-XiaoxiaoNeural", "name": "晓晓 (女)", "gender": "female", "description": "中文女声 - 甜美"},
                    {"id": "zh-CN-XiaohanNeural", "name": "晓涵 (女)", "gender": "female", "description": "中文女声 - 专业"},
                ]
            }
        }
        
        # Get voices for the requested language
        lang_voices = voice_options.get(language.lower(), {})
        
        if not lang_voices:
            return JSONResponse({"error": f"No voices available for language: {language}"}, status_code=404)
        
        return {
            "language": language,
            "voices": lang_voices,
            "total_voices": sum(len(voices) for voices in lang_voices.values())
        }
        
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

@app.get("/voices")
async def get_all_voices():
    """Get all available voices"""
    try:
        all_languages = ["lo", "th", "en", "zh", "ja", "ko"]
        all_voices = {}
        
        for lang in all_languages:
            response = await get_voices(lang)
            if hasattr(response, 'body'):
                # Handle JSONResponse
                continue
            all_voices[lang] = response.get("voices", {})
        
        return {
            "languages": all_voices,
            "supported_languages": all_languages
        }
        
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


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


# RVC Model Management APIs
@app.get("/api/rvc/models")
async def get_rvc_models():
    """ได้รับรายการโมเดล RVC"""
    try:
        from ..tts.rvc_manager import get_rvc_manager
        rvc_manager = get_rvc_manager()
        models = rvc_manager.get_models()
        return models
    except Exception as e:
        tb = traceback.format_exc(limit=5)
        return JSONResponse({"error": str(e), "trace": tb}, status_code=500)


@app.post("/api/rvc/refresh")
async def refresh_rvc_models():
    """รีเฟรชรายการโมเดล RVC"""
    try:
        from ..tts.rvc_manager import get_rvc_manager
        rvc_manager = get_rvc_manager()
        result = rvc_manager.refresh_models()
        return {
            "success": True,
            "message": f"พบโมเดล RVC {result['total_count']} รายการ",
            "data": result
        }
    except Exception as e:
        tb = traceback.format_exc(limit=5)
        return JSONResponse({"error": str(e), "trace": tb}, status_code=500)


@app.post("/api/rvc/upload")
async def upload_rvc_model(file: UploadFile = File(...)):
    """อัปโหลดโมเดล RVC"""
    try:
        from ..tts.rvc_manager import get_rvc_manager
        from pathlib import Path
        import tempfile
        
        rvc_manager = get_rvc_manager()
        
        # สร้างไฟล์ชั่วคราว
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = Path(temp_file.name)
        
        try:
            # อัปโหลดโมเดล
            result = rvc_manager.upload_model(temp_file_path)
            
            if result["success"]:
                return {
                    "success": True,
                    "message": f"อัปโหลดโมเดล {result['model_name']} สำเร็จ",
                    "data": result
                }
            else:
                return JSONResponse({
                    "success": False,
                    "error": result["error"]
                }, status_code=400)
        
        finally:
            # ลบไฟล์ชั่วคราว
            if temp_file_path.exists():
                temp_file_path.unlink()
    
    except Exception as e:
        tb = traceback.format_exc(limit=5)
        return JSONResponse({"error": str(e), "trace": tb}, status_code=500)


@app.delete("/api/rvc/models/{model_name}")
async def delete_rvc_model(model_name: str):
    """ลบโมเดล RVC"""
    try:
        from ..tts.rvc_manager import get_rvc_manager
        rvc_manager = get_rvc_manager()
        result = rvc_manager.delete_model(model_name)
        
        if result["success"]:
            return {
                "success": True,
                "message": f"ลบโมเดล {model_name} สำเร็จ",
                "data": result
            }
        else:
            return JSONResponse({
                "success": False,
                "error": result["error"]
            }, status_code=400)
    
    except Exception as e:
        tb = traceback.format_exc(limit=5)
        return JSONResponse({"error": str(e), "trace": tb}, status_code=500)


@app.get("/api/rvc/download-links")
async def get_rvc_download_links():
    """ได้รับลิงก์สำหรับดาวน์โหลดโมเดล RVC"""
    try:
        from ..tts.rvc_manager import get_rvc_manager
        rvc_manager = get_rvc_manager()
        links = rvc_manager.get_download_links()
        return links
    except Exception as e:
        tb = traceback.format_exc(limit=5)
        return JSONResponse({"error": str(e), "trace": tb}, status_code=500)


@app.get("/api/rvc/status")
async def get_rvc_status():
    """ดูสถานะระบบ RVC"""
    try:
        from ..tts.rvc_manager import get_rvc_manager
        from ..tts.victor_bridge import get_victor_bridge
        
        rvc_manager = get_rvc_manager()
        models = rvc_manager.get_models()
        
        # ตรวจสอบสถานะ TTS-VICTOR
        try:
            bridge = get_victor_bridge()
            victor_status = bridge.get_system_status()
            rvc_available = victor_status.get("rvc_available", False)
        except Exception:
            rvc_available = False
        
        return {
            "rvc_available": rvc_available,
            "models_count": models["total_count"],
            "models_dir": str(rvc_manager.models_dir),
            "models": models["models"],
            "last_refresh": models.get("last_refresh")
        }
    
    except Exception as e:
        tb = traceback.format_exc(limit=5)
        return JSONResponse({"error": str(e), "trace": tb}, status_code=500)


# Multi-Speaker TTS API Endpoints
@app.post("/api/multi-speaker/analyze")
async def analyze_multi_speaker(
    file: UploadFile = File(...),
    huggingface_token: str = Form(None)
):
    """Analyze audio for speaker diarization and gender detection"""
    try:
        # Save uploaded file temporarily
        upload_dir = Path("temp/speaker_analysis")
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        temp_file = upload_dir / f"temp_audio_{uuid.uuid4().hex}.wav"
        
        with open(temp_file, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Create dummy segments for analysis (in real scenario, these come from ASR)
        from ..workflow_types import SpeakerSegment
        dummy_segments = [
            SpeakerSegment(
                segment_id=1,
                speaker="spk1",
                start_time=0.0,
                end_time=5.0,
                language="en",
                text="Analyzing audio..."
            )
        ]
        
        # Run speaker analysis
        analyzed_segments, speaker_profiles = analyze_speakers_from_audio(
            str(temp_file),
            dummy_segments,
            huggingface_token
        )
        
        # Convert profiles to JSON-serializable format
        profiles_data = []
        for profile in speaker_profiles:
            profiles_data.append({
                "speaker_id": profile.speaker_id,
                "gender": profile.gender,
                "confidence": profile.confidence,
                "avg_pitch": profile.avg_pitch,
                "avg_energy": profile.avg_energy,
                "duration": profile.duration,
                "segments_count": profile.segments_count,
                "recommended_tts_voice": profile.recommended_tts_voice
            })
        
        # Cleanup temp file
        try:
            temp_file.unlink()
        except:
            pass
        
        return JSONResponse(content={
            "success": True,
            "speakers": profiles_data,
            "total_speakers": len(speaker_profiles)
        })
        
    except Exception as e:
        return JSONResponse(
            content={"success": False, "error": f"Speaker analysis failed: {str(e)}"}, 
            status_code=500
        )


@app.post("/api/multi-speaker/voice-mappings")
async def set_voice_mappings(
    job_id: str = Form(...),
    mappings: str = Form(...)  # JSON string of voice mappings
):
    """Set voice mappings for multi-speaker TTS"""
    try:
        mappings_data = json.loads(mappings)
        
        # Store voice mappings for the job
        cfg = Config.load()
        mapping_file = cfg.temp_dir / f"voice_mappings_{job_id}.json"
        
        with open(mapping_file, 'w', encoding='utf-8') as f:
            json.dump(mappings_data, f, ensure_ascii=False, indent=2)
        
        return JSONResponse(content={
            "success": True,
            "message": "Voice mappings saved successfully",
            "mappings": mappings_data
        })
        
    except Exception as e:
        return JSONResponse(
            content={"success": False, "error": f"Failed to save voice mappings: {str(e)}"}, 
            status_code=500
        )


@app.get("/api/multi-speaker/voice-mappings/{job_id}")
async def get_voice_mappings(job_id: str):
    """Get voice mappings for a job"""
    try:
        cfg = Config.load()
        mapping_file = cfg.temp_dir / f"voice_mappings_{job_id}.json"
        
        if not mapping_file.exists():
            return JSONResponse(content={
                "success": True,
                "mappings": {},
                "message": "No voice mappings found"
            })
        
        with open(mapping_file, 'r', encoding='utf-8') as f:
            mappings_data = json.load(f)
        
        return JSONResponse(content={
            "success": True,
            "mappings": mappings_data
        })
        
    except Exception as e:
        return JSONResponse(
            content={"success": False, "error": f"Failed to load voice mappings: {str(e)}"}, 
            status_code=500
        )


@app.get("/api/multi-speaker/available-voices")
async def get_available_voices(provider: str = "edge-tts"):
    """Get list of available voices for TTS provider"""
    try:
        voices = {
            "edge-tts": {
                "male": [
                    {"id": "th-TH-NiwatNeural", "name": "Thai Male (Niwat)", "lang": "Thai"},
                    {"id": "lo-LA-ChanthavongNeural", "name": "Lao Male (Chanthavong)", "lang": "Lao"},
                    {"id": "en-US-GuyNeural", "name": "English Male (Guy)", "lang": "English"},
                ],
                "female": [
                    {"id": "th-TH-PremwadeeNeural", "name": "Thai Female (Premwadee)", "lang": "Thai"},
                    {"id": "lo-LA-KeomanyNeural", "name": "Lao Female (Keomany)", "lang": "Lao"},
                    {"id": "en-US-JennyNeural", "name": "English Female (Jenny)", "lang": "English"},
                ]
            },
            "google-cloud": {
                "male": [
                    {"id": "th-TH-Standard-B", "name": "Thai Male (Standard)", "lang": "Thai"},
                    {"id": "th-TH-Wavenet-B", "name": "Thai Male (Wavenet)", "lang": "Thai"},
                ],
                "female": [
                    {"id": "th-TH-Standard-A", "name": "Thai Female (Standard)", "lang": "Thai"},
                    {"id": "th-TH-Wavenet-A", "name": "Thai Female (Wavenet)", "lang": "Thai"},
                ]
            }
        }
        
        return JSONResponse(content={
            "success": True,
            "provider": provider,
            "voices": voices.get(provider, {"male": [], "female": []})
        })
        
    except Exception as e:
        return JSONResponse(
            content={"success": False, "error": f"Failed to get available voices: {str(e)}"}, 
            status_code=500
        )


@app.get("/api/workflow/status")
async def get_workflow_status():
    """Get current workflow system status and capabilities"""
    try:
        cfg = Config.load()
        
        # Check system capabilities
        offline_capabilities = {
            "nllb_available": True,  # Assume NLLB is available
            "edge_tts_available": True,  # Edge TTS is usually available
            "whisper_available": True,  # Whisper is standard
            "rvc_available": _rvc_models_count() > 0,
            "demucs_available": True  # Assume Demucs is available
        }
        
        online_capabilities = {
            "gemini_available": bool(getattr(cfg, 'gemini_api_key', '')),
            "openai_available": bool(getattr(cfg, 'openai_api_key', '')),
            "openrouter_available": bool(getattr(cfg, 'openrouter_api_key', '')),
            "google_cloud_tts_available": bool(getattr(cfg, 'google_cloud_credentials', ''))
        }
        
        # System resources
        import psutil
        system_resources = {
            "cpu_count": psutil.cpu_count(),
            "memory_gb": round(psutil.virtual_memory().total / (1024**3), 1),
            "memory_available_gb": round(psutil.virtual_memory().available / (1024**3), 1),
            "disk_free_gb": round(psutil.disk_usage('.').free / (1024**3), 1)
        }
        
        # Active jobs
        active_jobs = len([j for j in JOBS.values() if j.get("stage") not in ["done", "error", "cancelled"]])
        
        return {
            "success": True,
            "timestamp": datetime.utcnow().isoformat(),
            "workflow_modes": ["enhanced_offline", "online"],
            "current_mode": getattr(cfg, 'processing_mode', 'enhanced_offline'),
            "offline_capabilities": offline_capabilities,
            "online_capabilities": online_capabilities,
            "system_resources": system_resources,
            "active_jobs": active_jobs,
            "recommendations": {
                "offline_ready": all(offline_capabilities.values()),
                "online_ready": any(online_capabilities.values()),
                "optimal_mode": "online" if any(online_capabilities.values()) else "enhanced_offline"
            }
        }
        
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)


@app.post("/api/workflow/validate-config")
async def validate_workflow_config(
    processing_mode: str = Form(...),
    asr_model: str = Form("whisper-medium"),
    offline_translation_engine: str = Form("nllb-local"),
    online_translation_provider: str = Form("gemini"),
    tts_provider: str = Form("edge-tts"),
    api_keys: str = Form("{}")  # JSON string of API keys
):
    """Validate workflow configuration before starting job"""
    try:
        import json
        keys = json.loads(api_keys) if api_keys != "{}" else {}
        
        validation_result = {
            "valid": True,
            "errors": [],
            "warnings": [],
            "recommendations": []
        }
        
        # Validate mode-specific requirements
        if processing_mode == "enhanced_offline":
            if offline_translation_engine == "openrouter-free" and not keys.get("openrouter"):
                validation_result["errors"].append("OpenRouter API key required for free models")
                validation_result["valid"] = False
                
        elif processing_mode == "online":
            provider_key_map = {
                "gemini": "gemini",
                "openai": "openai", 
                "openrouter": "openrouter"
            }
            required_key = provider_key_map.get(online_translation_provider)
            if required_key and not keys.get(required_key):
                validation_result["errors"].append(f"{online_translation_provider.title()} API key required for online mode")
                validation_result["valid"] = False
                
        # TTS validation
        if tts_provider == "google-cloud" and not keys.get("google_cloud"):
            validation_result["warnings"].append("Google Cloud credentials recommended for best TTS quality")
            
        # System resource recommendations
        import psutil
        memory_gb = psutil.virtual_memory().total / (1024**3)
        if asr_model in ["whisper-large", "thonburian"] and memory_gb < 8:
            validation_result["warnings"].append("Large ASR models may require more RAM")
            
        # Add recommendations
        if processing_mode == "enhanced_offline":
            validation_result["recommendations"].append("Offline mode ensures privacy and no API costs")
        else:
            validation_result["recommendations"].append("Online mode provides highest quality translation")
            
        return validation_result
        
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)


# Credential Management API Endpoints
@app.get("/api/credentials")
async def get_credentials():
    """Get all stored credentials"""
    try:
        manager = get_credential_manager()
        
        # Get all platforms with their credentials
        platforms = manager.list_platforms()
        all_credentials = []
        
        for platform_info in platforms:
            platform = platform_info["platform"]
            credentials = manager.get_credentials_by_platform(platform)
            
            for cred in credentials:
                # Don't include encrypted data in response
                all_credentials.append({
                    "id": cred.id,
                    "platform": cred.platform,
                    "credential_type": cred.credential_type,
                    "name": cred.name,
                    "created_at": cred.created_at,
                    "updated_at": cred.updated_at,
                    "expires_at": cred.expires_at,
                    "is_active": cred.is_active,
                    "metadata": cred.metadata
                })
        
        return {
            "success": True,
            "credentials": all_credentials,
            "platforms": platforms
        }
        
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)


@app.post("/api/credentials")
async def create_credential(
    platform: str = Form(...),
    name: str = Form(...),
    credential_type: str = Form(...),
    credential_data: str = Form(...),  # JSON string
    expires_at: str = Form(None)
):
    """Create new credential"""
    try:
        manager = get_credential_manager()
        
        # Parse credential data
        import json
        data = json.loads(credential_data)
        
        # Parse expiration date if provided
        expires_datetime = None
        if expires_at:
            from datetime import datetime
            expires_datetime = datetime.fromisoformat(expires_at.replace('Z', '+00:00'))
        
        # Store credential
        cred_id = manager.store_credential(
            platform=platform,
            credential_type=credential_type,
            name=name,
            credential_data=data,
            expires_at=expires_datetime
        )
        
        return {
            "success": True,
            "credential_id": cred_id,
            "message": "Credential stored successfully"
        }
        
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)


@app.put("/api/credentials/{credential_id}")
async def update_credential(
    credential_id: str,
    credential_data: str = Form(...),  # JSON string
    expires_at: str = Form(None)
):
    """Update existing credential"""
    try:
        manager = get_credential_manager()
        
        # Parse credential data
        import json
        data = json.loads(credential_data)
        
        # Parse expiration date if provided
        expires_datetime = None
        if expires_at:
            from datetime import datetime
            expires_datetime = datetime.fromisoformat(expires_at.replace('Z', '+00:00'))
        
        # Update credential
        success = manager.update_credential(
            credential_id=credential_id,
            credential_data=data,
            expires_at=expires_datetime
        )
        
        if success:
            return {
                "success": True,
                "message": "Credential updated successfully"
            }
        else:
            return JSONResponse({"success": False, "error": "Credential not found"}, status_code=404)
        
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)


@app.delete("/api/credentials/{credential_id}")
async def delete_credential(credential_id: str):
    """Delete credential"""
    try:
        manager = get_credential_manager()
        
        success = manager.delete_credential(credential_id)
        
        if success:
            return {
                "success": True,
                "message": "Credential deleted successfully"
            }
        else:
            return JSONResponse({"success": False, "error": "Credential not found"}, status_code=404)
        
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)


@app.get("/api/credentials/summary")
async def get_credentials_summary():
    """Get credential summary statistics"""
    try:
        manager = get_credential_manager()
        summary = manager.get_credential_summary()
        
        return {
            "success": True,
            **summary
        }
        
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)


@app.post("/api/credentials/{credential_id}/test")
async def test_credential(credential_id: str):
    """Test credential connection"""
    try:
        manager = get_credential_manager()
        
        # Get credential info
        credentials = []
        platforms = manager.list_platforms()
        for platform_info in platforms:
            platform_creds = manager.get_credentials_by_platform(platform_info["platform"])
            credentials.extend(platform_creds)
        
        credential = next((c for c in credentials if c.id == credential_id), None)
        if not credential:
            return JSONResponse({"success": False, "error": "Credential not found"}, status_code=404)
        
        # Get decrypted credential data
        cred_data = manager.get_credential(credential_id)
        if not cred_data:
            return JSONResponse({"success": False, "error": "Failed to decrypt credential"}, status_code=500)
        
        # Test based on platform
        platform = credential.platform
        
        if platform == "openrouter":
            # Test OpenRouter API key
            api_key = cred_data.get("api_key")
            if not api_key:
                return {"success": False, "error": "API key not found"}
            
            import requests
            headers = {"Authorization": f"Bearer {api_key}"}
            response = requests.get("https://openrouter.ai/api/v1/models", headers=headers, timeout=10)
            
            if response.status_code == 200:
                return {"success": True, "message": "OpenRouter API key is valid"}
            else:
                return {"success": False, "error": f"API test failed: {response.status_code}"}
        
        elif platform == "openai":
            # Test OpenAI API key
            api_key = cred_data.get("api_key")
            if not api_key:
                return {"success": False, "error": "API key not found"}
            
            import requests
            headers = {"Authorization": f"Bearer {api_key}"}
            response = requests.get("https://api.openai.com/v1/models", headers=headers, timeout=10)
            
            if response.status_code == 200:
                return {"success": True, "message": "OpenAI API key is valid"}
            else:
                return {"success": False, "error": f"API test failed: {response.status_code}"}
        
        elif platform == "gemini":
            # Test Gemini API key
            api_key = cred_data.get("api_key")
            if not api_key:
                return {"success": False, "error": "API key not found"}
            
            import requests
            url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                return {"success": True, "message": "Gemini API key is valid"}
            else:
                return {"success": False, "error": f"API test failed: {response.status_code}"}
        
        elif platform in ["youtube", "facebook", "tiktok"]:
            # OAuth credentials - just check if required fields exist
            if platform == "youtube":
                required_fields = ["client_id", "client_secret"]
            elif platform == "facebook":
                required_fields = ["app_id", "app_secret"]
            elif platform == "tiktok":
                required_fields = ["client_key", "client_secret"]
            
            missing_fields = [field for field in required_fields if not cred_data.get(field)]
            if missing_fields:
                return {"success": False, "error": f"Missing required fields: {', '.join(missing_fields)}"}
            
            return {"success": True, "message": f"{platform.title()} credentials are properly configured"}
        
        elif platform == "google_cloud":
            # Test Google Cloud credentials
            credentials_json = cred_data.get("credentials_json")
            if not credentials_json:
                return {"success": False, "error": "Service account JSON not found"}
            
            try:
                import json
                json.loads(credentials_json)  # Validate JSON format
                return {"success": True, "message": "Google Cloud credentials JSON is valid"}
            except json.JSONDecodeError:
                return {"success": False, "error": "Invalid JSON format"}
        
        else:
            return {"success": False, "error": f"Testing not implemented for platform: {platform}"}
        
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)


@app.post("/api/credentials/cleanup-expired")
async def cleanup_expired_credentials():
    """Clean up expired credentials"""
    try:
        manager = get_credential_manager()
        count = manager.cleanup_expired()
        
        return {
            "success": True,
            "cleaned_up": count,
            "message": f"Cleaned up {count} expired credentials"
        }
        
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)


# RVC API Endpoints (Legacy paths for backward compatibility)
@app.get("/rvc/download-links")
async def get_rvc_download_links_legacy():
    """Get RVC download links (legacy endpoint)"""
    return await get_rvc_download_links()


@app.get("/rvc/status")
async def get_rvc_status_legacy():
    """Get RVC status (legacy endpoint)"""
    return await get_rvc_status()


@app.get("/rvc/models")
async def get_rvc_models_legacy():
    """Get RVC models (legacy endpoint)"""
    return await get_rvc_models()


@app.post("/rvc/refresh")
async def refresh_rvc_models_legacy():
    """Refresh RVC models (legacy endpoint)"""
    return await refresh_rvc_models()


@app.post("/rvc/upload")
async def upload_rvc_model_legacy(file: UploadFile = File(...)):
    """Upload RVC model (legacy endpoint)"""
    return await upload_rvc_model(file)


@app.delete("/rvc/models/{model_name}")
async def delete_rvc_model_legacy(model_name: str):
    """Delete RVC model (legacy endpoint)"""
    return await delete_rvc_model(model_name)


@app.post("/api/process-url")
async def process_url_endpoint(
    url: str = Form(..., description="URL ของวิดีโอที่ต้องการแปล"),
    source_language: str = Form("auto", description="ภาษาต้นฉบับ"),
    target_language: str = Form("lo", description="ภาษาปลายทาง"),
    translation_backend: str = Form("offline", description="ระบบแปลภาษา"),
    processing_mode: str = Form("enhanced_offline", description="โหมดการประมวลผล"),
    tts_engine: str = Form("edge_tts", description="เครื่อง TTS"),
    voice_type: str = Form("female", description="ประเภทเสียง"),
    lao_voice: str = Form("lo-LA-KeomanyNeural", description="เสียงภาษาลาว"),
    background_tasks: BackgroundTasks = None
):
    """API endpoint สำหรับการประมวลผล URL วิดีโอโดยตรง"""
    try:
        # ตรวจสอบ URL
        if not url or not url.strip():
            return JSONResponse({
                "error": "กรุณาใส่ URL ที่ถูกต้อง"
            }, status_code=400)
        
        url = url.strip()
        
        # ตรวจสอบรูปแบบ URL
        import re
        url_pattern = re.compile(r'^https?://.+\..+')
        if not url_pattern.match(url):
            return JSONResponse({
                "error": "รูปแบบ URL ไม่ถูกต้อง (ต้องขึ้นต้นด้วย http:// หรือ https://)"
            }, status_code=400)
        
        # ตรวจสอบประเภท URL ที่รองรับ
        supported_patterns = {
            'youtube': r'(?:youtube\.com|youtu\.be)',
            'facebook': r'facebook\.com',
            'google_drive': r'drive\.google\.com',
            'direct_video': r'\.(mp4|avi|mov|mkv|wmv|flv|webm|m4v)$'
        }
        
        url_type = 'other'
        for platform, pattern in supported_patterns.items():
            if re.search(pattern, url, re.IGNORECASE):
                url_type = platform
                break
        
        print(f"🔍 URL Type: {url_type} - {url}")
        
        # สร้าง job ID
        job_id = str(uuid.uuid4())
        
        # สร้าง configuration
        cfg = Config.load()
        cfg.source_language = source_language
        cfg.target_language = target_language
        cfg.translation_backend = translation_backend
        cfg.processing_mode = processing_mode
        cfg.tts_engine = tts_engine
        cfg.voice_type = voice_type
        cfg.edge_tts_voice_default = lao_voice
        
        # ตั้งค่า temp directory สำหรับ job นี้
        job_temp_dir = cfg.temp_dir / f"url_job_{job_id}"
        job_temp_dir.mkdir(parents=True, exist_ok=True)
        cfg.temp_dir = job_temp_dir
        
        # เริ่มต้น job
        JOBS[job_id] = {
            "stage": "processing_url", 
            "detail": "กำลังประมวลผล URL...", 
            "result": None, 
            "logs": [],
            "url": url,
            "url_type": url_type,
            "created_at": datetime.now().isoformat()
        }
        
        # ประมวลผล URL
        try:
            print(f"🔄 เริ่มประมวลผล URL: {url}")
            input_handler = get_input_handler(job_temp_dir)
            input_info = await input_handler.process_input(url, target_format="mp4")
            
            if input_info.error_message:
                error_msg = input_info.error_message
                print(f"❌ URL processing failed: {error_msg}")
                
                # แปลง error message ให้เข้าใจง่ายขึ้น
                if "Cannot parse data" in error_msg:
                    error_msg = "ไม่สามารถเข้าถึงวิดีโอนี้ได้ (อาจเป็นวิดีโอส่วนตัวหรือลบแล้ว)"
                elif "Failed to retrieve file url" in error_msg:
                    error_msg = "ไม่สามารถเข้าถึงไฟล์ Google Drive ได้ (ตรวจสอบสิทธิ์การเข้าถึง)"
                elif "404" in error_msg:
                    error_msg = "ไม่พบไฟล์ที่ URL นี้"
                elif "403" in error_msg:
                    error_msg = "ไม่มีสิทธิ์เข้าถึงวิดีโอนี้"
                
                JOBS[job_id]["stage"] = "failed"
                JOBS[job_id]["detail"] = f"URL processing failed: {error_msg}"
                return JSONResponse({
                    "error": error_msg,
                    "job_id": job_id,
                    "url_type": url_type
                }, status_code=400)
            
            input_source = input_info.processed_path
            JOBS[job_id]["stage"] = "url_processed"
            JOBS[job_id]["detail"] = f"URL processed successfully: {input_info.input_type.value}"
            JOBS[job_id]["input_info"] = {
                "input_type": input_info.input_type.value,
                "file_size": input_info.file_size,
                "duration": input_info.duration,
                "audio_quality": input_info.audio_quality.value
            }
            
            print(f"✅ URL processed successfully: {input_info.input_type.value}")
            
        except Exception as e:
            error_msg = str(e)
            print(f"❌ URL processing error: {error_msg}")
            
            # แปลง error message
            if "Cannot parse data" in error_msg:
                error_msg = "ไม่สามารถเข้าถึงวิดีโอนี้ได้ (อาจเป็นวิดีโอส่วนตัวหรือลบแล้ว)"
            elif "Failed to retrieve file url" in error_msg:
                error_msg = "ไม่สามารถเข้าถึงไฟล์ Google Drive ได้ (ตรวจสอบสิทธิ์การเข้าถึง)"
            elif "404" in error_msg:
                error_msg = "ไม่พบไฟล์ที่ URL นี้"
            elif "403" in error_msg:
                error_msg = "ไม่มีสิทธิ์เข้าถึงวิดีโอนี้"
            
            JOBS[job_id]["stage"] = "failed"
            JOBS[job_id]["detail"] = f"URL processing error: {error_msg}"
            return JSONResponse({
                "error": error_msg,
                "job_id": job_id,
                "url_type": url_type
            }, status_code=400)
        
        # เริ่มต้นการแปล
        def _run_translation():
            try:
                cb = _progress_cb_factory(job_id)
                JOBS[job_id]["stage"] = "translating"
                JOBS[job_id]["detail"] = "กำลังแปลวิดีโอ..."
                
                out = run_pipeline(input_source, cfg, progress_cb=cb, job_id=job_id)
                
                JOBS[job_id]["stage"] = "completed"
                JOBS[job_id]["status"] = "completed"
                JOBS[job_id]["result"] = str(out)
                JOBS[job_id]["output_path"] = str(out)
                JOBS[job_id]["detail"] = "การแปลเสร็จสิ้นแล้ว"
                
            except Exception as ex:
                JOBS[job_id]["stage"] = "failed"
                JOBS[job_id]["status"] = "failed"
                JOBS[job_id]["error"] = str(ex)
                JOBS[job_id]["detail"] = f"Translation failed: {str(ex)}"
                import traceback
                traceback.print_exc()
        
        # รันการแปลใน background
        background_tasks.add_task(_run_translation)
        
        # ตั้งเวลาลบไฟล์ชั่วคราว
        background_tasks.add_task(schedule_file_cleanup, str(job_temp_dir), 3600)  # 1 ชั่วโมง
        
        return {
            "job_id": job_id,
            "status": "started",
            "message": "เริ่มต้นการแปลวิดีโอจาก URL แล้ว",
            "url": url,
            "input_info": JOBS[job_id].get("input_info", {})
        }
        
    except Exception as e:
        tb = traceback.format_exc(limit=5)
        return JSONResponse({
            "error": f"Failed to process URL: {str(e)}", 
            "trace": tb
        }, status_code=500)


@app.get("/api/job-status/{job_id}")
async def get_job_status(job_id: str):
    """ดูสถานะของ job ที่กำลังประมวลผล"""
    if job_id not in JOBS:
        return JSONResponse({"error": "Job not found"}, status_code=404)
    
    job = JOBS[job_id]
    return {
        "job_id": job_id,
        "stage": job.get("stage"),
        "detail": job.get("detail"),
        "status": job.get("status"),
        "result": job.get("result"),
        "output_path": job.get("output_path"),
        "error": job.get("error"),
        "url": job.get("url"),
        "created_at": job.get("created_at"),
        "logs": job.get("logs", [])
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8181)
