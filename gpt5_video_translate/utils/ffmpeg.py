from __future__ import annotations
import json
import shutil
import subprocess
from pathlib import Path
from typing import Optional, Tuple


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
    cmd = [
        "ffmpeg", "-y", "-i", input_video, "-i", input_audio,
        "-c:v", "copy", "-map", "0:v:0", "-map", "1:a:0", "-shortest", output_video,
    ]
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