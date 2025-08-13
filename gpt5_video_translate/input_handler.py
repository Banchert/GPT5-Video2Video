"""
Enhanced Input Handler for Video Translation System
Supports file uploads, URLs (YouTube, Facebook, Google Drive), and audio quality validation
"""
import os
import re
import asyncio
import logging
from pathlib import Path
from typing import Dict, List, Optional, Union, Tuple
from dataclasses import dataclass
from enum import Enum
import tempfile
import shutil
import mimetypes
import hashlib

# Third-party imports
try:
    import yt_dlp
    YT_DLP_AVAILABLE = True
except ImportError:
    YT_DLP_AVAILABLE = False
    logging.warning("yt-dlp not available. YouTube/Facebook download disabled.")

try:
    import gdown
    GDOWN_AVAILABLE = True
except ImportError:
    GDOWN_AVAILABLE = False
    logging.warning("gdown not available. Google Drive download disabled.")

try:
    import librosa
    import numpy as np
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False
    logging.warning("librosa not available. Audio quality validation disabled.")

logger = logging.getLogger(__name__)

class InputType(Enum):
    """Input source types"""
    LOCAL_FILE = "local_file"
    YOUTUBE_URL = "youtube_url"
    FACEBOOK_URL = "facebook_url"
    GOOGLE_DRIVE_URL = "google_drive_url"
    OTHER_URL = "other_url"
    INVALID = "invalid"

class AudioQuality(Enum):
    """Audio quality levels"""
    EXCELLENT = "excellent"  # 44.1kHz+, 320kbps+
    GOOD = "good"           # 22.05kHz+, 128kbps+
    ACCEPTABLE = "acceptable" # 16kHz+, 64kbps+
    POOR = "poor"           # Below acceptable
    UNKNOWN = "unknown"

@dataclass
class InputInfo:
    """Information about input source"""
    input_type: InputType
    original_path: str
    processed_path: str
    file_size: int
    duration: Optional[float] = None
    audio_quality: AudioQuality = AudioQuality.UNKNOWN
    format_info: Dict = None
    metadata: Dict = None
    error_message: Optional[str] = None

@dataclass
class AudioQualityMetrics:
    """Audio quality metrics"""
    sample_rate: int
    bit_rate: Optional[int]
    channels: int
    duration: float
    noise_level: float
    dynamic_range: float
    snr: float  # Signal-to-Noise Ratio

