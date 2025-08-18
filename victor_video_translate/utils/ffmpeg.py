from __future__ import annotations
import json
import shutil
import subprocess
from pathlib import Path
from typing import Optional, Tuple

# Add logger for debugging
try:
    from ..utils.logger import get_logger
    logger = get_logger(__name__)
except ImportError:
    import logging
    logger = logging.getLogger(__name__)


class FFmpegError(RuntimeError):
    pass


def ensure_ffmpeg() -> None:
    for exe in ("ffmpeg", "ffprobe"):
        if not shutil.which(exe):
            raise FFmpegError(f"{exe} not found in PATH. Please install FFmpeg and ensure it's available.")


def run(cmd: list[str]) -> None:
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if p.returncode != 0:
        raise FFmpegError(p.stderr.strip())


def probe(path: str) -> dict:
    ensure_ffmpeg()
    p = subprocess.run(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if p.returncode != 0:
        raise FFmpegError(p.stderr.strip())
    return json.loads(p.stdout)


def media_info(path: str) -> Tuple[float, int]:
    info = probe(path)
    duration = float(info.get("format", {}).get("duration", 0.0))
    size_bytes = int(info.get("format", {}).get("size", 0))
    return duration, size_bytes


def extract_audio(input_video: str, output_wav: str, sr: int = 16000) -> None:
    ensure_ffmpeg()
    cmd = [
        "ffmpeg", "-y", "-i", input_video,
        "-ac", "1", "-ar", str(sr), "-vn", output_wav,
    ]
    run(cmd)


def replace_audio(input_video: str, input_audio: str, output_video: str) -> None:
    ensure_ffmpeg()
    
    # Get video and audio durations to determine strategy
    try:
        video_info = media_info(input_video)
        audio_info = media_info(input_audio)
        
        video_duration = video_info[0] if isinstance(video_info, tuple) else video_info.get('duration', 0)
        audio_duration = audio_info[0] if isinstance(audio_info, tuple) else audio_info.get('duration', 0)
        
        print(f"🎬 Video duration: {video_duration:.2f}s, Audio duration: {audio_duration:.2f}s")
        logger.info(f"🎬 REPLACE_AUDIO: Video={video_duration:.2f}s, Audio={audio_duration:.2f}s")
        
        # ตรวจสอบเสียงว่าเป็นเสียงเงียบหรือไม่
        if audio_duration > 0:
            is_silent = _check_audio_silence(input_audio)
            if is_silent:
                logger.warning(f"⚠️ SILENT_AUDIO_DETECTED: {input_audio}")
                print(f"⚠️ Warning: Audio appears to be silent, will boost volume")
        
        # Strategy 1: If audio is shorter than video, create padded audio first
        if audio_duration < video_duration and audio_duration > 0 and video_duration > 0:
            print(f"🔊 Audio is shorter ({audio_duration:.1f}s < {video_duration:.1f}s), creating padded audio")
            logger.info(f"🔊 PADDING_AUDIO: {audio_duration:.1f}s -> {video_duration:.1f}s")
            
            # Create temporary padded audio file
            import tempfile
            temp_audio = f"{output_video}.temp_padded.wav"
            
            # Step 1: Create padded audio that matches video duration
            pad_cmd = [
                "ffmpeg", "-y",
                "-i", input_audio,
                "-af", f"apad=whole_dur={video_duration}",
                "-c:a", "pcm_s16le",
                temp_audio
            ]
            
            print(f"🔄 Running: {' '.join(pad_cmd)}")
            run(pad_cmd)
            
            # Step 2: Replace video audio with padded audio + volume boost
            cmd = [
                "ffmpeg", "-y",
                "-i", input_video,
                "-i", temp_audio,
                "-c:v", "copy",
                "-af", "volume=2.0,loudnorm=I=-16:TP=-1.5:LRA=11",
                "-c:a", "aac", "-b:a", "192k",
                "-map", "0:v:0",
                "-map", "1:a:0",
                "-t", str(video_duration),
                output_video
            ]
            
            print(f"🔄 Running: {' '.join(cmd)}")
            run(cmd)
            
            # Clean up temp file
            try:
                Path(temp_audio).unlink(missing_ok=True)
            except:
                pass
                
        else:
            # Strategy 2: Audio is same length or longer - replace with enhancement
            print(f"🔄 Audio length OK, direct replacement with enhancement")
            cmd = [
                "ffmpeg", "-y",
                "-i", input_video,
                "-i", input_audio,
                "-c:v", "copy",
                "-af", "volume=2.0,loudnorm=I=-16:TP=-1.5:LRA=11",
                "-c:a", "aac", "-b:a", "192k",
                "-map", "0:v:0",
                "-map", "1:a:0",
                output_video
            ]
            
            print(f"🔄 Running: {' '.join(cmd)}")
            run(cmd)
            
    except Exception as e:
        print(f"⚠️ Could not analyze media info, using fallback: {e}")
        logger.warning(f"⚠️ REPLACE_AUDIO_FALLBACK: {e}")
        
        # Fallback: Enhanced replacement without duration checks
        cmd = [
            "ffmpeg", "-y", "-i", input_video, "-i", input_audio,
            "-c:v", "copy", 
            "-af", "volume=2.0,loudnorm=I=-16:TP=-1.5:LRA=11",
            "-c:a", "aac", "-b:a", "192k",
            "-map", "0:v:0", "-map", "1:a:0", 
            output_video,
        ]
        
        print(f"🔄 Fallback: {' '.join(cmd)}")
        run(cmd)


def time_stretch(input_wav: str, output_wav: str, factor: float) -> None:
    """Use ffmpeg atempo. If factor outside [0.5,2.0], chain filters."""
    ensure_ffmpeg()
    factors = []
    f = factor
    # constrain by chaining 2x or 0.5x until within range
    while f > 2.0:
        factors.append(2.0)
        f /= 2.0
    while f < 0.5:
        factors.append(0.5)
        f /= 0.5
    factors.append(f)
    filters = ",".join([f"atempo={x:.6f}" for x in factors])
    cmd = ["ffmpeg", "-y", "-i", input_wav, "-filter:a", filters, output_wav]
    run(cmd)


def concat_wavs(wavs: list[str], output_wav: str) -> None:
    """Concatenate wavs robustly. Re-encode to PCM to avoid header issues that can cause silence."""
    ensure_ffmpeg()
    list_file = Path(output_wav).with_suffix(".txt")
    absolute_paths = [Path(w).resolve().as_posix() for w in wavs]
    list_file.write_text("\n".join([f"file '{p}'" for p in absolute_paths]), encoding="utf-8")
    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", str(list_file),
        "-c:a", "pcm_s16le", "-ar", "16000", "-ac", "1",
        output_wav,
    ]
    try:
        run(cmd)
    finally:
        if list_file.exists():
            list_file.unlink()


