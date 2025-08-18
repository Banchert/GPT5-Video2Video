"""
Google Cloud Text-to-Speech Integration
Provides high-quality neural voices for Online Mode
"""

from __future__ import annotations
import os
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import asyncio
import tempfile
import io
import wave
import logging

try:
    from google.cloud import texttospeech
    from google.oauth2 import service_account
    GOOGLE_CLOUD_AVAILABLE = True
except ImportError:
    GOOGLE_CLOUD_AVAILABLE = False
    texttospeech = None
    service_account = None

from ..workflow_types import TranslatedSegment, AudioAsset
from ..utils.logger import get_logger

logger = get_logger(__name__)

class GoogleCloudTTS:
    """Google Cloud Text-to-Speech service wrapper"""
    
    def __init__(self, credentials_path: Optional[str] = None, api_key: Optional[str] = None):
        if not GOOGLE_CLOUD_AVAILABLE:
            raise ImportError("Google Cloud Text-to-Speech is not installed. Install with: pip install google-cloud-texttospeech")
        
        self.client = None
        self._initialize_client(credentials_path, api_key)
        self.available_voices: Dict[str, List[Dict]] = {}
    
    def _initialize_client(self, credentials_path: Optional[str], api_key: Optional[str]):
        """Initialize Google Cloud TTS client"""
        try:
            if credentials_path and os.path.exists(credentials_path):
                # Use service account credentials
                credentials = service_account.Credentials.from_service_account_file(credentials_path)
                self.client = texttospeech.TextToSpeechClient(credentials=credentials)
                logger.info("Google Cloud TTS initialized with service account")
            elif api_key:
                # Use API key (if supported)
                os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = api_key
                self.client = texttospeech.TextToSpeechClient()
                logger.info("Google Cloud TTS initialized with API key")
            else:
                # Try default credentials
                self.client = texttospeech.TextToSpeechClient()
                logger.info("Google Cloud TTS initialized with default credentials")
                
        except Exception as e:
            logger.error(f"Failed to initialize Google Cloud TTS: {e}")
            raise
    
    def get_available_voices(self, language_code: str = None) -> List[Dict]:
        """Get list of available voices for a language"""
        if not self.client:
            return []
        
        cache_key = language_code or "all"
        if cache_key in self.available_voices:
            return self.available_voices[cache_key]
        
        try:
            # Fetch voices from Google Cloud
            request = texttospeech.ListVoicesRequest()
            if language_code:
                request.language_code = language_code
                
            response = self.client.list_voices(request=request)
            
            voices = []
            for voice in response.voices:
                voice_info = {
                    'name': voice.name,
                    'language_codes': list(voice.language_codes),
                    'gender': voice.ssml_gender.name,
                    'natural_sample_rate_hertz': voice.natural_sample_rate_hertz
                }
                voices.append(voice_info)
            
            self.available_voices[cache_key] = voices
            logger.info(f"Found {len(voices)} voices for language: {language_code or 'all'}")
            return voices
            
        except Exception as e:
            logger.error(f"Failed to get available voices: {e}")
            return []
    
    def select_best_voice(self, language_code: str, gender: str = 'FEMALE') -> Optional[str]:
        """Auto-select the best voice for a language and gender"""
        voices = self.get_available_voices(language_code)
        if not voices:
            return None
        
        # Filter by gender preference
        preferred_voices = [v for v in voices if v['gender'] == gender.upper()]
        if not preferred_voices:
            preferred_voices = voices
        
        # Prefer Wavenet/Neural voices over Standard
        neural_voices = [v for v in preferred_voices if 'Wavenet' in v['name'] or 'Neural' in v['name']]
        if neural_voices:
            return neural_voices[0]['name']
        
        # Fallback to any available voice
        return preferred_voices[0]['name'] if preferred_voices else None
    
    async def synthesize_text(
        self, 
        text: str, 
        voice_name: str, 
        language_code: str,
        output_path: str,
        speaking_rate: float = 1.0,
        pitch: float = 0.0
    ) -> bool:
        """Synthesize text to speech and save to file"""
        if not self.client or not text.strip():
            return False
        
        try:
            # Configure synthesis input
            synthesis_input = texttospeech.SynthesisInput(text=text)
            
            # Configure voice
            voice = texttospeech.VoiceSelectionParams(
                language_code=language_code,
                name=voice_name
            )
            
            # Configure audio
            audio_config = texttospeech.AudioConfig(
                audio_encoding=texttospeech.AudioEncoding.LINEAR16,
                speaking_rate=speaking_rate,
                pitch=pitch,
                sample_rate_hertz=16000  # Match our standard sample rate
            )
            
            # Synthesize speech
            request = texttospeech.SynthesizeSpeechRequest(
                input=synthesis_input,
                voice=voice,
                audio_config=audio_config
            )
            
            response = self.client.synthesize_speech(request=request)
            
            # Save audio to file
            with open(output_path, 'wb') as audio_file:
                audio_file.write(response.audio_content)
            
            logger.info(f"Synthesized text to {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to synthesize text: {e}")
            return False
    
    async def synthesize_segments(
        self,
        segments: List[TranslatedSegment],
        target_language: str,
        output_dir: Path,
        voice_name: Optional[str] = None,
        speaker_profiles: Optional[Dict] = None,
        on_segment: Optional[callable] = None
    ) -> List[AudioAsset]:
        """Synthesize multiple segments using Google Cloud TTS"""
        if not self.client:
            logger.error("Google Cloud TTS client not initialized")
            return []
        
        output_dir.mkdir(parents=True, exist_ok=True)
        assets = []
        
        # Auto-select voice if not provided
        language_code = self._get_language_code(target_language)
        if not voice_name:
            voice_name = self.select_best_voice(language_code)
            if not voice_name:
                logger.error(f"No suitable voice found for language: {language_code}")
                return []
        
        logger.info(f"Using Google Cloud TTS voice: {voice_name}")
        
        # Process segments
        for i, segment in enumerate(segments):
            if not segment.translated_text or not segment.translated_text.strip():
                continue
            
            try:
                output_file = output_dir / f"gcloud_tts_{segment.base.segment_id:04d}.wav"
                
                # Calculate speaking rate based on segment duration and text length
                duration = segment.base.end_time - segment.base.start_time
                text_length = len(segment.translated_text)
                base_rate = text_length / max(duration * 3, 1)  # Rough estimate: 3 chars per second
                speaking_rate = max(0.25, min(4.0, base_rate))  # Clamp between 0.25x and 4.0x
                
                # Synthesize
                success = await self.synthesize_text(
                    text=segment.translated_text,
                    voice_name=voice_name,
                    language_code=language_code,
                    output_path=str(output_file),
                    speaking_rate=speaking_rate
                )
                
                if success and output_file.exists():
                    # Create audio asset
                    asset = AudioAsset(
                        path=str(output_file),
                        start_time=segment.base.start_time,
                        end_time=segment.base.end_time
                    )
                    assets.append(asset)
                    
                    # Callback for progress reporting
                    if on_segment:
                        on_segment(segment, str(output_file), duration, duration, 1.0)
                    
                    logger.info(f"Synthesized segment {i+1}/{len(segments)}")
                else:
                    logger.warning(f"Failed to synthesize segment {i+1}")
                
            except Exception as e:
                logger.error(f"Error processing segment {i+1}: {e}")
                continue
        
        logger.info(f"Google Cloud TTS completed: {len(assets)}/{len(segments)} segments")
        return assets
    
    def _get_language_code(self, target_language: str) -> str:
        """Convert target language to Google Cloud language code"""
        language_map = {
            'th': 'th-TH',
            'thai': 'th-TH',
            'lo': 'lo-LA', 
            'lao': 'lo-LA',
            'en': 'en-US',
            'english': 'en-US',
            'ja': 'ja-JP',
            'japanese': 'ja-JP',
            'ko': 'ko-KR',
            'korean': 'ko-KR',
            'zh': 'zh-CN',
            'chinese': 'zh-CN',
            'vi': 'vi-VN',
            'vietnamese': 'vi-VN'
        }
        return language_map.get(target_language.lower(), 'th-TH')


