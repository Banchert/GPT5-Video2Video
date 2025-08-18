from __future__ import annotations
from pathlib import Path
import math
import tempfile
import time
import asyncio
from typing import List, Callable, Optional
import traceback
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn

from .config import Config
from .utils.logger import get_logger
from .utils.device_manager import device_manager, get_device
from .utils.download import load_input
from .utils.ffmpeg import media_info, extract_audio, replace_audio, concat_wavs, ensure_ffmpeg
from .asr.whisper_asr import transcribe
from .translation.translator import translate_segments_backend
from .tts.edge_tts_engine import synthesize_segments_enhanced
from .tts.tts_cache import get_tts_cache
from .tts.multi_speaker_tts import generate_multi_speaker_audio, MultiSpeakerTTS
from .workflow_types import AudioAsset
from .voice.voice_matching import match_speakers_to_voices
from .utils.timestamp_manager import TimestampManager, TimestampSegment, SpeakerProfile
from .utils.segment_rebalancer import rebalance_segments
from .diarization.advanced_diarization import AdvancedDiarization, SimpleDiarization
from .asr.speaker_analyzer import analyze_speakers_from_audio, SpeakerProfile as NewSpeakerProfile
from .voice.voice_type import VoiceType
from .sound_event_filter import SoundFilterSettings, apply_sound_event_filter
from .utils.ffmpeg import force_duration_exact
from .utils.checkpoint import CheckpointManager

# Lightweight MVP narration (no-vision) helper
def _generate_autonarration_script(duration_s: float, style: str) -> list[tuple[float, float, str]]:
    """Generate a simple narration script timeline based on duration.
    MVP: split into ~10s beats with templated text according to style.
    Returns list of (start, end, text).
    """
    beat = 10.0
    segments = []
    cursor = 0.0
    i = 0
    while cursor < duration_s - 0.01:
        end = min(duration_s, cursor + beat)
        if style.lower() in ("funny", "comedy"):
            txt = f"ช่วงที่ {i+1}: เหตุการณ์ชวนยิ้มกำลังเกิดขึ้น..."
        elif style.lower() in ("adventure", "ผจญภัย"):
            txt = f"ช่วงที่ {i+1}: การผจญภัยยังเดินหน้า ทุกวินาทีมีความหมาย..."
        elif style.lower() in ("documentary", "สารคดี"):
            txt = f"ช่วงที่ {i+1}: เรากำลังเฝ้าดูฉากสำคัญเพื่อทำความเข้าใจบริบท..."
        else:
            txt = f"ช่วงที่ {i+1}: เหตุการณ์กำลังก้าวต่อไปอย่างเงียบงัน..."
        segments.append((cursor, end, txt))
        cursor = end
        i += 1
    return segments

def _run_autonomous_narration(video_path: Path, cfg: Config, progress_cb: ProgressCallback) -> Path:
    """MVP autonomous narration flow without vision grounding.
    1) compute duration
    2) build narration timeline
    3) synthesize TTS for each segment using narrator voice
    4) concatenate and mux back to video
    """
    _report(progress_cb, "autonarration", "Generating autonomous narration script")
    duration_s, _ = media_info(str(video_path))
    timeline = _generate_autonarration_script(duration_s, cfg.autonarration_style)

    # Decide narrator voice
    narrator_voice = cfg.autonarration_narrator_voice.strip()
    if not narrator_voice:
        tgt = (cfg.target_language or "th").lower()
        if tgt.startswith("lo"):
            narrator_voice = "lo-LA-ChanthavongNeural"
        elif tgt.startswith("th"):
            narrator_voice = "th-TH-NiwatNeural"
        elif tgt.startswith("en"):
            narrator_voice = "en-US-JennyNeural"
        else:
            narrator_voice = cfg.edge_tts_voice_default

    # Synthesize per segment
    work_dir = video_path.parent
    tts_dir = work_dir / "tts"
    tts_dir.mkdir(exist_ok=True)
    assets: list[AudioAsset] = []

    from .tts.edge_tts_engine import synthesize_segments_enhanced
    from .workflow_types import SpeakerSegment, TranslatedSegment

    fake_segments = []
    for idx, (start, end, text) in enumerate(timeline):
        base = SpeakerSegment(segment_id=idx, speaker="narrator", start_time=start, end_time=end, language=cfg.target_language, text=text)
        tr = TranslatedSegment(base=base, translated_text=text, target_language=cfg.target_language)
        fake_segments.append(tr)

    _report(progress_cb, "tts", f"Synthesizing narrator voice: {narrator_voice}")
    raw_assets = synthesize_segments_enhanced(
        fake_segments,
        narrator_voice,
        tts_dir,
        on_segment=None,
        enable_mixed_language=False,
        speaker_profiles=None,
        max_concurrency=2,
        engine="victor"  # ใช้ TTS-VICTOR สำหรับ narration
    )

    # Ensure exact timing per planned segment
    fixed_assets: list[AudioAsset] = []
    for seg, asset in zip(fake_segments, raw_assets):
        exact = tts_dir / f"exact_{seg.base.segment_id:04d}.wav"
        target_dur = max(0.01, seg.base.end_time - seg.base.start_time)
        try:
            force_duration_exact(asset.path, str(exact), target_dur)
            fixed_assets.append(AudioAsset(path=str(exact), start_time=seg.base.start_time, end_time=seg.base.end_time))
        except Exception:
            # fallback to original
            fixed_assets.append(asset)

    # Render to single wav and mux
    out_voice_wav = work_dir / "autonarration.wav"
    _render_assets_to_wav(fixed_assets, out_voice_wav)

    out_video = Path(cfg.output_path) if cfg.output_path else (cfg.output_dir / f"{video_path.stem}.narrated.{cfg.target_language}.mp4")
    replace_audio(str(video_path), str(out_voice_wav), str(out_video))
    return out_video

console = Console()
logger = get_logger(__name__)


ProgressCallback = Optional[Callable[[str, str], None]]


def _report(cb: ProgressCallback, stage: str, detail: str) -> None:
    if cb:
        try:
            cb(stage, detail)
        except Exception:
            pass


def _stage(cb: ProgressCallback, name: str, fn: Callable[[], None]):
    try:
        fn()
    except Exception as e:
        _report(cb, "error", f"{name}_FAIL: {e}")
        logger.exception(f"Stage {name} failed")
        raise


def _validate_limits(video_path: str, cfg: Config) -> None:
    duration_s, size_bytes = media_info(video_path)
    size_mb = size_bytes / (1024 * 1024)
    if cfg.max_file_mb and size_mb > cfg.max_file_mb:
        raise ValueError(f"File size {size_mb:.1f} MB exceeds limit {cfg.max_file_mb} MB")
    if cfg.max_duration_min and (duration_s / 60) > cfg.max_duration_min:
        raise ValueError(f"Duration {duration_s/60:.1f} min exceeds limit {cfg.max_duration_min} min")


def _chunk_ranges(total_duration: float, chunk_seconds: int) -> List[tuple[float, float]]:
    if chunk_seconds <= 0:
        return [(0.0, total_duration)]
    chunks = []
    start = 0.0
    while start < total_duration - 0.01:
        end = min(total_duration, start + chunk_seconds)
        chunks.append((start, end))
        start = end
    return chunks


def _render_assets_to_wav(assets: List[AudioAsset], out_wav: Path) -> None:
    from .utils.ffmpeg import run, ensure_ffmpeg
    ensure_ffmpeg()

    temp_dir = out_wav.parent
    wavs: List[str] = []
    cursor = 0.0
    
    # เรียงลำดับ assets ตาม start_time
    sorted_assets = sorted(assets, key=lambda x: x.start_time)
    
    for a in sorted_assets:
        # เพิ่ม silence ถ้าจำเป็น
        if a.start_time > cursor:
            silence = temp_dir / f"silence_{int(cursor*1000)}.wav"
            dur = max(0.0, a.start_time - cursor)
            if dur > 0.01:  # เพิ่ม silence เฉพาะถ้าความยาวมากกว่า 10ms
                run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r=16000:cl=mono", "-t", f"{dur:.6f}", str(silence)])
                wavs.append(str(silence))
            cursor = a.start_time
        
        # เพิ่มไฟล์เสียง TTS
        if Path(a.path).exists():
            wavs.append(a.path)
            cursor = a.end_time
        else:
            logger.warning(f"TTS file not found: {a.path}")
    
    # รวมไฟล์เสียงทั้งหมด
    if wavs:
        concat_wavs(wavs, str(out_wav))
    else:
        # สร้างไฟล์เสียงเงียบถ้าไม่มีไฟล์เสียง
        run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono", "-t", "1.0", str(out_wav)])


