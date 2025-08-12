from __future__ import annotations
from pathlib import Path
import math
import tempfile
from typing import List, Callable, Optional
import traceback
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn

from .config import Config
from .utils.logger import get_logger
from .utils.download import load_input
from .utils.ffmpeg import media_info, extract_audio, replace_audio, concat_wavs, ensure_ffmpeg
from .asr.whisper_asr import transcribe
from .translation.translator import translate_segments_backend
from .tts.edge_tts_engine import synthesize_segments_edge
from .workflow_types import AudioAsset
from .voice.voice_matching import match_speakers_to_voices
from .utils.timestamp_manager import TimestampManager, TimestampSegment, SpeakerProfile
from .utils.segment_rebalancer import rebalance_segments
from .diarization.advanced_diarization import AdvancedDiarization, SimpleDiarization
from .voice.voice_type import VoiceType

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
    for a in assets:
        if a.start_time > cursor:
            silence = temp_dir / f"silence_{int(cursor*1000)}.wav"
            dur = max(0.0, a.start_time - cursor)
            run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r=16000:cl=mono", "-t", f"{dur:.6f}", str(silence)])
            wavs.append(str(silence))
            cursor = a.start_time
        wavs.append(a.path)
        cursor = a.end_time
    concat_wavs(wavs, str(out_wav))