# Async wrapper for backward compatibility
async def synthesize_segments_google_cloud(
    segments: List[TranslatedSegment],
    target_language: str,
    output_dir: Path,
    credentials_path: Optional[str] = None,
    voice_name: Optional[str] = None,
    speaker_profiles: Optional[Dict] = None,
    on_segment: Optional[callable] = None
) -> List[AudioAsset]:
    """
    Synthesize segments using Google Cloud TTS
    
    Args:
        segments: List of translated segments
        target_language: Target language code
        output_dir: Output directory for audio files
        credentials_path: Path to Google Cloud credentials JSON
        voice_name: Specific voice name to use (optional)
        speaker_profiles: Speaker profiles for voice selection (optional)
        on_segment: Progress callback (optional)
    
    Returns:
        List of audio assets
    """
    try:
        tts = GoogleCloudTTS(credentials_path=credentials_path)
        return await tts.synthesize_segments(
            segments=segments,
            target_language=target_language,
            output_dir=output_dir,
            voice_name=voice_name,
            speaker_profiles=speaker_profiles,
            on_segment=on_segment
        )
    except Exception as e:
        logger.error(f"Google Cloud TTS synthesis failed: {e}")
        return []


def is_google_cloud_tts_available() -> bool:
    """Check if Google Cloud TTS is available"""
    return GOOGLE_CLOUD_AVAILABLE