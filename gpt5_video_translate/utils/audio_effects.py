from __future__ import annotations
from pathlib import Path
from typing import Optional
import numpy as np
import soundfile as sf

from .ffmpeg import ensure_ffmpeg, run


def apply_effect(input_wav: str, output_wav: str, effect: Optional[str]) -> str:
    """
    Apply a predefined audio effect using FFmpeg filters.
    Supported effects: 'robot', 'ghost', 'elder', 'child', 'pitch_up', 'pitch_down', None
    If effect is None or 'none', the input is copied to output.
    """
    ensure_ffmpeg()
    effect = (effect or "none").lower()

    if effect in ("none", "", "normal"):
        # Copy without changes
        run(["ffmpeg", "-y", "-i", input_wav, "-c", "copy", output_wav])
        return output_wav

    # Build filter chains
    if effect == "robot":
        # Bitcrusher + narrow band + tremolo for robotic timbre
        # Then normalize sample rate
        filter_chain = (
            "acrusher=bits=8:mode=log:aa=1,"
            "highpass=f=300,lowpass=f=3200,"
            "apulsator=mode=sine:freq=12:width=0.05"
        )
    elif effect == "ghost":
        # Subtle chorus + echo for a spooky/airy effect
        filter_chain = (
            "chorus=0.6:0.9:50:0.4:0.25:2,"
            "aecho=0.6:0.5:60|120:0.4|0.3"
        )
    elif effect == "elder":
        # Slight pitch-down preserving duration (asetrate + atempo)
        filter_chain = (
            "asetrate=44100*0.92,aresample=44100,atempo=1.087"
        )
    elif effect == "child" or effect == "pitch_up":
        # Slight pitch-up preserving duration
        filter_chain = (
            "asetrate=44100*1.06,aresample=44100,atempo=0.943"
        )
    elif effect == "pitch_down":
        filter_chain = (
            "asetrate=44100*0.94,aresample=44100,atempo=1.064"
        )
    else:
        # Unknown effect: pass-through copy
        run(["ffmpeg", "-y", "-i", input_wav, "-c", "copy", output_wav])
        return output_wav

    cmd = [
        "ffmpeg", "-y",
        "-i", input_wav,
        "-af", filter_chain,
        "-c:a", "pcm_s16le",
        "-ar", "44100",
        output_wav,
    ]
    run(cmd)
    return output_wav


def create_silent_audio(output_path: Path, duration_seconds: float, sample_rate: int = 44100) -> None:
    """Create a silent audio file with specified duration"""
    try:
        # Create silent audio data
        num_samples = int(duration_seconds * sample_rate)
        silent_data = np.zeros(num_samples, dtype=np.float32)
        
        # Save as WAV file
        sf.write(str(output_path), silent_data, sample_rate)
        print(f"   📢 Created silent audio: {duration_seconds:.2f}s -> {output_path}")
        
    except Exception as e:
        print(f"   ❌ Failed to create silent audio: {e}")
        
        # Fallback: use FFmpeg to create silent audio
        try:
            ensure_ffmpeg()
            run([
                "ffmpeg", "-y",
                "-f", "lavfi",
                "-i", f"anullsrc=channel_layout=mono:sample_rate={sample_rate}",
                "-t", str(duration_seconds),
                str(output_path)
            ])
            print(f"   📢 Created silent audio (ffmpeg): {duration_seconds:.2f}s -> {output_path}")
        except Exception as e2:
            print(f"   ❌ FFmpeg fallback also failed: {e2}")
            raise


