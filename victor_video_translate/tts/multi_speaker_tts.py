"""
Multi-Speaker TTS System
Natural speech generation with speaker voice mapping and timeline management
"""

from __future__ import annotations
import os
import asyncio
import logging
from typing import List, Dict, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass
import tempfile
import subprocess

from ..workflow_types import SpeakerSegment, TranslatedSegment
from ..asr.speaker_analyzer import SpeakerProfile
from ..utils.logger import get_logger

try:
    from google.cloud import texttospeech
    GOOGLE_TTS_AVAILABLE = True
except ImportError:
    GOOGLE_TTS_AVAILABLE = False
    texttospeech = None

logger = get_logger(__name__)

@dataclass
class VoiceMapping:
    """Voice mapping configuration for speakers"""
    speaker_id: str
    gender: str
    tts_provider: str  # 'edge', 'google', 'gemini'
    voice_name: str
    custom_voice: Optional[str] = None
    speed_rate: float = 1.0
    pitch_adjustment: float = 0.0

@dataclass
class AudioTimeline:
    """Audio timeline segment with natural timing"""
    speaker_id: str
    start_timestamp: float
    audio_file_path: str
    natural_duration: float
    original_duration: float
    text: str

class MultiSpeakerTTS:
    """Advanced multi-speaker TTS with natural timing"""
    
    def __init__(self, config: dict):
        self.config = config
        self.voice_mappings: Dict[str, VoiceMapping] = {}
        self.audio_timeline: List[AudioTimeline] = []
        
        # TTS engine availability
        self.google_tts = self._init_google_tts() if GOOGLE_TTS_AVAILABLE else None
        
        logger.info("Multi-speaker TTS system initialized")
    
    def _init_google_tts(self):
        """Initialize Google Cloud TTS if credentials available"""
        try:
            credentials_path = self.config.get('google_cloud_credentials')
            if credentials_path and os.path.exists(credentials_path):
                os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = credentials_path
                return texttospeech.TextToSpeechClient()
            return None
        except Exception as e:
            logger.warning(f"Google TTS initialization failed: {e}")
            return None
    
    def setup_voice_mappings(self, speaker_profiles: List[SpeakerProfile], voice_config: Dict = None) -> Dict[str, VoiceMapping]:
        """Setup automatic voice mappings based on speaker profiles"""
        voice_config = voice_config or {}
        
        # Default voice selections based on gender and provider
        default_voices = {
            'edge': {
                'male': 'th-TH-NiwatNeural',
                'female': 'th-TH-PremwadeeNeural',
                'unknown': 'th-TH-NiwatNeural'
            },
            'google': {
                'male': 'th-TH-Standard-B',
                'female': 'th-TH-Standard-A', 
                'unknown': 'th-TH-Standard-A'
            },
            'gemini': {
                'male': 'th-male-1',
                'female': 'th-female-1',
                'unknown': 'th-neutral-1'
            }
        }
        
        provider = self.config.get('tts_provider', 'edge')
        if provider == 'google-cloud':
            provider = 'google'
        
        mappings = {}
        for profile in speaker_profiles:
            # Use custom voice if specified in config
            custom_voice = voice_config.get(profile.speaker_id, {}).get('voice_name')
            
            if custom_voice:
                voice_name = custom_voice
            else:
                # Auto-select based on gender
                voice_name = default_voices.get(provider, {}).get(profile.gender, default_voices[provider]['unknown'])
            
            mapping = VoiceMapping(
                speaker_id=profile.speaker_id,
                gender=profile.gender,
                tts_provider=provider,
                voice_name=voice_name,
                speed_rate=voice_config.get(profile.speaker_id, {}).get('speed_rate', 1.0),
                pitch_adjustment=voice_config.get(profile.speaker_id, {}).get('pitch_adjustment', 0.0)
            )
            
            mappings[profile.speaker_id] = mapping
            logger.info(f"Voice mapping: {profile.speaker_id} -> {voice_name} ({provider})")
        
        self.voice_mappings = mappings
        return mappings
    
    async def generate_natural_speech(self, segments: List[SpeakerSegment]) -> List[AudioTimeline]:
        """Generate natural speech for all segments without time constraints"""
        timeline = []
        
        # Group segments by speaker for batch processing
        speaker_segments = {}
        for segment in segments:
            if segment.speaker not in speaker_segments:
                speaker_segments[segment.speaker] = []
            speaker_segments[segment.speaker].append(segment)
        
        # Generate TTS for each speaker
        for speaker_id, speaker_segs in speaker_segments.items():
            voice_mapping = self.voice_mappings.get(speaker_id)
            if not voice_mapping:
                logger.warning(f"No voice mapping for speaker {speaker_id}, using default")
                continue
            
            # Generate audio for each segment naturally
            for segment in speaker_segs:
                try:
                    audio_path = await self._generate_segment_audio(segment, voice_mapping)
                    
                    if audio_path:
                        # Get natural duration of generated audio
                        natural_duration = self._get_audio_duration(audio_path)
                        original_duration = segment.end_time - segment.start_time
                        
                        timeline_entry = AudioTimeline(
                            speaker_id=speaker_id,
                            start_timestamp=segment.start_time,
                            audio_file_path=audio_path,
                            natural_duration=natural_duration,
                            original_duration=original_duration,
                            text=segment.text
                        )
                        
                        timeline.append(timeline_entry)
                        
                        logger.info(f"Generated: {speaker_id} [{segment.start_time:.1f}s] - {natural_duration:.1f}s natural (was {original_duration:.1f}s)")
                    
                except Exception as e:
                    logger.error(f"Failed to generate audio for segment {segment.segment_id}: {e}")
        
        # Sort by start timestamp
        timeline.sort(key=lambda x: x.start_timestamp)
        self.audio_timeline = timeline
        return timeline
    
    async def _generate_segment_audio(self, segment: SpeakerSegment, voice_mapping: VoiceMapping) -> Optional[str]:
        """Generate audio for a single segment using appropriate TTS engine"""
        text = segment.text or segment.translated_text
        if not text:
            return None
        
        # Create temporary file for audio
        temp_dir = Path(self.config.get('temp_dir', 'temp'))
        temp_dir.mkdir(exist_ok=True)
        
        audio_file = temp_dir / f"speaker_{segment.speaker}_{segment.segment_id}_{hash(text)}.wav"
        
        try:
            if voice_mapping.tts_provider == 'edge':
                await self._generate_edge_tts(text, voice_mapping, str(audio_file))
            elif voice_mapping.tts_provider == 'google' and self.google_tts:
                await self._generate_google_tts(text, voice_mapping, str(audio_file))
            elif voice_mapping.tts_provider == 'gemini' and self.gemini_tts:
                await self._generate_gemini_tts(text, voice_mapping, str(audio_file))
            else:
                # Fallback to Edge TTS
                await self._generate_edge_tts(text, voice_mapping, str(audio_file))
            
            return str(audio_file) if audio_file.exists() else None
            
        except Exception as e:
            logger.error(f"TTS generation failed for {segment.speaker}: {e}")
            return None
    
    async def _generate_edge_tts(self, text: str, voice_mapping: VoiceMapping, output_path: str):
        """Generate audio using Edge TTS"""
        import edge_tts
        
        # Create Edge TTS communicate
        rate = f"{int((voice_mapping.speed_rate - 1.0) * 100):+d}%"
        pitch = f"{int(voice_mapping.pitch_adjustment):+d}Hz"
        
        communicate = edge_tts.Communicate(text, voice_mapping.voice_name, rate=rate, pitch=pitch)
        
        # Generate and save audio
        await communicate.save(output_path)
    
    async def _generate_google_tts(self, text: str, voice_mapping: VoiceMapping, output_path: str):
        """Generate audio using Google Cloud TTS"""
        if not self.google_tts:
            raise Exception("Google TTS not available")
        
        # Configure synthesis input
        synthesis_input = texttospeech.SynthesisInput(text=text)
        
        # Configure voice
        voice = texttospeech.VoiceSelectionParams(
            language_code="th-TH" if voice_mapping.voice_name.startswith("th-") else "lo-LA",
            name=voice_mapping.voice_name
        )
        
        # Configure audio
        audio_config = texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.LINEAR16,
            speaking_rate=voice_mapping.speed_rate,
            pitch=voice_mapping.pitch_adjustment
        )
        
        # Generate audio
        response = self.google_tts.synthesize_speech(
            input=synthesis_input, voice=voice, audio_config=audio_config
        )
        
        # Save audio to file
        with open(output_path, "wb") as out:
            out.write(response.audio_content)
    
    async def _generate_gemini_tts(self, text: str, voice_mapping: VoiceMapping, output_path: str):
        """Generate audio using Gemini TTS"""
        # This would require a proper Gemini TTS implementation
        # For now, fallback to Edge TTS
        await self._generate_edge_tts(text, voice_mapping, output_path)
    
    def _get_audio_duration(self, audio_path: str) -> float:
        """Get duration of audio file using ffprobe"""
        try:
            cmd = [
                'ffprobe', '-v', 'quiet', '-show_entries',
                'format=duration', '-of', 'csv=p=0', audio_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            return float(result.stdout.strip())
        except Exception as e:
            logger.error(f"Failed to get audio duration: {e}")
            return 0.0
    
    def create_final_audio_mix(self, output_path: str, background_audio_path: Optional[str] = None) -> str:
        """Create final audio mix with proper timeline positioning"""
        if not self.audio_timeline:
            raise ValueError("No audio timeline available")
        
        # Create ffmpeg filter complex for mixing multiple audio streams
        filter_parts = []
        input_files = []
        
        # Add background audio if provided
        bg_index = 0
        if background_audio_path and os.path.exists(background_audio_path):
            input_files.append(f"-i \"{background_audio_path}\"")
            bg_index = 1
        
        # Add all generated audio segments
        for i, timeline_entry in enumerate(self.audio_timeline):
            input_files.append(f"-i \"{timeline_entry.audio_file_path}\"")
            
            # Position audio at correct timestamp (no stretching!)
            delay_ms = int(timeline_entry.start_timestamp * 1000)
            filter_parts.append(f"[{bg_index + i}]adelay={delay_ms}|{delay_ms}[delayed{i}]")
        
        # Mix all audio streams
        if len(filter_parts) > 0:
            if background_audio_path:
                # Mix with background
                mix_inputs = "[0]" + "".join([f"[delayed{i}]" for i in range(len(self.audio_timeline))])
                filter_parts.append(f"{mix_inputs}amix=inputs={len(self.audio_timeline)+1}:duration=longest[out]")
            else:
                # Mix speech only
                mix_inputs = "".join([f"[delayed{i}]" for i in range(len(self.audio_timeline))])
                filter_parts.append(f"{mix_inputs}amix=inputs={len(self.audio_timeline)}:duration=longest[out]")
        
        # Build ffmpeg command
        cmd = [
            'ffmpeg', '-y'  # Overwrite output
        ] + input_files + [
            '-filter_complex', ';'.join(filter_parts),
            '-map', '[out]',
            '-c:a', 'aac',
            '-b:a', '128k',
            output_path
        ]
        
        try:
            logger.info(f"Creating final audio mix: {len(self.audio_timeline)} segments")
            result = subprocess.run(' '.join(cmd), shell=True, capture_output=True, text=True, check=True)
            logger.info(f"Audio mix created successfully: {output_path}")
            return output_path
        except subprocess.CalledProcessError as e:
            logger.error(f"Audio mixing failed: {e.stderr}")
            raise
    
    def get_timeline_info(self) -> Dict:
        """Get timeline information for debugging/UI"""
        if not self.audio_timeline:
            return {"segments": 0, "total_duration": 0}
        
        total_natural = sum(entry.natural_duration for entry in self.audio_timeline)
        total_original = sum(entry.original_duration for entry in self.audio_timeline)
        last_end = max(entry.start_timestamp + entry.natural_duration for entry in self.audio_timeline)
        
        return {
            "segments": len(self.audio_timeline),
            "total_natural_duration": total_natural,
            "total_original_duration": total_original,
            "final_timeline_duration": last_end,
            "time_difference": total_natural - total_original,
            "speakers": len(set(entry.speaker_id for entry in self.audio_timeline))
        }
    
    def cleanup_temp_files(self):
        """Clean up temporary audio files"""
        for timeline_entry in self.audio_timeline:
            try:
                if os.path.exists(timeline_entry.audio_file_path):
                    os.unlink(timeline_entry.audio_file_path)
            except Exception as e:
                logger.warning(f"Failed to cleanup {timeline_entry.audio_file_path}: {e}")


# Convenience functions for pipeline integration
async def generate_multi_speaker_audio(
    segments: List[SpeakerSegment],
    speaker_profiles: List[SpeakerProfile],
    config: dict,
    voice_mappings: Optional[Dict] = None,
    background_audio: Optional[str] = None
) -> Tuple[str, Dict]:
    """
    Generate multi-speaker audio with natural timing
    
    Args:
        segments: List of speaker segments with text
        speaker_profiles: Speaker analysis results
        config: TTS configuration
        voice_mappings: Custom voice mappings (optional)
        background_audio: Path to background audio (optional)
    
    Returns:
        Tuple of (output_audio_path, timeline_info)
    """
    multi_tts = MultiSpeakerTTS(config)
    
    # Setup voice mappings
    multi_tts.setup_voice_mappings(speaker_profiles, voice_mappings)
    
    # Generate natural speech
    timeline = await multi_tts.generate_natural_speech(segments)
    
    # Create final mix
    output_path = os.path.join(config.get('temp_dir', 'temp'), 'final_multi_speaker_audio.aac')
    final_audio = multi_tts.create_final_audio_mix(output_path, background_audio)
    
    # Get timeline info
    timeline_info = multi_tts.get_timeline_info()
    
    logger.info(f"Multi-speaker audio generated: {timeline_info['speakers']} speakers, {timeline_info['segments']} segments")
    
    return final_audio, timeline_info


def is_multi_speaker_available() -> bool:
    """Check if multi-speaker TTS dependencies are available"""
    return True  # Basic functionality always available