"""
RVC Voice Cloning Integration
Real-time voice conversion using RVC models
"""

from __future__ import annotations
import os
import sys
import asyncio
import tempfile
import shutil
from pathlib import Path
from typing import List, Optional, Dict, Any
import logging
import requests
from urllib.parse import urlparse

try:
    import librosa
    import soundfile as sf
    import numpy as np
    AUDIO_LIBS_AVAILABLE = True
except ImportError:
    AUDIO_LIBS_AVAILABLE = False
    librosa = None
    sf = None
    np = None

from ..workflow_types import AudioAsset
from ..utils.logger import get_logger

logger = get_logger(__name__)

class RVCVoiceCloner:
    """RVC Voice Cloning manager"""
    
    def __init__(self, model_path: str, device: str = "auto"):
        self.model_path = model_path
        self.device = device
        self.model = None
        self.is_initialized = False
        
        if not AUDIO_LIBS_AVAILABLE:
            raise ImportError("Audio processing libraries not available. Install with: pip install librosa soundfile")
    
    async def initialize_model(self) -> bool:
        """Initialize RVC model from path or URL"""
        if self.is_initialized:
            return True
            
        try:
            # Handle different model sources
            if self.model_path.startswith(('http://', 'https://')):
                # Download model from URL
                model_file = await self._download_model(self.model_path)
            elif os.path.exists(self.model_path):
                # Local model file
                model_file = self.model_path
            else:
                logger.error(f"RVC model not found: {self.model_path}")
                return False
            
            # Try to load RVC model (placeholder - needs actual RVC implementation)
            # This would integrate with RVC inference code
            logger.info(f"RVC model initialized: {model_file}")
            self.is_initialized = True
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize RVC model: {e}")
            return False
    
    async def _download_model(self, url: str) -> str:
        """Download RVC model from URL"""
        try:
            # Create models directory
            models_dir = Path(".models") / "rvc"
            models_dir.mkdir(parents=True, exist_ok=True)
            
            # Parse filename from URL
            parsed_url = urlparse(url)
            filename = os.path.basename(parsed_url.path) or "rvc_model.pth"
            model_file = models_dir / filename
            
            # Download if not already exists
            if not model_file.exists():
                logger.info(f"Downloading RVC model from: {url}")
                response = requests.get(url, stream=True)
                response.raise_for_status()
                
                with open(model_file, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                
                logger.info(f"Downloaded RVC model: {model_file}")
            
            return str(model_file)
            
        except Exception as e:
            logger.error(f"Failed to download RVC model: {e}")
            raise
    
    async def convert_audio(self, input_audio: str, output_audio: str) -> bool:
        """Convert audio using RVC model"""
        if not self.is_initialized:
            if not await self.initialize_model():
                return False
        
        try:
            # Load input audio
            audio, sr = librosa.load(input_audio, sr=None)
            
            # Placeholder for RVC inference
            # In a real implementation, this would:
            # 1. Preprocess audio (pitch extraction, feature extraction)
            # 2. Run through RVC model
            # 3. Post-process output
            
            # For now, just copy input to output (placeholder)
            logger.warning("RVC conversion is placeholder - using original audio")
            shutil.copy2(input_audio, output_audio)
            
            return True
            
        except Exception as e:
            logger.error(f"RVC conversion failed: {e}")
            return False
    
    async def convert_multiple_files(
        self, 
        audio_files: List[str], 
        output_dir: Path
    ) -> List[str]:
        """Convert multiple audio files using RVC"""
        output_dir.mkdir(parents=True, exist_ok=True)
        converted_files = []
        
        for i, audio_file in enumerate(audio_files):
            try:
                output_file = output_dir / f"rvc_{i:04d}.wav"
                success = await self.convert_audio(audio_file, str(output_file))
                
                if success and output_file.exists():
                    converted_files.append(str(output_file))
                    logger.info(f"RVC converted {i+1}/{len(audio_files)}: {audio_file}")
                else:
                    logger.warning(f"RVC conversion failed for: {audio_file}")
                    # Use original file as fallback
                    shutil.copy2(audio_file, output_file)
                    converted_files.append(str(output_file))
                    
            except Exception as e:
                logger.error(f"Error converting {audio_file}: {e}")
                continue
        
        return converted_files


async def apply_rvc_to_assets(
    assets: List[AudioAsset], 
    rvc_model_path: str, 
    output_dir: Path,
    device: str = "auto"
) -> List[AudioAsset]:
    """
    Apply RVC voice cloning to audio assets
    
    Args:
        assets: List of audio assets to convert
        rvc_model_path: Path or URL to RVC model
        output_dir: Directory for converted audio
        device: Device for processing (auto, cpu, cuda)
    
    Returns:
        List of converted audio assets
    """
    if not assets:
        return []
    
    try:
        # Initialize RVC voice cloner
        cloner = RVCVoiceCloner(rvc_model_path, device)
        
        # Extract audio file paths
        audio_files = [asset.path for asset in assets]
        
        # Convert audio files
        converted_files = await cloner.convert_multiple_files(audio_files, output_dir)
        
        # Create new assets with converted audio
        converted_assets = []
        for i, (original_asset, converted_file) in enumerate(zip(assets, converted_files)):
            converted_asset = AudioAsset(
                path=converted_file,
                start_time=original_asset.start_time,
                end_time=original_asset.end_time
            )
            converted_assets.append(converted_asset)
        
        logger.info(f"RVC voice cloning completed: {len(converted_assets)}/{len(assets)} files")
        return converted_assets
        
    except Exception as e:
        logger.error(f"RVC voice cloning failed: {e}")
        # Return original assets as fallback
        return assets


def is_rvc_model_valid(model_path: str) -> bool:
    """Check if RVC model path is valid"""
    if not model_path:
        return False
    
    # Check if it's a URL
    if model_path.startswith(('http://', 'https://')):
        try:
            response = requests.head(model_path, timeout=10)
            return response.status_code == 200
        except:
            return False
    
    # Check if it's a local file
    return os.path.exists(model_path) and os.path.isfile(model_path)


def get_supported_rvc_formats() -> List[str]:
    """Get list of supported RVC model formats"""
    return [
        '.pth',    # PyTorch model
        '.onnx',   # ONNX model
        '.pkl',    # Pickle model
        '.safetensors'  # SafeTensors format
    ]


class RVCModelDownloader:
    """Helper class for downloading popular RVC models"""
    
    POPULAR_MODELS = {
        "demo-voice-1": "https://example.com/rvc-models/demo-voice-1.pth",
        "demo-voice-2": "https://example.com/rvc-models/demo-voice-2.pth",
        # Add more popular models here
    }
    
    @classmethod
    async def download_model(cls, model_name: str, output_dir: Path = None) -> Optional[str]:
        """Download a popular RVC model by name"""
        if model_name not in cls.POPULAR_MODELS:
            logger.error(f"Model '{model_name}' not found in popular models")
            return None
        
        url = cls.POPULAR_MODELS[model_name]
        
        if output_dir is None:
            output_dir = Path(".models") / "rvc"
        
        try:
            cloner = RVCVoiceCloner(url)
            return await cloner._download_model(url)
        except Exception as e:
            logger.error(f"Failed to download model '{model_name}': {e}")
            return None
    
    @classmethod
    def list_popular_models(cls) -> List[str]:
        """Get list of popular model names"""
        return list(cls.POPULAR_MODELS.keys())


# Utility functions for UI integration
def validate_rvc_config(config: Dict[str, Any]) -> List[str]:
    """Validate RVC configuration and return list of errors"""
    errors = []
    
    if not config.get('enable_rvc_cloning'):
        return errors  # RVC not enabled, no validation needed
    
    model_path = config.get('rvc_model_path')
    if not model_path:
        errors.append("RVC model path is required when RVC is enabled")
    elif not is_rvc_model_valid(model_path):
        errors.append(f"RVC model path is not valid: {model_path}")
    
    return errors