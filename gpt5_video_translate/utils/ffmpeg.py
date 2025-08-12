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
    """Concatenate wavs using concat demuxer."""
    ensure_ffmpeg()
    list_file = Path(output_wav).with_suffix(".txt")
    # Use absolute paths to avoid relative path confusion when the list file
    # resides in the same directory as the outputs (especially on Windows).
    absolute_paths = [Path(w).resolve().as_posix() for w in wavs]
    list_file.write_text("\n".join([f"file '{p}'" for p in absolute_paths]), encoding="utf-8")
    cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file), "-c", "copy", output_wav]
    try:
        run(cmd)
    finally:
        if list_file.exists():
            list_file.unlink()


def mix_wavs(main_wav: str, bg_wav: str, output_wav: str, bg_gain_db: float = -12.0) -> None:
    ensure_ffmpeg()
    filter_complex = f"[1:a]volume={10**(bg_gain_db/20):.6f}[bg];[0:a][bg]amix=inputs=2:duration=longest:dropout_transition=0"
    cmd = [
        "ffmpeg", "-y", "-i", main_wav, "-i", bg_wav, "-filter_complex", filter_complex, output_wav
    ]
    run(cmd) 