def run_pipeline(input_path_or_url: str, cfg: Config, progress_cb: ProgressCallback = None, job_id: Optional[str] = None) -> Path:
    ensure_ffmpeg()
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
            working_dir = cfg.temp_dir / ("job_" + Path(input_path_or_url).stem.replace(" ", "_"))
        working_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize Timestamp Manager
        timestamp_manager = TimestampManager(working_dir)
        
        _report(progress_cb, "prepare", "Loading input")
        video_path = load_input(input_path_or_url, working_dir)
        progress.advance(t_download)

        _report(progress_cb, "validate", "Validating limits")
        _stage(progress_cb, "VALIDATE", lambda: _validate_limits(str(video_path), cfg))
        duration_s, _ = media_info(str(video_path))

        t_audio = progress.add_task("Extracting audio", total=1)
        _report(progress_cb, "audio_extract", "Extracting audio")
        audio_wav = working_dir / "audio_16k_mono.wav"
        _stage(progress_cb, "EXTRACT", lambda: extract_audio(str(video_path), str(audio_wav), sr=16000))
        progress.advance(t_audio)

        # New: Audio Separation Stage (if enabled)
        vocals_wav = None
        instrumental_wav = None
        if cfg.enable_audio_separation:
            t_separation = progress.add_task("Separating vocals from music", total=1)
            _report(progress_cb, "separation", "Separating vocals from background music using Demucs")
            
            def _do_separation():
                nonlocal vocals_wav, instrumental_wav
                from .utils.audio_separation import separate_audio_sync
                separation_dir = working_dir / "separation"
                vocals_wav, instrumental_wav = separate_audio_sync(
                    str(audio_wav),
                    separation_dir,
                    model_name=cfg.demucs_model,
                    device=cfg.device
                )
                # Use separated vocals for ASR
                import shutil
                shutil.copy2(vocals_wav, audio_wav)
            
            _stage(progress_cb, "SEPARATION", _do_separation)
            progress.advance(t_separation)

        # New: Speaker Diarization Stage
        t_diarization = progress.add_task("Speaker Diarization & Voice Analysis", total=1)
        _report(progress_cb, "diarization", "Running speaker diarization and voice analysis")
        
        diarization_results = []
        speaker_profiles = {}
        
        def _do_diarization():
            nonlocal diarization_results, speaker_profiles
            
            try:
                # Try advanced diarization first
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
                
                logger.info(f"Diarization completed: {len(diarization_results)} segments, {len(speaker_profiles)} speakers")
                
            except Exception as e:
                logger.warning(f"Diarization failed, continuing without speaker separation: {e}")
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

        t_asr = progress.add_task("ASR & language detection", total=1)
        _report(progress_cb, "asr", "Running ASR and language detection")
        asr = None
        def _do_asr():
            nonlocal asr
            asr = transcribe(str(audio_wav), device=cfg.device)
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
        
        # Select appropriate API key and backend based on processing mode
        api_key = None
        translation_backend = cfg.translation_backend
        
        if cfg.processing_mode == "online" and cfg.online_use_gemini:
            # Online mode: Use Gemini for both translation and TTS
            translation_backend = "gemini"
            api_key = cfg.gemini_api_key
            _report(progress_cb, "mode", "Online mode: Using Gemini for translation and TTS")
        else:
            # Offline mode or other backends
            if cfg.translation_backend == "gemini":
                api_key = cfg.gemini_api_key
            elif cfg.translation_backend == "openrouter":
                api_key = cfg.openrouter_api_key
            elif cfg.translation_backend == "openai":
                api_key = cfg.openai_api_key
            _report(progress_cb, "mode", f"Offline mode: Using {cfg.translation_backend} for translation")
            
        translated = []
        def _do_translate():
            nonlocal translated
            translated = translate_segments_backend(asr.segments, cfg.target_language, translation_backend, api_key, cfg)
        _stage(progress_cb, "TRANSLATE", _do_translate)
        progress.advance(t_trans)
        try:
            tprev = "\n".join(ts.translated_text for ts in translated[:20])
            _report(progress_cb, "translation_preview", tprev)
        except Exception:
            pass

        from .utils.srt import write_srt_from_segments, write_srt_from_translated
        srt_src = working_dir / "original.srt"
        srt_tr = working_dir / f"translated_{cfg.target_language}.srt"
        write_srt_from_segments(asr.segments, srt_src)
        write_srt_from_translated(translated, srt_tr)
        _report(progress_cb, "artifacts", f"{srt_src}|{srt_tr}")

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
        def _do_tts():
            nonlocal assets
            if cfg.processing_mode == "online" and cfg.online_use_gemini:
                # Online mode: Use Gemini TTS
                from .tts.gemini_tts import GeminiTTS
                if not cfg.gemini_api_key:
                    raise ValueError("Gemini API key required for online mode")
                
                gemini_tts = GeminiTTS(cfg.gemini_api_key)
                assets = asyncio.run(gemini_tts.synthesize_segments(
                    translated, 
                    cfg.target_language, 
                    tts_dir, 
                    speaker_profiles=speaker_profiles,
                    on_segment=_on_seg
                ))
                _report(progress_cb, "tts_engine", "Using Gemini TTS")
            else:
                # Offline mode: Use Edge TTS
                from .tts.edge_tts_engine import pick_edge_voice_for_language, synthesize_segments_edge
                # Determine target locale from cfg.target_language
                target_locale = cfg.target_language or "th"
                # Use per-language preferred voice if possible
                dynamic_voice = pick_edge_voice_for_language(target_locale, cfg.edge_tts_voice_default)
                assets = synthesize_segments_edge(translated, dynamic_voice, tts_dir, on_segment=_on_seg, enable_mixed_language=cfg.tts_enable_mixed_language, speaker_profiles=speaker_profiles)
                _report(progress_cb, "tts_engine", "Using Edge TTS")
        _stage(progress_cb, "TTS", _do_tts)
        progress.advance(t_tts)

        t_mux = progress.add_task("Muxing", total=1)
        _report(progress_cb, "mux", "Muxing audio back into video")
        out_voice_wav = working_dir / "voice_timeline.wav"
        out_video = None
        
        def _do_mux():
            nonlocal out_video
            _render_assets_to_wav(assets, out_voice_wav)
            
            # New: Mix new vocals with original instrumental music (if separation was enabled)
            if cfg.enable_audio_separation and vocals_wav and instrumental_wav:
                _report(progress_cb, "mixing", "Mixing new vocals with original background music")
                from .utils.audio_separation import AudioSeparator
                
                # Adjust music level for better mixing
                adjusted_instrumental = working_dir / "instrumental_adjusted.wav"
                separator = AudioSeparator(model_name=cfg.demucs_model, device=cfg.device)
                separator.adjust_music_level(
                    instrumental_wav,
                    adjusted_instrumental,
                    target_level_db=cfg.music_target_level_db
                )
                
                # Mix vocals with adjusted instrumental
                final_audio = working_dir / "final_mixed_audio.wav"
                separator.mix_audio(
                    out_voice_wav,
                    adjusted_instrumental,
                    final_audio,
                    vocals_gain_db=cfg.vocals_gain_db,
                    instrumental_gain_db=cfg.instrumental_gain_db
                )
                
                # Use mixed audio for final video
                final_voice_wav = final_audio
            else:
                final_voice_wav = out_voice_wav
            
            out_video = Path(cfg.output_path) if cfg.output_path else (cfg.output_dir / f"{video_path.stem}.translated.{cfg.target_language}.mp4")
            replace_audio(str(video_path), str(final_voice_wav), str(out_video))
        
        _stage(progress_cb, "MUX", _do_mux)
        progress.advance(t_mux)

        console.print(f"✅ Done: {out_video}")
        _report(progress_cb, "done", str(out_video))
        return out_video