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
from .utils.download import load_input
from .utils.ffmpeg import media_info, extract_audio, replace_audio, concat_wavs, ensure_ffmpeg
from .asr.whisper_asr import transcribe
from .translation.translator import translate_segments_backend
from .tts.edge_tts_engine import synthesize_segments_edge
from .tts.tts_cache import get_tts_cache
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
    try:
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
                    try:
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
                    except ImportError as ie:
                        # Demucs not installed; log and continue without separation
                        logger.warning(f"Audio separation skipped (Demucs missing): {ie}")
                    except Exception as e:
                        # Any other failure: skip separation but continue pipeline
                        logger.warning(f"Audio separation failed, continuing without it: {e}")
                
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
                
                if cfg.processing_mode == "online" and cfg.online_use_gemini:
                    # Online mode: Use Gemini TTS
                    from .tts.gemini_tts import GeminiTTS
                    if not cfg.gemini_api_key:
                        raise ValueError("Gemini API key required for online mode")
                    
                    gemini_tts = GeminiTTS(cfg.gemini_api_key)
                    assets = await gemini_tts.synthesize_segments(
                        translated, 
                        cfg.target_language, 
                        tts_dir, 
                        speaker_profiles=speaker_profiles,
                        on_segment=_on_seg
                    )
                    _report(progress_cb, "tts_engine", "Using Gemini TTS")
                else:
                    # Offline mode: Use Edge TTS
                    from .tts.edge_tts_engine import pick_edge_voice_for_language, synthesize_segments_edge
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
                        # Edge TTS is async, call it directly
                        _report(progress_cb, "tts_edge_start", f"Starting Edge TTS with voice: {dynamic_voice}")
                        logger.info(f"TTS: Starting Edge TTS with voice: {dynamic_voice}")
                        assets = synthesize_segments_edge(
                            translated,
                            dynamic_voice,
                            tts_dir,
                            on_segment=_on_seg,
                            enable_mixed_language=cfg.tts_enable_mixed_language,
                            speaker_profiles=speaker_profiles,
                            max_concurrency=2,
                        )
                        _report(progress_cb, "tts_engine", "Using Edge TTS")
                        logger.info(f"TTS: Edge TTS completed with {len(assets)} assets")
                    except Exception as e:
                        logger.warning(f"Edge TTS failed, trying to generate actual TTS: {e}")
                        # Fallback: try to generate actual TTS with basic voice
                        try:
                            from .tts.edge_tts_engine import synthesize_segments_edge
                            # Use appropriate voice for target language as fallback
                            if cfg.target_language == "lo":
                                fallback_voice = "lo-LA-ChanthavongNeural"  # Lao voice
                            elif cfg.target_language == "th":
                                fallback_voice = "th-TH-NiwatNeural"  # Thai voice
                            elif cfg.target_language == "en":
                                fallback_voice = "en-US-JennyNeural"  # English voice
                            else:
                                fallback_voice = cfg.edge_tts_voice_default  # Use configured default
                            
                            assets = synthesize_segments_edge(
                                translated,
                                fallback_voice,
                                tts_dir,
                                on_segment=_on_seg,
                                enable_mixed_language=False,
                                speaker_profiles=speaker_profiles,
                                max_concurrency=2,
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
            
            # Verify TTS assets were created
            if not assets:
                print("⚠️ No TTS assets generated, creating silent audio fallback...")
                
                # Create silent audio assets as fallback
                from .utils.audio_effects import create_silent_audio
                silent_assets = []
                
                for i, seg in enumerate(translated):
                    try:
                        duration = seg.base.end_time - seg.base.start_time
                        silent_file = working_dir / f"silent_{i:04d}.wav"
                        create_silent_audio(silent_file, duration)
                        
                        # Create asset object
                        asset = AudioAsset(
                            path=str(silent_file),
                            start_time=seg.base.start_time,
                            end_time=seg.base.end_time
                        )
                        silent_assets.append(asset)
                        
                    except Exception as e:
                        print(f"   ⚠️ Failed to create silent audio for segment {i}: {e}")
                
                if silent_assets:
                    assets = silent_assets
                    print(f"   ✅ Created {len(assets)} silent audio assets as fallback")
                    _report(progress_cb, "tts_fallback", f"Using silent audio fallback ({len(assets)} segments)")
                else:
                    raise ValueError("No TTS assets generated and silent fallback failed")
            
            # Check if assets have actual audio files
            valid_assets = []
            for asset in assets:
                if Path(asset.path).exists() and Path(asset.path).stat().st_size > 1024:  # At least 1KB
                    valid_assets.append(asset)
                else:
                    logger.warning(f"TTS asset missing or too small: {asset.path}")
            
            if not valid_assets:
                raise ValueError("No valid TTS audio files generated")
            
            assets = valid_assets  # Use only valid assets
            _report(progress_cb, "tts_verify", f"Generated {len(assets)} valid TTS assets")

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
                    separator = None
                    try:
                        separator = AudioSeparator(model_name=cfg.demucs_model, device=cfg.device)
                        separator.adjust_music_level(
                            instrumental_wav,
                            adjusted_instrumental,
                            target_level_db=cfg.music_target_level_db
                        )
                    except Exception:
                        # If separator construction fails due to Demucs import, fallback to copying instrumental
                        import shutil
                        shutil.copy2(instrumental_wav, adjusted_instrumental)
                    
                    # Mix vocals with adjusted instrumental
                    final_audio = working_dir / "final_mixed_audio.wav"
                    if separator is not None:
                        separator.mix_audio(
                            out_voice_wav,
                            adjusted_instrumental,
                            final_audio,
                            vocals_gain_db=cfg.vocals_gain_db,
                            instrumental_gain_db=cfg.instrumental_gain_db
                        )
                        final_voice_wav = final_audio
                    else:
                        # Can't mix without separator; fall back to voice-only
                        final_voice_wav = out_voice_wav
                else:
                    final_voice_wav = out_voice_wav
                
                out_video = Path(cfg.output_path) if cfg.output_path else (cfg.output_dir / f"{video_path.stem}.translated.{cfg.target_language}.mp4")
                # Use AAC audio to ensure audible output in MP4
                from .utils.ffmpeg import transcode_to_mp4
                try:
                    replace_audio(str(video_path), str(final_voice_wav), str(out_video))
                except Exception:
                    # Fallback to safe transcode if remux fails
                    temp_mux = working_dir / "_temp_mux.mp4"
                    replace_audio(str(video_path), str(final_voice_wav), str(temp_mux))
                    transcode_to_mp4(str(temp_mux), str(out_video))
            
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