def force_duration_exact(input_wav: str, output_wav: str, duration_s: float) -> None:
    """Pad or trim audio to match exact duration in seconds.
    Always outputs 16k mono PCM for consistency.
    """
    ensure_ffmpeg()
    dur = max(0.01, float(duration_s))
    filter_graph = f"apad=pad_dur={dur:.6f},atrim=duration={dur:.6f}"
    cmd = [
        "ffmpeg", "-y", "-i", input_wav,
        "-af", filter_graph,
        "-c:a", "pcm_s16le", "-ar", "16000", "-ac", "1",
        output_wav,
    ]
    run(cmd)


def trim_silence(input_wav: str, output_wav: str, start_threshold: float = 0.001, stop_threshold: float = 0.001, window: float = 0.02) -> None:
    """Trim leading and trailing silence using silenceremove.
    start/stop_threshold are in normalized amplitude (0..1); ffmpeg uses dB, convert to dBFS.
    """
    ensure_ffmpeg()
    import math
    def to_dbfs(x: float) -> float:
        x = max(1e-6, min(1.0, x))
        return 20.0 * math.log10(x)
    thr_db = to_dbfs(start_threshold)
    cmd = [
        "ffmpeg", "-y", "-i", input_wav,
        "-af", f"silenceremove=start_threshold={thr_db}dB:stop_threshold={thr_db}dB:window={window}",
        output_wav,
    ]
    run(cmd)


def remux_mp4_faststart(input_media: str, output_mp4: str) -> None:
    """Remux to MP4 with faststart (moves moov atom to the beginning). No re-encode.
    Raises FFmpegError on failure.
    """
    ensure_ffmpeg()
    cmd = [
        "ffmpeg", "-y", "-i", input_media,
        "-c", "copy", "-movflags", "+faststart",
        output_mp4,
    ]
    run(cmd)


def transcode_to_mp4(input_media: str, output_mp4: str) -> None:
    """Transcode to a safe MP4 (H.264 + AAC) when remux fails or input is not MP4-compatible."""
    ensure_ffmpeg()
    cmd = [
        "ffmpeg", "-y", "-i", input_media,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-c:a", "aac", "-b:a", "160k",
        output_mp4,
    ]
    run(cmd)


def mix_wavs(main_wav: str, bg_wav: str, output_wav: str, bg_gain_db: float = -12.0) -> None:
    ensure_ffmpeg()
    filter_complex = f"[1:a]volume={10**(bg_gain_db/20):.6f}[bg];[0:a][bg]amix=inputs=2:duration=longest:dropout_transition=0"
    cmd = [
        "ffmpeg", "-y", "-i", main_wav, "-i", bg_wav, "-filter_complex", filter_complex, output_wav
    ]
    run(cmd)


def _check_audio_silence(audio_path: str) -> bool:
    """ตรวจสอบว่าไฟล์เสียงเป็นเสียงเงียบหรือไม่"""
    try:
        cmd = [
            'ffmpeg', '-i', audio_path, '-af', 'volumedetect',
            '-f', 'null', '-'
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        output = result.stderr
        
        # หาระดับเสียงสูงสุด
        for line in output.split('\n'):
            if 'max_volume:' in line:
                try:
                    max_volume = float(line.split('max_volume:')[1].split('dB')[0].strip())
                    # ถ้าระดับเสียงสูงสุดต่ำกว่า -40dB ถือว่าเงียบ
                    return max_volume < -40.0
                except:
                    return False
        return False
    except:
        return False


def trim_video(input_video: str, output_video: str, start_time: float, end_time: float, fast_copy: bool = True) -> None:
    """Trim video from start_time to end_time in seconds.
    
    Args:
        input_video: Path to input video file
        output_video: Path to output video file
        start_time: Start time in seconds
        end_time: End time in seconds
        fast_copy: If True, use stream copy for faster processing (no re-encoding)
    """
    ensure_ffmpeg()
    duration = end_time - start_time
    
    if fast_copy:
        # Fast copy without re-encoding
        cmd = [
            "ffmpeg", "-y", "-i", input_video,
            "-ss", str(start_time),
            "-t", str(duration),
            "-c", "copy",  # Copy streams without re-encoding
            output_video
        ]
    else:
        # Re-encode for better compatibility
        cmd = [
            "ffmpeg", "-y", "-i", input_video,
            "-ss", str(start_time),
            "-t", str(duration),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
            "-c:a", "aac", "-b:a", "160k",
            output_video
        ]
    
    run(cmd) 