class EnhancedInputHandler:
    """Enhanced input handler with comprehensive file support and validation"""
    
    def __init__(self, work_dir: Path, max_file_size: int = 2 * 1024 * 1024 * 1024):  # 2GB
        self.work_dir = Path(work_dir)
        self.max_file_size = max_file_size
        self.supported_formats = {
            'video': ['.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv', '.webm', '.m4v'],
            'audio': ['.mp3', '.wav', '.flac', '.aac', '.ogg', '.wma', '.m4a'],
            'image': ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff']
        }
        
        # URL patterns
        self.url_patterns = {
            'youtube': [
                r'(?:https?://)?(?:www\.)?(?:youtube\.com|youtu\.be)/watch\?v=[\w-]+',
                r'(?:https?://)?(?:www\.)?youtu\.be/[\w-]+',
                r'(?:https?://)?(?:www\.)?youtube\.com/embed/[\w-]+'
            ],
            'facebook': [
                r'(?:https?://)?(?:www\.)?facebook\.com/[\w.-]+/videos/[\w.-]+',
                r'(?:https?://)?(?:www\.)?fb\.com/[\w.-]+/videos/[\w.-]+'
            ],
            'google_drive': [
                r'(?:https?://)?(?:drive\.google\.com/file/d/[\w-]+)',
                r'(?:https?://)?(?:drive\.google\.com/open\?id=[\w-]+)',
                r'(?:https?://)?(?:docs\.google\.com/uc\?id=[\w-]+)'
            ]
        }
        
        self.work_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Enhanced Input Handler initialized with work directory: {self.work_dir}")

    def detect_input_type(self, input_source: str) -> InputType:
        """Detect input source type"""
        if not input_source:
            return InputType.INVALID
            
        # Check if it's a local file
        if os.path.exists(input_source):
            return InputType.LOCAL_FILE
            
        # Check URL patterns
        for platform, patterns in self.url_patterns.items():
            for pattern in patterns:
                if re.match(pattern, input_source, re.IGNORECASE):
                    if platform == 'youtube':
                        return InputType.YOUTUBE_URL
                    elif platform == 'facebook':
                        return InputType.FACEBOOK_URL
                    elif platform == 'google_drive':
                        return InputType.GOOGLE_DRIVE_URL
        
        # Check if it's a general URL
        if input_source.startswith(('http://', 'https://')):
            return InputType.OTHER_URL
            
        return InputType.INVALID

    async def process_input(self, input_source: str, target_format: str = "mp4") -> InputInfo:
        """Process input source and return InputInfo"""
        try:
            input_type = self.detect_input_type(input_source)
            
            if input_type == InputType.INVALID:
                raise ValueError(f"Invalid input source: {input_source}")
            
            logger.info(f"Processing {input_type.value}: {input_source}")
            
            if input_type == InputType.LOCAL_FILE:
                return await self._process_local_file(input_source, target_format)
            elif input_type == InputType.YOUTUBE_URL:
                return await self._process_youtube_url(input_source, target_format)
            elif input_type == InputType.FACEBOOK_URL:
                return await self._process_facebook_url(input_source, target_format)
            elif input_type == InputType.GOOGLE_DRIVE_URL:
                return await self._process_google_drive_url(input_source, target_format)
            elif input_type == InputType.OTHER_URL:
                return await self._process_other_url(input_source, target_format)
            else:
                raise ValueError(f"Unsupported input type: {input_type}")
                
        except Exception as e:
            logger.error(f"Error processing input {input_source}: {e}")
            return InputInfo(
                input_type=InputType.INVALID,
                original_path=input_source,
                processed_path="",
                file_size=0,
                error_message=str(e)
            )

    async def _process_local_file(self, file_path: str, target_format: str) -> InputInfo:
        """Process local file"""
        try:
            file_path = Path(file_path)
            if not file_path.exists():
                raise FileNotFoundError(f"File not found: {file_path}")
            
            # Check file size
            file_size = file_path.stat().st_size
            if file_size > self.max_file_size:
                raise ValueError(f"File too large: {file_size} bytes (max: {self.max_file_size})")
            
            # Copy to work directory
            dest_path = self.work_dir / f"input_{file_path.stem}.{target_format}"
            shutil.copy2(file_path, dest_path)
            
            # Get file info
            format_info = self._get_format_info(dest_path)
            audio_quality = await self._analyze_audio_quality(dest_path) if self._is_audio_video(dest_path) else AudioQuality.UNKNOWN
            
            return InputInfo(
                input_type=InputType.LOCAL_FILE,
                original_path=str(file_path),
                processed_path=str(dest_path),
                file_size=file_size,
                audio_quality=audio_quality,
                format_info=format_info
            )
            
        except Exception as e:
            logger.error(f"Error processing local file {file_path}: {e}")
            raise

    async def _process_youtube_url(self, url: str, target_format: str) -> InputInfo:
        """Process YouTube URL"""
        if not YT_DLP_AVAILABLE:
            raise ImportError("yt-dlp not available for YouTube download")
        
        try:
            # Generate unique filename
            url_hash = hashlib.md5(url.encode()).hexdigest()[:8]
            output_template = str(self.work_dir / f"youtube_{url_hash}.%(ext)s")
            
            ydl_opts = {
                "outtmpl": output_template,
                "format": f"best[ext={target_format}]/best",
                "merge_output_format": target_format,
                "noprogress": True,
                "quiet": True,
                "extractaudio": False,
                "audioformat": target_format if target_format in ['mp3', 'wav', 'm4a'] else None,
                "postprocessors": []
            }
            
            # Add audio extraction if target is audio format
            if target_format in ['mp3', 'wav', 'm4a']:
                ydl_opts["extractaudio"] = True
                ydl_opts["postprocessors"].append({
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': target_format,
                    'preferredquality': '192'
                })
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                
                if "requested_downloads" in info:
                    downloaded_file = info["requested_downloads"][0]["filepath"]
                else:
                    downloaded_file = ydl.prepare_filename(info)
                
                downloaded_path = Path(downloaded_file)
                
                # Rename to target format if needed
                if downloaded_path.suffix != f".{target_format}":
                    final_path = downloaded_path.with_suffix(f".{target_format}")
                    downloaded_path.rename(final_path)
                else:
                    final_path = downloaded_path
                
                # Get file info
                file_size = final_path.stat().st_size
                format_info = self._get_format_info(final_path)
                audio_quality = await self._analyze_audio_quality(final_path)
                
                return InputInfo(
                    input_type=InputType.YOUTUBE_URL,
                    original_path=url,
                    processed_path=str(final_path),
                    file_size=file_size,
                    duration=info.get('duration'),
                    audio_quality=audio_quality,
                    format_info=format_info,
                    metadata={
                        'title': info.get('title'),
                        'uploader': info.get('uploader'),
                        'view_count': info.get('view_count'),
                        'like_count': info.get('like_count')
                    }
                )
                
        except Exception as e:
            logger.error(f"Error processing YouTube URL {url}: {e}")
            raise

    async def _process_facebook_url(self, url: str, target_format: str) -> InputInfo:
        """Process Facebook URL"""
        if not YT_DLP_AVAILABLE:
            raise ImportError("yt-dlp not available for Facebook download")
        
        try:
            # Facebook URLs work with yt-dlp
            return await self._process_youtube_url(url, target_format)
        except Exception as e:
            logger.error(f"Error processing Facebook URL {url}: {e}")
            raise

    async def _process_google_drive_url(self, url: str, target_format: str) -> InputInfo:
        """Process Google Drive URL"""
        if not GDOWN_AVAILABLE:
            raise ImportError("gdown not available for Google Drive download")
        
        try:
            # Extract file ID from URL
            file_id = self._extract_gdrive_id(url)
            if not file_id:
                raise ValueError("Could not extract Google Drive file ID")
            
            # Generate output filename
            output_path = self.work_dir / f"gdrive_{file_id}.{target_format}"
            
            # Download file
            gdown.download(
                f"https://drive.google.com/uc?id={file_id}",
                str(output_path),
                quiet=False
            )
            
            if not output_path.exists():
                raise ValueError("Failed to download Google Drive file")
            
            # Get file info
            file_size = output_path.stat().st_size
            format_info = self._get_format_info(output_path)
            audio_quality = await self._analyze_audio_quality(output_path) if self._is_audio_video(output_path) else AudioQuality.UNKNOWN
            
            return InputInfo(
                input_type=InputType.GOOGLE_DRIVE_URL,
                original_path=url,
                processed_path=str(output_path),
                file_size=file_size,
                audio_quality=audio_quality,
                format_info=format_info
            )
            
        except Exception as e:
            logger.error(f"Error processing Google Drive URL {url}: {e}")
            raise

    async def _process_other_url(self, url: str, target_format: str) -> InputInfo:
        """Process other URLs (generic download)"""
        try:
            import requests
            
            # Generate filename from URL
            url_hash = hashlib.md5(url.encode()).hexdigest()[:8]
            output_path = self.work_dir / f"url_{url_hash}.{target_format}"
            
            # Download file
            response = requests.get(url, stream=True, timeout=60)
            response.raise_for_status()
            
            with open(output_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            # Validate container with ffprobe; if invalid MP4, try remux/convert
            from .utils.ffmpeg import probe, remux_mp4_faststart, transcode_to_mp4
            try:
                _ = probe(str(output_path))
            except Exception:
                # Attempt fast remux
                try:
                    fixed = output_path.with_suffix('.fixed.mp4')
                    remux_mp4_faststart(str(output_path), str(fixed))
                    output_path = fixed
                except Exception:
                    # Fallback: transcode to safe MP4
                    fixed2 = output_path.with_suffix('.safe.mp4')
                    transcode_to_mp4(str(output_path), str(fixed2))
                    output_path = fixed2

            # Get file info
            file_size = output_path.stat().st_size
            format_info = self._get_format_info(output_path)
            audio_quality = await self._analyze_audio_quality(output_path) if self._is_audio_video(output_path) else AudioQuality.UNKNOWN
            
            return InputInfo(
                input_type=InputType.OTHER_URL,
                original_path=url,
                processed_path=str(output_path),
                file_size=file_size,
                audio_quality=audio_quality,
                format_info=format_info
            )
            
        except Exception as e:
            logger.error(f"Error processing URL {url}: {e}")
            raise

    def _extract_gdrive_id(self, url: str) -> Optional[str]:
        """Extract Google Drive file ID from URL"""
        patterns = [
            r'/file/d/([a-zA-Z0-9_-]+)',
            r'id=([a-zA-Z0-9_-]+)',
            r'/uc\?id=([a-zA-Z0-9_-]+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        
        return None

    def _get_format_info(self, file_path: Path) -> Dict:
        """Get file format information"""
        try:
            import magic
            
            mime_type, _ = mimetypes.guess_type(str(file_path))
            file_magic = magic.from_file(str(file_path), mime=True)
            
            return {
                'extension': file_path.suffix,
                'mime_type': mime_type,
                'magic_type': file_magic,
                'size_bytes': file_path.stat().st_size
            }
        except ImportError:
            # Fallback without magic
            mime_type, _ = mimetypes.guess_type(str(file_path))
            return {
                'extension': file_path.suffix,
                'mime_type': mime_type,
                'size_bytes': file_path.stat().st_size
            }

    def _is_audio_video(self, file_path: Path) -> bool:
        """Check if file is audio or video"""
        print(f"DEBUG: Checking if file is audio/video: {file_path}")
        mime_type, _ = mimetypes.guess_type(str(file_path))
        print(f"DEBUG: MIME type: {mime_type}")
        
        if mime_type:
            is_av = mime_type.startswith(('audio/', 'video/'))
            print(f"DEBUG: MIME type check result: {is_av}")
            if is_av:
                return True
        
        # Check extension
        ext = file_path.suffix.lower()
        print(f"DEBUG: File extension: {ext}")
        print(f"DEBUG: Supported audio formats: {self.supported_formats['audio']}")
        print(f"DEBUG: Supported video formats: {self.supported_formats['video']}")
        
        is_supported = ext in self.supported_formats['audio'] + self.supported_formats['video']
        print(f"DEBUG: Extension check result: {is_supported}")
        return is_supported

    async def _analyze_audio_quality(self, file_path: Path) -> AudioQuality:
        """Analyze audio quality"""
        if not LIBROSA_AVAILABLE:
            return AudioQuality.UNKNOWN
        
        try:
            # Load audio file
            y, sr = librosa.load(str(file_path), sr=None)
            
            # Calculate metrics
            duration = len(y) / sr
            noise_level = np.std(y[:int(sr * 0.1)])  # First 0.1 seconds as noise reference
            dynamic_range = np.max(y) - np.min(y)
            snr = 20 * np.log10(np.mean(np.abs(y)) / noise_level) if noise_level > 0 else 100
            
            # Determine quality based on metrics
            if sr >= 44100 and snr > 60:
                return AudioQuality.EXCELLENT
            elif sr >= 22050 and snr > 40:
                return AudioQuality.GOOD
            elif sr >= 16000 and snr > 20:
                return AudioQuality.ACCEPTABLE
            else:
                return AudioQuality.POOR
                
        except Exception as e:
            logger.warning(f"Could not analyze audio quality for {file_path}: {e}")
            return AudioQuality.UNKNOWN

    def validate_file(self, file_path: Path) -> Tuple[bool, List[str]]:
        """Validate file for processing"""
        print(f"DEBUG: Validating file: {file_path}")
        errors = []
        
        # Check if file exists
        if not file_path.exists():
            print(f"DEBUG: File does not exist: {file_path}")
            errors.append("File does not exist")
            return False, errors
        
        print(f"DEBUG: File exists, checking size...")
        
        # Check file size
        try:
            file_size = file_path.stat().st_size
            print(f"DEBUG: File size: {file_size} bytes, max: {self.max_file_size}")
            if file_size == 0:
                print(f"DEBUG: File is empty")
                errors.append("File is empty")
            elif file_size > self.max_file_size:
                print(f"DEBUG: File too large")
                errors.append(f"File too large: {file_size} bytes (max: {self.max_file_size})")
        except OSError as e:
            print(f"DEBUG: OSError checking file size: {e}")
            errors.append("Cannot access file")
        
        print(f"DEBUG: Checking file format...")
        
        # Check file format
        is_av = self._is_audio_video(file_path)
        print(f"DEBUG: Is audio/video: {is_av}")
        if not is_av:
            print(f"DEBUG: File format not supported")
            errors.append("File is not a supported audio/video format")
        
        print(f"DEBUG: Checking file permissions...")
        
        # Check file permissions
        try:
            if not os.access(file_path, os.R_OK):
                print(f"DEBUG: File not readable")
                errors.append("File is not readable")
        except OSError as e:
            print(f"DEBUG: OSError checking permissions: {e}")
            errors.append("Cannot check file permissions")
        
        print(f"DEBUG: Validation complete. Errors: {errors}")
        return len(errors) == 0, errors

    def get_supported_formats(self) -> Dict[str, List[str]]:
        """Get supported file formats"""
        return self.supported_formats.copy()

    def cleanup_temp_files(self):
        """Clean up temporary files"""
        try:
            for file_path in self.work_dir.glob("*"):
                if file_path.is_file():
                    file_path.unlink()
                elif file_path.is_dir():
                    shutil.rmtree(file_path)
            logger.info("Temporary files cleaned up")
        except Exception as e:
            logger.error(f"Error cleaning up temporary files: {e}")

# Global instance
input_handler = None

def get_input_handler(work_dir: Path) -> EnhancedInputHandler:
    """Get global input handler instance"""
    global input_handler
    if input_handler is None:
        input_handler = EnhancedInputHandler(work_dir)
    return input_handler
