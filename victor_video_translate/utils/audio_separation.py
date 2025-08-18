from __future__ import annotations
import asyncio
import subprocess
import tempfile
from pathlib import Path
from typing import Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class AudioSeparator:
    """Audio Source Separation using Demucs v4 for vocal/instrumental separation"""
    
    def __init__(self, model_name: str = "htdemucs", device: str = "auto"):
        self.model_name = model_name
        # Normalize device: map "auto" -> cuda if available else cpu
        dev = (device or "auto").lower()
        if dev == "auto":
            try:
                import torch  # type: ignore
                dev = "cuda" if torch.cuda.is_available() else "cpu"
            except Exception:
                dev = "cpu"
        if dev not in ("cpu", "cuda"):
            dev = "cpu"
        self.device = dev
        self._ensure_demucs_installed()
    
    def _ensure_demucs_installed(self):
        """Ensure Demucs is installed and available.
        We avoid hard-failing the whole pipeline; callers may catch and fallback.
        """
        try:
            import demucs  # noqa: F401
            # If import works, demucs CLI should also be available via package entrypoint
            logger.info("Demucs is available")
        except ImportError as e:
            # Raise a clearer error for the separation stage while allowing pipeline to handle it
            raise ImportError("demucs_missing") from e
    
    async def separate_audio(
        self, 
        input_path: str, 
        output_dir: Path,
        keep_original: bool = True
    ) -> Tuple[Path, Path]:
        """
        Separate audio into vocals and instrumental tracks
        
        Args:
            input_path: Path to input audio/video file
            output_dir: Directory to save separated tracks
            keep_original: Whether to keep original audio as backup
            
        Returns:
            Tuple of (vocals_path, instrumental_path)
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Create temporary directory for Demucs output
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Run Demucs separation
            cmd = [
                "demucs",
                "-n", self.model_name,           # model name (e.g., htdemucs)
                "--two-stems", "vocals",       # Separate into vocals and instrumental
                "--device", self.device,
                "-o", str(temp_path),
                input_path
            ]
            
            logger.info(f"Running Demucs: {' '.join(cmd)}")
            
            try:
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    check=True
                )
                logger.info("Demucs separation completed successfully")
                
            except subprocess.CalledProcessError as e:
                logger.error(f"Demucs failed: {e.stderr}")
                raise RuntimeError(f"Audio separation failed: {e.stderr}")
            
            # Find the separated files
            # Demucs creates: temp_dir/model_name/song_name/vocals.wav and instrumental.wav
            demucs_output = None
            for item in temp_path.iterdir():
                if item.is_dir() and item.name == self.model_name:
                    demucs_output = item
                    break
            
            if not demucs_output:
                raise RuntimeError("Demucs output directory not found")
            
            # Find the song directory (usually named after input file)
            song_dir = None
            for item in demucs_output.iterdir():
                if item.is_dir():
                    song_dir = item
                    break
            
            if not song_dir:
                raise RuntimeError("Song output directory not found")
            
            # Locate separated files
            vocals_file = song_dir / "vocals.wav"
            # Instrumental may be named differently depending on options/models
            possible_instrumental_names = [
                "instrumental.wav",
                "no_vocals.wav",
                "accompaniment.wav",
                "inst.wav"
            ]
            instrumental_file = None
            for name in possible_instrumental_names:
                cand = song_dir / name
                if cand.exists():
                    instrumental_file = cand
                    break
            
            if (not vocals_file.exists()) or (instrumental_file is None):
                raise RuntimeError("Separated audio files not found")
            
            # Copy files to output directory
            vocals_output = output_dir / "vocals_separated.wav"
            instrumental_output = output_dir / "instrumental_separated.wav"
            
            import shutil
            shutil.copy2(vocals_file, vocals_output)
            shutil.copy2(instrumental_file, instrumental_output)
            
            # Keep original audio if requested
            if keep_original:
                original_output = output_dir / "original_audio.wav"
                # Extract audio from video if needed
                if input_path.lower().endswith(('.mp4', '.avi', '.mov', '.mkv')):
                    self._extract_audio(input_path, original_output)
                else:
                    shutil.copy2(input_path, original_output)
            
            logger.info(f"Audio separation completed. Vocals: {vocals_output}, Instrumental: {instrumental_output}")
            
            return vocals_output, instrumental_output
    
    def _extract_audio(self, video_path: str, audio_output: Path):
        """Extract audio from video file using FFmpeg"""
        try:
            cmd = [
                "ffmpeg", "-y",
                "-i", video_path,
                "-vn", "-acodec", "pcm_s16le",
                "-ar", "44100",
                "-ac", "2",
                str(audio_output)
            ]
            
            subprocess.run(cmd, check=True, capture_output=True)
            logger.info(f"Audio extracted to {audio_output}")
            
        except subprocess.CalledProcessError as e:
            logger.warning(f"Failed to extract audio: {e}")
            # Fallback: try to copy if it's already an audio file
            import shutil
            shutil.copy2(video_path, audio_output)
    
    def mix_audio(
        self,
        vocals_path: Path,
        instrumental_path: Path,
        output_path: Path,
        vocals_gain_db: float = 0.0,
        instrumental_gain_db: float = -3.0
    ) -> Path:
        """
        Mix vocals and instrumental tracks with specified gain levels
        
        Args:
            vocals_path: Path to vocals audio
            instrumental_path: Path to instrumental audio
            output_path: Path for mixed output
            vocals_gain_db: Gain for vocals in dB (0 = no change)
            instrumental_gain_db: Gain for instrumental in dB (negative = quieter)
            
        Returns:
            Path to mixed audio file
        """
        try:
            # Use FFmpeg for high-quality mixing
            cmd = [
                "ffmpeg", "-y",
                "-i", str(vocals_path),
                "-i", str(instrumental_path),
                "-filter_complex",
                f"[0:a]volume={10**(vocals_gain_db/20):.6f}[vocals];"
                f"[1:a]volume={10**(instrumental_gain_db/20):.6f}[inst];"
                f"[vocals][inst]amix=inputs=2:duration=longest:dropout_transition=0",
                "-c:a", "pcm_s16le",
                "-ar", "44100",
                "-ac", "2",
                str(output_path)
            ]
            
            subprocess.run(cmd, check=True, capture_output=True)
            logger.info(f"Audio mixed successfully to {output_path}")
            
            return output_path
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Audio mixing failed: {e}")
            raise RuntimeError(f"Failed to mix audio: {e}")
    
    def adjust_music_level(
        self,
        instrumental_path: Path,
        output_path: Path,
        target_level_db: float = -18.0
    ) -> Path:
        """
        Adjust instrumental music level to target LUFS for better mixing
        
        Args:
            instrumental_path: Path to instrumental audio
            output_path: Path for adjusted output
            target_level_db: Target level in dB (typically -18 to -20 for background music)
            
        Returns:
            Path to adjusted audio file
        """
        try:
            # Use FFmpeg with loudnorm filter for professional audio leveling
            cmd = [
                "ffmpeg", "-y",
                "-i", str(instrumental_path),
                "-af", f"loudnorm=I={target_level_db}:TP=-1.5:LRA=11",
                "-c:a", "pcm_s16le",
                "-ar", "44100",
                "-ac", "2",
                str(output_path)
            ]
            
            subprocess.run(cmd, check=True, capture_output=True)
            logger.info(f"Music level adjusted to {target_level_db} dB")
            
            return output_path
            
        except subprocess.CalledProcessError as e:
            logger.warning(f"Failed to adjust music level: {e}")
            # Fallback: copy original file
            import shutil
            shutil.copy2(instrumental_path, output_path)
            return output_path


async def separate_audio_async(
    input_path: str,
    output_dir: Path,
    model_name: str = "htdemucs",
    device: str = "auto"
) -> Tuple[Path, Path]:
    """Async wrapper for audio separation"""
    separator = AudioSeparator(model_name=model_name, device=device)
    return await separator.separate_audio(input_path, output_dir)


def separate_audio_sync(
    input_path: str,
    output_dir: Path,
    model_name: str = "htdemucs",
    device: str = "auto"
) -> Tuple[Path, Path]:
    """Synchronous wrapper for audio separation"""
    try:
        return asyncio.run(separate_audio_async(input_path, output_dir, model_name, device))
    except RuntimeError:
        # If already in event loop, create new one
        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(
                separate_audio_async(input_path, output_dir, model_name, device)
            )
        finally:
            loop.close()