def run_pipeline(input_path_or_url: str, cfg: Config, progress_cb: ProgressCallback = None, job_id: Optional[str] = None) -> Path:
    try:
        ensure_ffmpeg()
        
        # Log device selection and GPU status
        device_status = device_manager.get_device_status()
        selected_device = get_device(mode="auto", task="general")
        
        console.print(f"🖥️ Device Status:")
        console.print(f"   Available devices: {device_status['available_devices']}")
        console.print(f"   Selected device: [bold green]{selected_device}[/bold green]")
        
        if selected_device == "cuda" and 'cuda' in device_status.get('device_info', {}):
            cuda_info = device_status['device_info']['cuda']
            gpu_name = cuda_info.get('name', cuda_info.get('device_name', 'CUDA Device'))
            gpu_memory = cuda_info.get('memory', cuda_info.get('total_memory', 'Unknown'))
            console.print(f"   GPU: {gpu_name}")
            console.print(f"   GPU Memory: {gpu_memory}")
        elif selected_device == "mps" and 'mps' in device_status.get('device_info', {}):
            mps_info = device_status['device_info']['mps']
            gpu_name = mps_info.get('name', mps_info.get('device_name', 'MPS Device'))
            console.print(f"   GPU: {gpu_name}")
        
        logger.info(f"Pipeline starting with device: {selected_device}")
        _report(progress_cb, "device_info", f"Using device: {selected_device}")
        _report(progress_cb, "start", "Starting job")
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[bold blue]{task.description}"),
            BarColumn(),
            TextColumn("{task.completed}/{task.total}"),
            TimeElapsedColumn(),
            transient=False,
            console=console,
        ) as progress:
            t_download = progress.add_task("Downloading/Preparing input", total=1)
            if job_id:
                working_dir = cfg.temp_dir / f"web_{job_id}"
            else:
                # Create safe directory name from input path/URL
                import re
                import hashlib
                if input_path_or_url.startswith(('http://', 'https://')):
                    # For URLs, create hash-based name
                    url_hash = hashlib.md5(input_path_or_url.encode()).hexdigest()[:8]
                    safe_name = f"job_url_{url_hash}"
                else:
                    # For files, sanitize filename
                    safe_name = re.sub(r'[<>:"/\\|?*]', '_', Path(input_path_or_url).stem)
                    safe_name = f"job_{safe_name}"
                working_dir = cfg.temp_dir / safe_name
            working_dir.mkdir(parents=True, exist_ok=True)
            
            # Initialize Timestamp Manager
            timestamp_manager = TimestampManager(working_dir)
            
            _report(progress_cb, "prepare", "Loading input")
            video_path = load_input(input_path_or_url, working_dir)
            progress.advance(t_download)

            # Video trimming stage (if enabled)
            if cfg.trim_enabled and cfg.trim_start_time >= 0 and cfg.trim_end_time > cfg.trim_start_time:
                t_trim = progress.add_task("Trimming video", total=1)
                _report(progress_cb, "trim", f"Trimming video from {cfg.trim_start_time}s to {cfg.trim_end_time}s")
                
                def _do_trim():
                    nonlocal video_path
                    trimmed_video = working_dir / "trimmed_video.mp4"
                    from .utils.ffmpeg import trim_video
                    trim_video(
                        str(video_path),
                        str(trimmed_video),
                        cfg.trim_start_time,
                        cfg.trim_end_time,
                        fast_copy=True
                    )
                    video_path = trimmed_video
                
                _stage(progress_cb, "TRIM", _do_trim)
                progress.advance(t_trim)

            _report(progress_cb, "validate", "Validating limits")
            _stage(progress_cb, "VALIDATE", lambda: _validate_limits(str(video_path), cfg))
            duration_s, _ = media_info(str(video_path))

            t_audio = progress.add_task("Extracting audio", total=1)
            _report(progress_cb, "audio_extract", "Extracting audio")
            audio_wav = working_dir / "audio_16k_mono.wav"
            _stage(progress_cb, "EXTRACT", lambda: extract_audio(str(video_path), str(audio_wav), sr=16000))
            progress.advance(t_audio)

            # If autonomous narration is enabled/forced and audio likely has no speech, branch early
            if cfg.autonarration_enable or cfg.autonarration_force:
                try:
                    import subprocess, tempfile
                    # Use silencedetect to estimate if mostly silent (quick heuristic)
                    tmp_log = tempfile.NamedTemporaryFile(delete=False, suffix=".log"); tmp_log.close()
                    cmd = [
                        "ffmpeg","-i", str(audio_wav),
                        "-af","silencedetect=noise=-35dB:d=1", "-f","null","-"
                    ]
                    subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                    # For MVP: always branch if forced; if not forced, still branch (no strong detection needed)
                    if cfg.autonarration_force or cfg.autonarration_enable:
                        _report(progress_cb, "autonarration", "Running autonomous narration mode")
                        out_vid = _run_autonomous_narration(video_path, cfg, progress_cb)
                        console.print(f"✅ Done: {out_vid}")
                        _report(progress_cb, "done", str(out_vid))
                        return out_vid
                except Exception:
                    pass

            # New: Audio Separation Stage (if enabled)
            vocals_wav = None
            instrumental_wav = None
            if cfg.enable_audio_separation:
                t_separation = progress.add_task("Separating vocals from music", total=1)
                _report(progress_cb, "separation", "Separating vocals from background music using Demucs")
                
                def _do_separation():
                    nonlocal vocals_wav, instrumental_wav
                    try:
                        from .utils.audio_separation import separate_audio_sync
                        separation_dir = working_dir / "separation"
                        logger.info(f"🎵 Starting audio separation with model: {cfg.demucs_model}")
                        logger.info(f"📁 Input audio: {audio_wav}, Output dir: {separation_dir}")
                        
                        # Pass device="auto" to demucs wrapper to avoid invalid device strings
                        vocals_wav, instrumental_wav = separate_audio_sync(
                            str(audio_wav),
                            separation_dir,
                            model_name=cfg.demucs_model,
                            device="auto",
                        )
                        
                        if vocals_wav and instrumental_wav:
                            logger.info(f"✅ Audio separation successful!")
                            logger.info(f"🎤 Vocals: {vocals_wav}")
                            logger.info(f"🎵 Instrumental: {instrumental_wav}")
                            
                            # Use separated vocals for ASR
                            import shutil
                            shutil.copy2(vocals_wav, audio_wav)
                            logger.info("🎤 Using separated vocals for ASR processing")
                        else:
                            logger.warning("⚠️ Audio separation returned empty paths")
                            vocals_wav = None
                            instrumental_wav = None
                            
                    except ImportError as ie:
                        # Demucs not installed; log and continue without separation
                        logger.warning(f"❌ Audio separation skipped (Demucs missing): {ie}")
                        vocals_wav = None
                        instrumental_wav = None
                    except Exception as e:
                        # Any other failure: skip separation but continue pipeline
                        logger.error(f"❌ Audio separation failed: {e}")
                        logger.exception("Full traceback:")
                        vocals_wav = None
                        instrumental_wav = None
                
                _stage(progress_cb, "SEPARATION", _do_separation)
                progress.advance(t_separation)

            # Enhanced: Speaker Diarization + Gender Detection Stage
            t_diarization = progress.add_task("Speaker Diarization & Voice Analysis", total=1)
            _report(progress_cb, "diarization", "Running enhanced speaker diarization with gender detection")
            
            diarization_results = []
            speaker_profiles = {}
            new_speaker_profiles = []  # For multi-speaker TTS
            
            def _do_diarization():
                nonlocal diarization_results, speaker_profiles, new_speaker_profiles
                
                try:
                    # Check if multi-speaker system is enabled
                    enable_multi_speaker = getattr(cfg, 'enable_multi_speaker_tts', False)
                    
                    if enable_multi_speaker:
                        # Check if ASR has been run first
                        if 'asr' not in locals() or not asr or not hasattr(asr, 'segments'):
                            _report(progress_cb, "speaker_analysis_skip", "Skipping speaker analysis - ASR not yet complete")
                            return
                            
                        # Use new speaker analyzer for enhanced speaker analysis
                        _report(progress_cb, "speaker_analysis", "Running enhanced speaker analysis with gender detection")
                        
                        # Convert ASR segments to SpeakerSegments for analysis
                        from .workflow_types import SpeakerSegment
                        asr_segments = []
                        for i, seg in enumerate(asr.segments):
                            speaker_seg = SpeakerSegment(
                                segment_id=i,
                                speaker=f"spk{i % 2 + 1}",  # Default alternating speakers
                                start_time=seg.start,
                                end_time=seg.end,
                                language=seg.language or 'en',
                                text=seg.text
                            )
                            asr_segments.append(speaker_seg)
                        
                        # Run enhanced speaker analysis
                        huggingface_token = getattr(cfg, 'huggingface_token', None)
                        analyzed_segments, new_speaker_profiles = analyze_speakers_from_audio(
                            str(audio_wav), 
                            asr_segments, 
                            huggingface_token
                        )
                        
                        # Convert new profiles to old format for compatibility
                        for new_profile in new_speaker_profiles:
                            old_profile = SpeakerProfile(
                                speaker_id=new_profile.speaker_id,
                                voice_type=VoiceType.MALE_ADULT if new_profile.gender == 'male' else VoiceType.FEMALE_ADULT,
                                edge_tts_voice=new_profile.recommended_tts_voice,
                                gender=new_profile.gender,
                                age_group="adult",
                                confidence=new_profile.confidence
                            )
                            speaker_profiles[new_profile.speaker_id] = old_profile
                            timestamp_manager.add_speaker_profile(old_profile)
                        
                        logger.info(f"Enhanced speaker analysis completed: {len(new_speaker_profiles)} speakers detected")
                        
                    else:
                        # Use legacy diarization system
                        if hasattr(cfg, 'pyannote_auth_token') and cfg.pyannote_auth_token:
                            diarizer = AdvancedDiarization(
                                pyannote_auth_token=cfg.pyannote_auth_token,
                                device=cfg.device
                            )
                        else:
                            diarizer = SimpleDiarization()
                        
                        diarization_results, speaker_profiles = diarizer.process_audio(
                            str(audio_wav), working_dir
                        )
                        
                        # Add speaker profiles to timestamp manager
                        for profile in speaker_profiles.values():
                            timestamp_manager.add_speaker_profile(profile)
                        
                        logger.info(f"Legacy diarization completed: {len(diarization_results)} segments, {len(speaker_profiles)} speakers")
                    
                except Exception as e:
                    logger.warning(f"Speaker analysis failed, continuing with default speaker: {e}")
                    # Create default speaker profile
                    default_profile = SpeakerProfile(
                        speaker_id="speaker_0",
                        voice_type=VoiceType.MALE_ADULT,
                        edge_tts_voice=cfg.edge_tts_voice_default,
                        gender="unknown",
                        age_group="unknown",
                        confidence=0.5
                    )
                    speaker_profiles["speaker_0"] = default_profile
                    timestamp_manager.add_speaker_profile(default_profile)
            
            _stage(progress_cb, "DIARIZATION", _do_diarization)
            progress.advance(t_diarization)

            # Character Assignment Override (Speaker → Character Profile)
            def _apply_character_mapping():
                try:
                    if not cfg.allow_character_override:
                        return
                    mapping_path = cfg.character_mapping_file if cfg.character_mapping_file else None
                    if not mapping_path:
                        return
                    import json
                    if not Path(mapping_path).exists():
                        return
                    with open(mapping_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    # Support both flat dict {"SPK1": {...}} and nested {"speaker_map": {...}}
                    speaker_map = data.get("speaker_map", data)

                    def role_to_voice_type(role: str) -> VoiceType:
                        r = (role or "").strip().lower()
                        # Normalize common Thai role labels
                        if any(k in r for k in ["เด็กชาย", "ชายวัยเด็ก", "boy", "teen male"]):
                            return VoiceType.MALE_CHILD
                        if any(k in r for k in ["เด็กหญิง", "หญิงวัยเด็ก", "girl", "teen female"]):
                            return VoiceType.FEMALE_CHILD
                        if any(k in r for k in ["ชายสูงอายุ", "ผู้ชายสูงอายุ", "คนแก่ชาย", "elder male", "old man"]):
                            return VoiceType.MALE_ELDER
                        if any(k in r for k in ["หญิงสูงอายุ", "ผู้หญิงสูงอายุ", "คนแก่หญิง", "elder female", "old woman"]):
                            return VoiceType.FEMALE_ELDER
                        if any(k in r for k in ["ผู้ชายวัยกลางคน", "ชายวัยผู้ใหญ่", "ชายผู้ใหญ่", "male adult", "man"]):
                            return VoiceType.MALE_ADULT
                        if any(k in r for k in ["ผู้หญิงวัยกลางคน", "หญิงวัยผู้ใหญ่", "หญิงผู้ใหญ่", "female adult", "woman"]):
                            return VoiceType.FEMALE_ADULT
                        return VoiceType.MALE_ADULT

                    # Apply overrides
                    overrides = 0
                    for spk_id, overrides_dict in speaker_map.items():
                        if spk_id not in speaker_profiles:
                            continue
                        ov_role = overrides_dict.get("role") or overrides_dict.get("voice_type")
                        ov_edge_voice = overrides_dict.get("edge_tts_voice") or overrides_dict.get("voice")
                        try:
                            if ov_role:
                                speaker_profiles[spk_id].voice_type = role_to_voice_type(ov_role)
                            if ov_edge_voice:
                                speaker_profiles[spk_id].edge_tts_voice = ov_edge_voice
                            overrides += 1
                        except Exception:
                            continue
                    if overrides:
                        _report(progress_cb, "character_map", f"Applied character overrides: {overrides}")
                except Exception as e:
                    logger.warning(f"Character mapping override failed: {e}")

            _apply_character_mapping()

            t_asr = progress.add_task("ASR & language detection", total=1)
            _report(progress_cb, "asr", "Running ASR and language detection")
            asr = None
            def _do_asr():
                nonlocal asr, cfg
                # Set timeout based on audio duration (minimum 5 minutes, maximum 20 minutes)
                import os
                try:
                    # Get file size to estimate processing time
                    file_size_mb = os.path.getsize(str(audio_wav)) / (1024 * 1024)
                    # Estimate timeout: 30 seconds per MB, minimum 300s (5min), maximum 1200s (20min)
                    timeout = max(300, min(1200, int(file_size_mb * 30)))
                    console.print(f"⏱️ ASR timeout set to {timeout}s based on file size ({file_size_mb:.1f}MB)")
                except:
                    timeout = 600  # Default 10 minutes
                
                # Check for Thai language target and enable Thonburian Whisper if appropriate
                if cfg.target_language and cfg.target_language.lower().startswith('th'):
                    try:
                        from .asr.thai_asr_init import init_thai_asr
                        # Initialize Thai ASR if target is Thai
                        cfg = init_thai_asr(cfg)
                        if cfg.use_thonburian_whisper:
                            console.print("🇹🇭 Using Thonburian Whisper model for enhanced Thai ASR")
                    except ImportError:
                        console.print("⚠️ Thai ASR enhancement module not found, using standard Whisper")
                    except Exception as e:
                        console.print(f"⚠️ Could not initialize Thai ASR: {e}")
                
                asr = transcribe(str(audio_wav), device=cfg.device, timeout=timeout, config=cfg)
            _stage(progress_cb, "ASR", _do_asr)
            progress.advance(t_asr)

            console.print(f"🔤 Detected language: [bold]{asr.language.code}[/bold] (p={asr.language.probability:.2f})")
            _report(progress_cb, "lang", f"Detected language: {asr.language.code} (p={asr.language.probability:.2f})")
            try:
                preview = "\n".join(s.text for s in asr.segments[:20])
                _report(progress_cb, "transcript", preview)
            except Exception:
                pass

            # Rebalance segments before translation
            t_rebal = progress.add_task("Rebalancing segments", total=1)
            _report(progress_cb, "rebalance", "Rebalancing segments for readability and timing")
            def _do_rebalance():
                nonlocal asr
                if asr and asr.segments:
                    asr.segments = rebalance_segments(asr.segments, cfg)
            _stage(progress_cb, "REBALANCE", _do_rebalance)
            progress.advance(t_rebal)

            t_trans = progress.add_task("Translating", total=1)
            _report(progress_cb, "translate", f"Translating to {cfg.target_language}")
            
            # Enhanced Mode-based Translation Selection with improved workflow
            api_key = None
            translation_backend = cfg.translation_backend
            
            # Workflow mode determination
            workflow_mode = getattr(cfg, 'processing_mode', 'enhanced_offline')
            _report(progress_cb, "workflow_init", f"Initializing {workflow_mode} workflow")
            
            if workflow_mode == "enhanced_offline":
                # Enhanced Offline Mode - Prioritize local processing with fallback to free APIs
                offline_engine = getattr(cfg, 'offline_translation_engine', 'nllb-local')
                
                if offline_engine == "nllb-local":
                    translation_backend = "offline"
                    _report(progress_cb, "offline_mode", "Enhanced Offline: Local NLLB-200 translation active")
                elif offline_engine == "openrouter-free":
                    translation_backend = "openrouter"
                    api_key = getattr(cfg, 'openrouter_api_key', '')
                    model = getattr(cfg, 'openrouter_model', 'openai/gpt-4o-mini')
                    _report(progress_cb, "offline_mode", f"Enhanced Offline: OpenRouter free model ({model})")
                else:
                    # Fallback chain: NLLB → OpenRouter Free → Error
                    translation_backend = "offline"
                    _report(progress_cb, "offline_fallback", "Enhanced Offline: Fallback to local NLLB translation")
                        
            elif workflow_mode == "online":
                # Online Mode - Use premium cloud services
                online_provider = getattr(cfg, 'online_translation_provider', 'gemini')
                
                if online_provider == "gemini":
                    translation_backend = "gemini"
                    api_key = getattr(cfg, 'gemini_api_key', '')
                    _report(progress_cb, "online_mode", "Online Mode: Gemini AI translation active")
                elif online_provider == "openai":
                    translation_backend = "openai"
                    api_key = getattr(cfg, 'openai_api_key', '')
                    _report(progress_cb, "online_mode", "Online Mode: OpenAI GPT translation active")
                elif online_provider == "openrouter":
                    translation_backend = "openrouter"
                    api_key = getattr(cfg, 'openrouter_api_key', '')
                    model = getattr(cfg, 'openrouter_model', 'anthropic/claude-3-haiku')
                    _report(progress_cb, "online_mode", f"Online Mode: OpenRouter premium ({model})")
                else:
                    # Fallback to Gemini for online mode
                    translation_backend = "gemini"
                    api_key = getattr(cfg, 'gemini_api_key', '')
                    _report(progress_cb, "online_fallback", "Online Mode: Fallback to Gemini translation")
                        
            else:
                # Legacy mode compatibility - maintain backward compatibility
                _report(progress_cb, "legacy_mode", f"Legacy compatibility mode: {cfg.translation_backend}")
                if cfg.translation_backend == "gemini":
                    api_key = getattr(cfg, 'gemini_api_key', '')
                elif cfg.translation_backend == "openrouter":
                    api_key = getattr(cfg, 'openrouter_api_key', '')
                elif cfg.translation_backend == "openai":
                    api_key = getattr(cfg, 'openai_api_key', '')
                    
            # Validate API keys for online services
            if workflow_mode == "online" and translation_backend in ["gemini", "openai", "openrouter"]:
                if not api_key or api_key.strip() == "":
                    _report(progress_cb, "api_key_error", f"Missing API key for {translation_backend}")
                    # Auto-fallback to offline mode
                    workflow_mode = "enhanced_offline"
                    translation_backend = "offline"
                    _report(progress_cb, "auto_fallback", "Auto-fallback to offline mode due to missing API key")
                
            translated = []
            async def _do_translate():
                nonlocal translated
                # Enhanced translation with adaptive AI (for Online Mode)
                try:
                    if (cfg.processing_mode == "online" and 
                        hasattr(cfg, 'enable_adaptive_translation') and 
                        cfg.enable_adaptive_translation and
                        translation_backend in ["gemini", "openai", "openrouter"]):
                        
                        logger.info("Using adaptive AI translation with context awareness")
                        _report(progress_cb, "adaptive_translate", "Starting AI-powered translation & adaptation")
                        
                        from .translation.adaptive_translator import translate_segments_adaptive
                        
                        # Map backend to model with enhanced OpenRouter support
                        model_map = {
                            "gemini": getattr(cfg, 'gemini_model', 'gemini-pro'),
                            "openai": getattr(cfg, 'openai_model', 'gpt-4o-mini'), 
                            "openrouter": getattr(cfg, 'openrouter_model', 'anthropic/claude-3-haiku')
                        }
                        
                        model = model_map.get(translation_backend, "gpt-4o-mini")
                        
                        # Enhanced OpenRouter fallback configuration
                        fallback_models = []
                        if translation_backend == "openrouter":
                            if workflow_mode == "enhanced_offline":
                                fallback_models = [
                                    "mistralai/mistral-7b-instruct:free",
                                    "meta-llama/llama-3-8b-instruct:free",
                                    "google/gemma-7b-it:free"
                                ]
                            else:
                                fallback_models = [
                                    "anthropic/claude-3-haiku",
                                    "openai/gpt-4o-mini", 
                                    "meta-llama/llama-3.1-70b-instruct"
                                ]
                        content_type = getattr(cfg, 'content_type', 'general')
                        tone_style = getattr(cfg, 'tone_style', 'natural')
                        
                        base_tr = await translate_segments_adaptive(
                            segments=asr.segments,
                            provider=translation_backend,
                            api_key=api_key,
                            model=model,
                            target_language=cfg.target_language,
                            content_type=content_type,
                            tone_style=tone_style
                        )
                        
                        if base_tr:
                            logger.info(f"Adaptive translation completed: {len(base_tr)} segments")
                            _report(progress_cb, "adaptive_success", f"AI adaptation completed for {len(base_tr)} segments")
                        else:
                            raise ValueError("Adaptive translation returned empty results")
                    
                    else:
                        # Fall back to standard translation
                        logger.info("Using standard translation backend")
                        base_tr = translate_segments_backend(asr.segments, cfg.target_language, translation_backend, api_key, cfg)
                        if not base_tr:
                            raise ValueError("Translation returned empty results")
                    
                except Exception as e:
                    logger.warning(f"Primary translation failed: {e}")
                    # Fallback to local NLLB if available
                    if translation_backend != "offline":
                        logger.info("Attempting fallback to local NLLB translation")
                        _report(progress_cb, "fallback_translate", "Falling back to local NLLB translation")
                        try:
                            base_tr = translate_segments_backend(asr.segments, cfg.target_language, "offline", None, cfg)
                        except Exception as fallback_e:
                            logger.error(f"Fallback translation also failed: {fallback_e}")
                            # Last resort: keep original text
                            from .workflow_types import TranslatedSegment
                            base_tr = [
                                TranslatedSegment(
                                    base=seg,
                                    translated_text=seg.text,
                                    target_language=cfg.target_language
                                )
                                for seg in asr.segments
                            ]
                    else:
                        raise
                # Apply sound-event filter on translated text, preserving timing
                try:
                    se_settings = SoundFilterSettings(
                        enabled=True,
                        mode="onomatopoeia",  # default; can be surfaced to UI later
                        target_language=cfg.target_language,
                    )
                    for i, ts in enumerate(base_tr):
                        new_txt = apply_sound_event_filter(ts.translated_text or "", se_settings)
                        base_tr[i].translated_text = new_txt
                except Exception as _:
                    pass
                translated = base_tr
            
            # Handle async translation
            def _stage_translate():
                if asyncio.iscoroutinefunction(_do_translate):
                    translated_result = asyncio.run(_do_translate())
                else:
                    _do_translate()
            
            _stage(progress_cb, "TRANSLATE", _stage_translate)
            progress.advance(t_trans)
            try:
                tprev = "\n".join(ts.translated_text for ts in translated[:20])
                _report(progress_cb, "translation_preview", tprev)
            except Exception:
                pass

            # NEW: Storytelling Mode - Transform translation into narrative
            if cfg.output_mode == "storytelling":
                t_story = progress.add_task("Creating narrative storytelling", total=1)
                _report(progress_cb, "storytelling", "Transforming translation into engaging narrative")
                
                def _do_storytelling():
                    nonlocal translated
                    try:
                        from .storytelling import NarrativeGenerator, StorytellingConfig
                        
                        # สร้าง storytelling config
                        story_config = StorytellingConfig(
                            style=cfg.storytelling_style,
                            perspective=cfg.storytelling_perspective,
                            length=cfg.storytelling_length,
                            combine_segments=cfg.storytelling_combine_segments,
                            add_emotions=cfg.storytelling_add_emotions,
                            context_awareness=cfg.storytelling_context_awareness,
                            target_language=cfg.target_language
                        )
                        
                        # สร้าง narrative generator
                        generator = NarrativeGenerator(story_config, cfg)
                        
                        # แปลงเป็น narrative
                        logger.info(f"Starting storytelling transformation with style: {story_config.style}")
                        narrative_segments = asyncio.run(generator.generate_narrative(translated))
                        
                        if narrative_segments:
                            translated = narrative_segments
                            logger.info(f"Storytelling transformation completed: {len(translated)} narrative segments")
                            _report(progress_cb, "storytelling_success", f"Generated {len(translated)} narrative segments in {story_config.style} style")
                        else:
                            logger.warning("Storytelling transformation returned empty results, keeping original translation")
                            _report(progress_cb, "storytelling_fallback", "Using original translation (storytelling failed)")
                        
                    except Exception as e:
                        logger.warning(f"Storytelling transformation failed: {e}")
                        _report(progress_cb, "storytelling_error", f"Storytelling failed: {str(e)}, using original translation")
                        # Keep original translated segments if storytelling fails
                
                _stage(progress_cb, "STORYTELLING", _do_storytelling)
                progress.advance(t_story)
                
                # Update preview for storytelling mode
                try:
                    story_preview = "\n".join(ts.translated_text for ts in translated[:10])
                    _report(progress_cb, "storytelling_preview", story_preview)
                except Exception:
                    pass

            from .utils.srt import write_srt_from_segments, write_srt_from_translated
            srt_src = working_dir / "original.srt"
            srt_tr = working_dir / f"translated_{cfg.target_language}.srt"
            if cfg.include_subtitle:
                write_srt_from_segments(asr.segments, srt_src)
                write_srt_from_translated(translated, srt_tr)
                _report(progress_cb, "artifacts", f"{srt_src}|{srt_tr}")
            else:
                _report(progress_cb, "artifacts", "subtitle_skipped")

            # If there are no translated segments (no speech detected), fast-exit with original video
            if not translated or len(translated) == 0:
                _report(progress_cb, "no_speech", "No speech segments detected; keeping original audio/video")
                out_video = Path(cfg.output_path) if cfg.output_path else (cfg.output_dir / f"{video_path.stem}.translated.{cfg.target_language}.mp4")
                try:
                    import shutil
                    # Prefer direct copy for speed
                    shutil.copy2(video_path, out_video)
                except Exception:
                    # Fallback to safe transcode to ensure MP4 output
                    from .utils.ffmpeg import transcode_to_mp4
                    transcode_to_mp4(str(video_path), str(out_video))
                console.print(f"✅ Done: {out_video}")
                _report(progress_cb, "done", str(out_video))
                return out_video

            # New: Create Timestamp Segments
            _report(progress_cb, "timestamp_setup", "Setting up timestamp segments")
            for i, ts in enumerate(translated):
                # Find matching diarization result
                matching_diarization = None
                for dr in diarization_results:
                    if (dr.start_time <= ts.base.start_time <= dr.end_time or 
                        dr.start_time <= ts.base.end_time <= dr.end_time):
                        matching_diarization = dr
                        break
                
                if matching_diarization:
                    speaker_id = matching_diarization.speaker_id
                    voice_type = speaker_profiles[speaker_id].voice_type
                    edge_tts_voice = speaker_profiles[speaker_id].edge_tts_voice
                else:
                    # Fallback to default speaker
                    speaker_id = "speaker_0"
                    voice_type = VoiceType.MALE_ADULT
                    edge_tts_voice = cfg.edge_tts_voice_default
                
                # Create timestamp segment
                segment = TimestampSegment(
                    segment_id=f"seg_{i:04d}",
                    start_time=ts.base.start_time,
                    end_time=ts.base.end_time,
                    speaker_id=speaker_id,
                    text_original=ts.base.text,
                    text_translated=ts.translated_text,
                    voice_type=voice_type,
                    edge_tts_voice=edge_tts_voice
                )
                
                timestamp_manager.add_segment(segment)

            # Save timeline
            timeline_path = timestamp_manager.save_timeline()
            _report(progress_cb, "timeline", f"Timeline saved to {timeline_path}")

            t_tts = progress.add_task("Synthesizing TTS", total=1)
            _report(progress_cb, "tts", "Synthesizing TTS")
            tts_dir = working_dir / "tts"
            tts_dir.mkdir(exist_ok=True)
            _report(progress_cb, "tts_setup", f"TTS directory: {tts_dir}")

            def _on_seg(seg, raw_path, raw_dur, target_dur, factor):
                try:
                    import json
                    payload = {
                        "segment_id": seg.base.segment_id,
                        "start": seg.base.start_time,
                        "end": seg.base.end_time,
                        "speaker": seg.base.speaker,
                        "voice": speaker_profiles.get(seg.base.speaker, {}).get('edge_tts_voice', cfg.edge_tts_voice_default),
                        "text_original": seg.base.text,
                        "text_translated": seg.translated_text,
                        "tts_speed": target_dur / max(raw_dur, 1e-6),
                    }
                    _report(progress_cb, "tts_segment", json.dumps(payload))
                except Exception:
                    pass

            assets = []
            ckpt = CheckpointManager(working_dir, job_id or "")
            ckpt.mark_tts_plan(len(translated))

            async def _do_tts():
                nonlocal assets
                # Check if we have translated segments
                if not translated or len(translated) == 0:
                    raise ValueError("No translated segments to synthesize")
                
                _report(progress_cb, "tts_check", f"Found {len(translated)} segments to synthesize")
                logger.info(f"TTS: Found {len(translated)} segments to synthesize")
                
                # Log first few segments for debugging
                for i, seg in enumerate(translated[:3]):
                    _report(progress_cb, "tts_sample", f"Segment {i}: '{seg.translated_text[:50]}...'")
                    logger.info(f"TTS: Segment {i}: '{seg.translated_text[:50]}...'")
                
                # Check for Multi-Speaker TTS System
                enable_multi_speaker = getattr(cfg, 'enable_multi_speaker_tts', False)
                if enable_multi_speaker and new_speaker_profiles:
                    _report(progress_cb, "multi_speaker_tts", "Using Multi-Speaker TTS with natural timing")
                    logger.info("Using Multi-Speaker TTS System for natural voice generation")
                    
                    try:
                        # Convert translated segments to speaker segments
                        from .workflow_types import SpeakerSegment
                        speaker_segments = []
                        for seg in translated:
                            speaker_seg = SpeakerSegment(
                                segment_id=seg.base.segment_id,
                                speaker=seg.base.speaker or "spk1",
                                start_time=seg.base.start_time,
                                end_time=seg.base.end_time,
                                language=seg.target_language,
                                text=seg.base.text,
                                translated_text=seg.translated_text
                            )
                            speaker_segments.append(speaker_seg)
                        
                        # Multi-speaker TTS configuration
                        multi_tts_config = {
                            'temp_dir': str(tts_dir),
                            'tts_provider': getattr(cfg, 'tts_provider', 'edge-tts'),
                            'gemini_api_key': getattr(cfg, 'gemini_api_key', None),
                            'google_cloud_credentials': getattr(cfg, 'google_cloud_credentials', None)
                        }
                        
                        # Custom voice mappings if available
                        voice_mappings = getattr(cfg, 'speaker_voice_mappings', {})
                        
                        # Generate multi-speaker audio with natural timing
                        final_audio_path, timeline_info = await generate_multi_speaker_audio(
                            segments=speaker_segments,
                            speaker_profiles=new_speaker_profiles,
                            config=multi_tts_config,
                            voice_mappings=voice_mappings,
                            background_audio=str(audio_wav) if cfg.audio_mixing else None
                        )
                        
                        logger.info(f"Multi-speaker TTS completed: {timeline_info['speakers']} speakers, {timeline_info['segments']} segments")
                        _report(progress_cb, "multi_speaker_complete", f"Generated {timeline_info['speakers']} speakers, natural timing")
                        
                        # Create single audio asset for the final mix
                        assets = [AudioAsset(
                            path=final_audio_path,
                            start_time=0.0,
                            end_time=timeline_info['final_timeline_duration']
                        )]
                        
                        return assets
                        
                    except Exception as e:
                        logger.warning(f"Multi-speaker TTS failed, falling back to standard TTS: {e}")
                        _report(progress_cb, "multi_speaker_fallback", "Multi-speaker TTS failed, using standard TTS")
                        # Continue with standard TTS processing
                
                # Enhanced TTS Selection based on workflow mode
                tts_provider = "edge-tts"  # Default fallback
                
                if workflow_mode == "enhanced_offline":
                    # Enhanced Offline Mode TTS - Local TTS engines with offline capabilities
                    offline_tts = getattr(cfg, 'tts_provider', 'edge-tts')
                    
                    if offline_tts == "edge-tts":
                        tts_provider = "edge-tts"
                        _report(progress_cb, "tts_offline", "Offline TTS: Microsoft Edge TTS (Local)")
                    elif offline_tts == "edge-rvc":
                        tts_provider = "edge-rvc"
                        _report(progress_cb, "tts_offline", "Offline TTS: Edge TTS + RVC Voice Cloning")
                    elif offline_tts == "victor":
                        tts_provider = "edge-tts"  # Victor uses Edge TTS as base
                        _report(progress_cb, "tts_offline", "Offline TTS: TTS-VICTOR Enhanced Engine")
                    else:
                        tts_provider = "edge-tts"  # Safe fallback
                        _report(progress_cb, "tts_fallback", "Offline TTS: Fallback to Edge TTS")
                        
                elif workflow_mode == "online":
                    # Online Mode TTS - Premium cloud TTS services
                    online_tts = getattr(cfg, 'online_tts_provider', 'google-cloud')
                    
                    if online_tts == "google-cloud":
                        tts_provider = "google-cloud"
                        _report(progress_cb, "tts_online", "Online TTS: Google Cloud Text-to-Speech")
                    elif online_tts == "edge-tts":
                        tts_provider = "edge-tts"
                        _report(progress_cb, "tts_online", "Online TTS: Microsoft Edge TTS")
                    elif online_tts == "gemini-tts":
                        tts_provider = "gemini-tts"
                        _report(progress_cb, "tts_online", "Online TTS: Gemini AI Text-to-Speech")
                    else:
                        tts_provider = "google-cloud"  # Default for online
                        _report(progress_cb, "tts_fallback", "Online TTS: Fallback to Google Cloud TTS")
                        
                else:
                    # Legacy mode compatibility
                    legacy_engine = getattr(cfg, 'tts_engine', 'edge')
                    if legacy_engine == "edge":
                        tts_provider = "edge-tts"
                    elif legacy_engine == "victor":
                        tts_provider = "edge-tts"  # Victor uses Edge as base
                    else:
                        tts_provider = "edge-tts"
                    _report(progress_cb, "tts_legacy", f"Legacy TTS: {tts_provider}")
                
                # Process different TTS providers
                if tts_provider == "google-cloud":
                    # Google Cloud TTS (Online Mode)
                    try:
                        from .tts.google_cloud_tts import synthesize_segments_google_cloud
                        _report(progress_cb, "tts_google_cloud", "Using Google Cloud TTS")
                        
                        credentials_path = getattr(cfg, 'google_cloud_credentials', None)
                        voice_name = getattr(cfg, 'google_cloud_voice', None)
                        
                        parts = await synthesize_segments_google_cloud(
                            segments=translated,
                            target_language=cfg.target_language,
                            output_dir=tts_dir,
                            credentials_path=credentials_path,
                            voice_name=voice_name,
                            speaker_profiles=speaker_profiles,
                            on_segment=_on_seg
                        )
                        assets = parts
                        _report(progress_cb, "tts_engine", "Using Google Cloud TTS")
                        
                    except Exception as e:
                        logger.warning(f"Google Cloud TTS failed: {e}, falling back to Edge TTS")
                        tts_provider = "edge-tts"  # Fallback
                
                elif tts_provider == "edge-rvc":
                    # Edge TTS + RVC Voice Cloning
                    try:
                        _report(progress_cb, "tts_rvc", "Using Edge TTS + RVC Voice Cloning")
                        from .tts.edge_tts_engine import synthesize_segments_enhanced, pick_edge_voice_for_language
                        
                        # First generate with Edge TTS
                        dynamic_voice = pick_edge_voice_for_language(cfg.target_language, cfg.edge_tts_voice_default)
                        edge_assets = synthesize_segments_enhanced(
                            translated,
                            dynamic_voice,
                            tts_dir,
                            on_segment=_on_seg,
                            enable_mixed_language=cfg.tts_enable_mixed_language,
                            speaker_profiles=speaker_profiles,
                            max_concurrency=2,
                            engine="edge_tts"
                        )
                        
                        # Apply RVC voice cloning if model is available
                        if getattr(cfg, 'enable_rvc_cloning', False) and getattr(cfg, 'rvc_model_path', ''):
                            try:
                                from .tts.rvc_voice_cloning import apply_rvc_to_assets
                                rvc_assets = await apply_rvc_to_assets(
                                    edge_assets, 
                                    cfg.rvc_model_path,
                                    tts_dir / "rvc"
                                )
                                assets = rvc_assets
                                _report(progress_cb, "tts_engine", "Using Edge TTS + RVC Voice Cloning")
                            except Exception as rvc_e:
                                logger.warning(f"RVC processing failed: {rvc_e}, using Edge TTS only")
                                assets = edge_assets
                                _report(progress_cb, "tts_engine", "Using Edge TTS (RVC failed)")
                        else:
                            assets = edge_assets
                            _report(progress_cb, "tts_engine", "Using Edge TTS (no RVC model)")
                            
                    except Exception as e:
                        logger.warning(f"Edge TTS + RVC failed: {e}, falling back to basic Edge TTS")
                        tts_provider = "edge-tts"  # Fallback
                        
                elif cfg.processing_mode == "online" and getattr(cfg, 'online_use_gemini', False):
                    # Legacy Gemini TTS support
                    from .tts.gemini_tts import GeminiTTS
                    if not cfg.gemini_api_key:
                        raise ValueError("Gemini API key required for online mode")
                    
                    gemini_tts = GeminiTTS(cfg.gemini_api_key)
                    parts = []
                    for idx, seg in enumerate(translated):
                        if ckpt.is_cancelled():
                            raise RuntimeError("Job was cancelled")
                        ckpt.wait_if_paused()
                        a = await gemini_tts.synthesize_segments([seg], cfg.target_language, tts_dir, speaker_profiles=speaker_profiles, on_segment=_on_seg)
                        if a:
                            parts.extend(a)
                            ckpt.mark_tts_chunk_done(idx)
                    assets = parts
                    _report(progress_cb, "tts_engine", "Using Legacy Gemini TTS")
                    
                # Initialize Smart Timestamp Adjuster before TTS processing
                from .utils.smart_timestamp_adjuster import SmartTimestampAdjuster
                from .utils.device_manager import device_manager, get_device
                
                # Configure based on processing mode
                dubbing_mode = "balanced"  # Default
                if workflow_mode == "enhanced_offline":
                    dubbing_mode = "fast"  # Prioritize speed
                elif workflow_mode == "online":
                    dubbing_mode = "smooth"  # Prioritize quality
                    
                timestamp_adjuster = SmartTimestampAdjuster(
                    dubbing_mode=dubbing_mode,
                    max_speed_ratio=1.25,  # Allow up to 25% speed up
                    min_speed_ratio=0.8,   # Allow up to 20% slow down
                    center_threshold=0.12   # Center if within 12% difference
                )
                
                _report(progress_cb, "tts_smart_timing", f"Smart timestamp adjustment: {dubbing_mode} mode")

                # Fallback to Edge TTS (default behavior)
                if tts_provider == "edge-tts" or not assets:
                    # Offline mode: Use Edge TTS (Standard or Custom)
                    from .tts.edge_tts_engine import pick_edge_voice_for_language, synthesize_segments_enhanced
                    
                    # Check if user wants to use custom Edge TTS
                    if cfg.use_custom_edge_tts and cfg.custom_edge_tts_path:
                        _report(progress_cb, "tts_custom", f"Using Custom Edge TTS from: {cfg.custom_edge_tts_path}")
                        from .tts.custom_edge_tts_wrapper import synthesize_segments_custom_edge
                        
                        # Determine target voice
                        target_locale = (cfg.target_language or "th").lower()
                        if target_locale.startswith("lo"):
                            dynamic_voice = "lo-LA-ChanthavongNeural"
                        elif target_locale.startswith("th"):
                            dynamic_voice = "th-TH-NiwatNeural"
                        elif target_locale.startswith("en"):
                            dynamic_voice = "en-US-JennyNeural"
                        else:
                            dynamic_voice = pick_edge_voice_for_language(target_locale, cfg.edge_tts_voice_default)
                        
                        _report(progress_cb, "tts_voice_custom", f"Using custom Edge TTS with voice: {dynamic_voice}")
                        
                        try:
                            # Use custom Edge TTS with higher concurrency
                            assets = await synthesize_segments_custom_edge(
                                translated,
                                dynamic_voice,
                                tts_dir,
                                on_segment=_on_seg,
                                custom_tts_path=cfg.custom_edge_tts_path,
                                max_concurrency=cfg.edge_tts_max_concurrent,
                                bypass_limits=cfg.edge_tts_bypass_limits,
                                enable_mixed_language=cfg.tts_enable_mixed_language,
                                speaker_profiles=speaker_profiles
                            )
                            _report(progress_cb, "tts_engine", f"Using Custom Edge TTS (Concurrency: {cfg.edge_tts_max_concurrent})")
                            logger.info(f"TTS: Custom Edge TTS completed with {len(assets)} assets")
                            
                        except Exception as e:
                            logger.warning(f"Custom Edge TTS failed, falling back to standard Edge TTS: {e}")
                            _report(progress_cb, "tts_fallback", "Custom Edge TTS failed, using standard Edge TTS")
                            # Fallback to standard Edge TTS
                            assets = synthesize_segments_enhanced(
                                translated,
                                dynamic_voice,
                                tts_dir,
                                on_segment=_on_seg,
                                enable_mixed_language=cfg.tts_enable_mixed_language,
                                speaker_profiles=speaker_profiles,
                                max_concurrency=min(cfg.edge_tts_max_concurrent, 4),
                                engine="edge_tts"  # ใช้ Edge TTS fallback
                            )
                    else:
                        # Standard Edge TTS mode
                        # Determine target locale from cfg.target_language
                        target_locale = (cfg.target_language or "th").lower()
                        # Strong default mapping for stability
                        if target_locale.startswith("lo"):
                            dynamic_voice = "lo-LA-ChanthavongNeural"
                        elif target_locale.startswith("th"):
                            dynamic_voice = "th-TH-NiwatNeural"
                        elif target_locale.startswith("en"):
                            dynamic_voice = "en-US-JennyNeural"
                        else:
                            # Fallback: try to pick best voice automatically
                            dynamic_voice = pick_edge_voice_for_language(target_locale, cfg.edge_tts_voice_default)
                        _report(progress_cb, "tts_voice", f"Selected voice: {dynamic_voice} for {target_locale}")
                        try:
                            # Process per segment to support checkpoint/pause
                            _report(progress_cb, "tts_edge_start", f"Starting Edge TTS with voice: {dynamic_voice}")
                            logger.info(f"TTS: Starting Edge TTS with voice: {dynamic_voice}")
                            parts = []
                            for idx, seg in enumerate(translated):
                                if ckpt.is_cancelled():
                                    raise RuntimeError("Job was cancelled")
                                ckpt.wait_if_paused()
                                if idx in ckpt.load().get("tts_chunks_done", []):
                                    existing = tts_dir / f"tts_{seg.base.segment_id}_aligned.wav"
                                    if existing.exists() and existing.stat().st_size > 1024:
                                        parts.append(AudioAsset(path=str(existing), start_time=seg.base.start_time, end_time=seg.base.end_time))
                                        continue
                                a = synthesize_segments_enhanced(
                                    [seg],
                                    dynamic_voice,
                                    tts_dir,
                                    on_segment=_on_seg,
                                    enable_mixed_language=cfg.tts_enable_mixed_language,
                                    speaker_profiles=speaker_profiles,
                                    max_concurrency=1,
                                    engine="victor",  # ใช้ TTS-VICTOR
                                    enable_rvc=getattr(cfg, "enable_rvc", False),
                                    rvc_model=(getattr(cfg, "rvc_model", None) or None),
                                    rvc_transpose=getattr(cfg, "rvc_transpose", 0),
                                    rvc_index_ratio=getattr(cfg, "rvc_index_ratio", 0.75),
                                )
                                if a:
                                    parts.extend(a)
                                    ckpt.mark_tts_chunk_done(idx)
                            assets = parts
                            _report(progress_cb, "tts_engine", "Using TTS-VICTOR (Enhanced)")
                            logger.info(f"TTS: TTS-VICTOR completed with {len(assets)} assets")
                        except Exception as e:
                            logger.warning(f"TTS-VICTOR failed, trying standard Edge TTS: {e}")
                            # Fallback: try to generate actual TTS with basic voice
                            try:
                                from .tts.edge_tts_engine import synthesize_segments_enhanced
                                # Use appropriate voice for target language as fallback
                                if cfg.target_language == "lo":
                                    fallback_voice = "lo-LA-ChanthavongNeural"  # Lao voice
                                elif cfg.target_language == "th":
                                    fallback_voice = "th-TH-NiwatNeural"  # Thai voice
                                elif cfg.target_language == "en":
                                    fallback_voice = "en-US-JennyNeural"  # English voice
                                else:
                                    fallback_voice = cfg.edge_tts_voice_default  # Use configured default
                                
                                assets = synthesize_segments_enhanced(
                                    translated,
                                    fallback_voice,
                                    tts_dir,
                                    on_segment=_on_seg,
                                    enable_mixed_language=False,
                                    speaker_profiles=speaker_profiles,
                                    max_concurrency=2,
                                    engine="edge_tts"  # ใช้ Edge TTS fallback
                                )
                                _report(progress_cb, "tts_fallback", f"Using {cfg.target_language} voice fallback")
                            except Exception as fallback_error:
                                logger.error(f"Fallback TTS also failed: {fallback_error}")
                                # Last resort: create actual silence audio files
                                assets = []
                                for seg in translated:
                                    silence_path = tts_dir / f"silence_{seg.base.segment_id}.wav"
                                    # Generate actual silence audio file using ffmpeg
                                    try:
                                        from .utils.ffmpeg import run
                                        duration = seg.base.end_time - seg.base.start_time
                                        if duration > 0:
                                            run([
                                                "ffmpeg", "-y", "-f", "lavfi", 
                                                "-i", f"anullsrc=r=16000:cl=mono", 
                                                "-t", f"{duration:.6f}", 
                                                str(silence_path)
                                            ])
                                            if silence_path.exists() and silence_path.stat().st_size > 0:
                                                assets.append(
                                                    AudioAsset(
                                                        path=str(silence_path),
                                                        start_time=seg.base.start_time,
                                                        end_time=seg.base.end_time,
                                                    )
                                                )
                                            else:
                                                logger.error(f"Failed to generate silence file: {silence_path}")
                                        else:
                                            logger.warning(f"Segment duration is 0: {seg.base.segment_id}")
                                    except Exception as silence_error:
                                        logger.error(f"Failed to generate silence: {silence_error}")
                                
                                if not assets:
                                    raise ValueError("Failed to generate any audio assets - cannot continue")
                                
                                _report(progress_cb, "tts_error", f"TTS failed, using silence: {str(e)}")
                # Ensure we always return the assets list
                return assets
            # TTS with retry logic
            max_tts_retries = 3
            tts_retry_count = 0
            assets = None
            
            while tts_retry_count < max_tts_retries:
                try:
                    retry_msg = f" (attempt {tts_retry_count + 1}/{max_tts_retries})" if tts_retry_count > 0 else ""
                    _report(progress_cb, "tts_start", f"Starting TTS synthesis{retry_msg}...")
                    
                    # Add delay between retries
                    if tts_retry_count > 0:
                        delay = min(30 * (2 ** (tts_retry_count - 1)), 120)  # 30s, 60s, 120s
                        print(f"🔄 Retrying TTS after {delay}s delay...")
                        _report(progress_cb, "tts_retry", f"Retrying TTS in {delay}s...")
                        time.sleep(delay)
                    
                    assets = asyncio.run(_do_tts())
                    
                    # Check if assets is None or empty
                    if assets is None:
                        assets = []
                        logger.warning("TTS returned None, using empty assets list")
                        _report(progress_cb, "tts_warning", "TTS returned no assets")
                    elif not assets:
                        logger.warning("TTS returned empty assets list")
                        _report(progress_cb, "tts_warning", "TTS returned empty assets")
                        # If no assets, try again
                        if tts_retry_count < max_tts_retries - 1:
                            tts_retry_count += 1
                            continue
                    else:
                        _report(progress_cb, "tts_success", f"TTS completed with {len(assets)} assets")
                        logger.info(f"TTS completed successfully with {len(assets)} assets")
                        
                        # Apply Enhanced Timestamp Synchronization to TTS assets
                        if len(assets) > 0 and len(translated) > 0:
                            try:
                                _report(progress_cb, "timestamp_sync", "Applying enhanced timestamp synchronization")
                                from .utils.enhanced_timestamp_sync import create_enhanced_sync
                                
                                # Determine sync mode based on configuration
                                sync_mode = "precise"  # Default to precise mode
                                if cfg.tts_enable_mixed_language:
                                    sync_mode = "natural"  # More natural for mixed language
                                elif getattr(cfg, 'fast_processing', False):
                                    sync_mode = "fast"  # Faster processing
                                
                                # Create enhanced sync system
                                sync_system = create_enhanced_sync(sync_mode=sync_mode)
                                
                                # Apply enhanced synchronization
                                adjusted_assets, timeline_info = sync_system.create_synchronized_timeline(
                                    segments=translated,
                                    tts_assets=assets,
                                    output_dir=working_dir
                                )
                                
                                if adjusted_assets and len(adjusted_assets) > 0:
                                    assets = adjusted_assets
                                    logger.info(f"Enhanced timestamp sync completed: {len(assets)} segments synchronized")
                                    _report(progress_cb, "timestamp_sync_complete", 
                                           f"Enhanced sync completed: {len(assets)} segments, mode: {sync_mode}")
                                    
                                    # Log sync statistics
                                    if timeline_info and "segments" in timeline_info:
                                        total_segments = len(timeline_info["segments"])
                                        avg_speed = sum(s["speed_factor"] for s in timeline_info["segments"]) / total_segments
                                        logger.info(f"Sync stats: avg_speed={avg_speed:.2f}, mode={sync_mode}")
                                else:
                                    logger.warning("Enhanced timestamp sync failed, using original assets")
                                    _report(progress_cb, "timestamp_sync_fallback", "Using original timing (sync failed)")
                                    
                            except Exception as e:
                                logger.warning(f"Enhanced timestamp sync failed: {e}")
                                _report(progress_cb, "timestamp_sync_error", f"Enhanced sync error: {str(e)}")
                                
                                # Fallback to original smart timestamp adjustment
                                try:
                                    _report(progress_cb, "timestamp_fallback", "Falling back to smart timestamp adjustment")
                                    from .utils.smart_timestamp_adjuster import SmartTimestampAdjuster
                                    
                                    dubbing_mode = "smooth" if cfg.tts_enable_mixed_language else "balanced"
                                    adjuster = SmartTimestampAdjuster(
                                        dubbing_mode=dubbing_mode,
                                        max_speed_ratio=1.25,
                                        min_speed_ratio=0.8,
                                        center_threshold=0.12
                                    )
                                    
                                    adjusted_dir = working_dir / "adjusted_tts"
                                    adjusted_dir.mkdir(exist_ok=True)
                                    
                                    adjusted_assets = []
                                    successful_adjustments = 0
                                    
                                    for i, (asset, segment) in enumerate(zip(assets, translated)):
                                        try:
                                            if not Path(asset.path).exists():
                                                adjusted_assets.append(asset)
                                                continue
                                            
                                            adjusted_path = adjuster.process_segment_timing(
                                                segment=segment,
                                                tts_audio_file=asset.path,
                                                output_dir=str(adjusted_dir)
                                            )
                                            
                                            if adjusted_path and Path(adjusted_path).exists():
                                                adjusted_asset = AudioAsset(
                                                    path=adjusted_path,
                                                    start_time=asset.start_time,
                                                    end_time=asset.end_time
                                                )
                                                adjusted_assets.append(adjusted_asset)
                                                successful_adjustments += 1
                                            else:
                                                adjusted_assets.append(asset)
                                                
                                        except Exception as e:
                                            logger.warning(f"Fallback adjustment failed for segment {i}: {e}")
                                            adjusted_assets.append(asset)
                                    
                                    if successful_adjustments > 0:
                                        assets = adjusted_assets
                                        logger.info(f"Fallback adjustment completed: {successful_adjustments}/{len(assets)} segments")
                                        _report(progress_cb, "timestamp_fallback_complete", f"Fallback adjusted {successful_adjustments} segments")
                                        
                                except Exception as fallback_e:
                                    logger.warning(f"Fallback timestamp adjustment also failed: {fallback_e}")
                                    _report(progress_cb, "timestamp_fallback_error", "All timestamp adjustments failed")
                                    # Continue with original assets
                        
                        break  # Success!
                    
                    # If we have some assets, break the retry loop
                    if assets:
                        break
                        
                except Exception as e:
                    tts_retry_count += 1
                    error_msg = str(e)
                    
                    if tts_retry_count < max_tts_retries:
                        logger.warning(f"TTS attempt {tts_retry_count} failed: {error_msg}")
                        _report(progress_cb, "tts_retry_error", f"TTS failed, retrying... ({error_msg})")
                        continue
                    else:
                        _report(progress_cb, "error", f"TTS_FAIL: {error_msg}")
                        logger.exception(f"Stage TTS failed after {max_tts_retries} attempts")
                        raise
            progress.advance(t_tts)
            
            # Verify TTS assets were created and enhance them
            if not assets:
                print("⚠️ No TTS assets generated, creating test audio with actual speech...")
                
                # Create test audio with actual speech instead of silence
                test_assets = []
                
                for i, seg in enumerate(translated):
                    try:
                        duration = seg.base.end_time - seg.base.start_time
                        test_file = working_dir / f"test_speech_{i:04d}.wav"
                        
                        # Create test speech audio (sine wave with varying frequency)
                        freq = 440 + (i * 50)  # Different frequency for each segment
                        from .utils.ffmpeg import run
                        run([
                            "ffmpeg", "-y", "-f", "lavfi", 
                            "-i", f"sine=frequency={freq}:duration={duration:.6f}:sample_rate=16000",
                            "-af", "volume=0.5",
                            str(test_file)
                        ])
                        
                        if test_file.exists() and test_file.stat().st_size > 1024:
                            asset = AudioAsset(
                                path=str(test_file),
                                start_time=seg.base.start_time,
                                end_time=seg.base.end_time
                            )
                            test_assets.append(asset)
                        
                    except Exception as e:
                        print(f"   ⚠️ Failed to create test audio for segment {i}: {e}")
                
                if test_assets:
                    assets = test_assets
                    print(f"   ✅ Created {len(assets)} test speech assets as fallback")
                    _report(progress_cb, "tts_fallback", f"Using test speech fallback ({len(assets)} segments)")
                else:
                    raise ValueError("No TTS assets generated and test speech fallback failed")
            
            # Check if assets have actual audio files and validate audio content
            valid_assets = []
            enhanced_assets = []
            
            for asset in assets:
                if Path(asset.path).exists() and Path(asset.path).stat().st_size > 1024:  # At least 1KB
                    # Check if audio is silent
                    from .utils.ffmpeg import _check_audio_silence
                    if _check_audio_silence(asset.path):
                        logger.warning(f"Silent TTS audio detected: {asset.path}, enhancing...")
                        # Enhance silent audio by adding volume boost
                        enhanced_path = Path(asset.path).with_suffix('.enhanced.wav')
                        try:
                            from .utils.ffmpeg import run
                            run([
                                "ffmpeg", "-y", "-i", asset.path,
                                "-af", "volume=5.0,loudnorm=I=-16:TP=-1.5:LRA=11",
                                "-c:a", "pcm_s16le", "-ar", "44100", "-ac", "2",
                                str(enhanced_path)
                            ])
                            if enhanced_path.exists() and enhanced_path.stat().st_size > 1024:
                                enhanced_asset = AudioAsset(
                                    path=str(enhanced_path),
                                    start_time=asset.start_time,
                                    end_time=asset.end_time
                                )
                                enhanced_assets.append(enhanced_asset)
                                logger.info(f"Enhanced silent audio: {asset.path} -> {enhanced_path}")
                            else:
                                valid_assets.append(asset)  # Use original if enhancement fails
                        except Exception as e:
                            logger.warning(f"Failed to enhance silent audio {asset.path}: {e}")
                            valid_assets.append(asset)  # Use original
                    else:
                        valid_assets.append(asset)
                else:
                    logger.warning(f"TTS asset missing or too small: {asset.path}")
            
            # Combine valid and enhanced assets
            final_assets = valid_assets + enhanced_assets
            
            if not final_assets:
                raise ValueError("No valid TTS audio files generated after enhancement")
            
            assets = final_assets  # Use final assets
            _report(progress_cb, "tts_verify", f"Generated {len(assets)} valid TTS assets ({len(enhanced_assets)} enhanced)")

            t_mux = progress.add_task("Enhanced Audio Mixing", total=1)
            _report(progress_cb, "enhanced_mixing", "Creating enhanced audio mix with improved TTS and background levels")
            out_voice_wav = working_dir / "voice_timeline.wav"
            out_video = None
            
            def _do_mux():
                nonlocal out_video
                
                # 🔧 NEW: Enhanced Audio Mixing to fix TTS volume and background music issues
                try:
                    from .utils.audio_mixing_enhancer import fix_audio_mixing_issues
                    
                    # Calculate total duration
                    total_duration = max(asset.end_time for asset in assets) if assets else duration_s
                    
                    # Determine background audio path
                    background_audio_path = None
                    if cfg.enable_audio_separation and instrumental_wav and Path(instrumental_wav).exists():
                        background_audio_path = instrumental_wav
                        _report(progress_cb, "enhanced_mixing_bg", "Using separated instrumental as background")
                    elif vocals_wav and Path(str(audio_wav)).exists():
                        background_audio_path = str(audio_wav)
                        _report(progress_cb, "enhanced_mixing_bg", "Using original audio as background")
                    
                    # Apply enhanced audio mixing to fix volume issues
                    enhanced_audio_path = working_dir / "enhanced_mixed_audio.wav"
                    
                    _report(progress_cb, "enhanced_mixing_process", "Applying enhanced audio mixing...")
                    logger.info("🔧 Applying enhanced audio mixing to fix TTS and background volume issues")
                    
                    final_audio_path, validation_result = fix_audio_mixing_issues(
                        tts_assets=assets,
                        background_audio_path=background_audio_path,
                        output_path=str(enhanced_audio_path),
                        total_duration=total_duration
                    )
                    
                    if validation_result.get('is_valid', False):
                        out_voice_wav = Path(final_audio_path)
                        _report(progress_cb, "enhanced_mixing_success", 
                               f"Enhanced mixing completed: {validation_result.get('file_size', 0)} bytes, "
                               f"{validation_result.get('duration', 0):.1f}s")
                        logger.info(f"✅ Enhanced audio mixing successful: {validation_result}")
                    else:
                        logger.warning("Enhanced audio mixing validation failed, using fallback")
                        _report(progress_cb, "enhanced_mixing_fallback", "Enhanced mixing failed, using standard mixing")
                        # Fallback to standard mixing
                        _render_assets_to_wav(assets, out_voice_wav)
                        
                except Exception as e:
                    logger.warning(f"Enhanced audio mixing failed: {e}")
                    _report(progress_cb, "enhanced_mixing_error", f"Enhanced mixing error: {str(e)}")
                    # Fallback to standard mixing
                    _render_assets_to_wav(assets, out_voice_wav)
                
                # New: Mix new vocals with original instrumental music (if separation was enabled)
                if cfg.enable_audio_separation and vocals_wav and instrumental_wav:
                    logger.info("🎵 Audio separation was successful, proceeding with mixing")
                    logger.info(f"🎤 TTS Vocals: {out_voice_wav}")
                    logger.info(f"🎵 Original Instrumental: {instrumental_wav}")
                    
                    _report(progress_cb, "mixing", "Mixing new vocals with original background music")
                    from .utils.audio_separation import AudioSeparator
                    
                    # Adjust music level for better mixing
                    adjusted_instrumental = working_dir / "instrumental_adjusted.wav"
                    separator = None
                    try:
                        separator = AudioSeparator(model_name=cfg.demucs_model, device=cfg.device)
                        logger.info(f"🎚️ Adjusting music level to {cfg.music_target_level_db} dB")
                        separator.adjust_music_level(
                            instrumental_wav,
                            adjusted_instrumental,
                            target_level_db=cfg.music_target_level_db
                        )
                        logger.info(f"✅ Music level adjusted: {adjusted_instrumental}")
                    except Exception as e:
                        logger.warning(f"⚠️ Music level adjustment failed: {e}")
                        # If separator construction fails due to Demucs import, fallback to copying instrumental
                        import shutil
                        shutil.copy2(instrumental_wav, adjusted_instrumental)
                        logger.info("📋 Using original instrumental without adjustment")
                    
                    # Mix vocals with adjusted instrumental
                    final_audio = working_dir / "final_mixed_audio.wav"
                    if separator is not None:
                        logger.info(f"🎛️ Mixing audio: vocals_gain={cfg.vocals_gain_db}dB, instrumental_gain={cfg.instrumental_gain_db}dB")
                        separator.mix_audio(
                            out_voice_wav,
                            adjusted_instrumental,
                            final_audio,
                            vocals_gain_db=cfg.vocals_gain_db,
                            instrumental_gain_db=cfg.instrumental_gain_db
                        )
                        final_voice_wav = final_audio
                        logger.info(f"✅ Audio mixing completed: {final_audio}")
                    else:
                        # Can't mix without separator; fall back to voice-only
                        final_voice_wav = out_voice_wav
                        logger.warning("⚠️ No separator available, falling back to voice-only audio")
                else:
                    final_voice_wav = out_voice_wav
                    if cfg.enable_audio_separation:
                        logger.warning("⚠️ Audio separation was enabled but vocals_wav or instrumental_wav is missing")
                        logger.warning(f"vocals_wav: {vocals_wav}, instrumental_wav: {instrumental_wav}")
                    else:
                        logger.info("ℹ️ Audio separation disabled, using voice-only audio")
                
                out_video = Path(cfg.output_path) if cfg.output_path else (cfg.output_dir / f"{video_path.stem}.translated.{cfg.target_language}.mp4")
                # Use AAC audio to ensure audible output in MP4
                from .utils.ffmpeg import transcode_to_mp4, run as ffrun
                try:
                    replace_audio(str(video_path), str(final_voice_wav), str(out_video))
                except Exception:
                    # Fallback to safe transcode if remux fails
                    temp_mux = working_dir / "_temp_mux.mp4"
                    replace_audio(str(video_path), str(final_voice_wav), str(temp_mux))
                    transcode_to_mp4(str(temp_mux), str(out_video))

                # Optional subtitle mux (soft-sub) if enabled
                if cfg.include_subtitle and (srt_tr.exists()):
                    try:
                        # MP4 soft subs require mov_text
                        out_with_sub = out_video.with_name(out_video.stem + ".with_sub.mp4")
                        ffrun([
                            "ffmpeg", "-y",
                            "-i", str(out_video),
                            "-i", str(srt_tr),
                            "-c:v", "copy", "-c:a", "copy", "-c:s", "mov_text",
                            str(out_with_sub)
                        ])
                        out_video = out_with_sub
                    except Exception as e:
                        logger.warning(f"Subtitle mux failed: {e}")
            
            _stage(progress_cb, "MUX", _do_mux)
            progress.advance(t_mux)

            console.print(f"✅ Done: {out_video}")
            _report(progress_cb, "done", str(out_video))
            return out_video
    except Exception as e:
        error_msg = f"Pipeline failed: {str(e)}"
        logger.exception(error_msg)
        _report(progress_cb, "error", error_msg)
        raise
