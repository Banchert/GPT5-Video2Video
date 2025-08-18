"""
Advanced Speaker Analysis System
Speaker Diarization + Gender Detection + Voice Characteristics
"""

from __future__ import annotations
import os
import numpy as np
import librosa
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from pathlib import Path
import logging

try:
    import torch
    import torchaudio
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    torch = None
    torchaudio = None

try:
    from pyannote.audio import Pipeline
    from pyannote.audio.core.io import AudioFile
    PYANNOTE_AVAILABLE = True
except ImportError:
    PYANNOTE_AVAILABLE = False
    Pipeline = None
    AudioFile = None

from ..workflow_types import SpeakerSegment
from ..utils.logger import get_logger

logger = get_logger(__name__)

@dataclass
class SpeakerProfile:
    """Speaker profile with voice characteristics"""
    speaker_id: str
    gender: str  # 'male', 'female', 'unknown'
    confidence: float
    avg_pitch: float
    avg_energy: float
    duration: float
    segments_count: int
    
    # Voice mapping for TTS
    tts_voice_male: str = "th-TH-NiwatNeural"  # Default male voice
    tts_voice_female: str = "th-TH-PremwadeeNeural"  # Default female voice
    custom_voice: Optional[str] = None
    
    @property
    def recommended_tts_voice(self) -> str:
        """Get recommended TTS voice based on gender"""
        if self.custom_voice:
            return self.custom_voice
        return self.tts_voice_female if self.gender == 'female' else self.tts_voice_male

class SpeakerAnalyzer:
    """Advanced speaker analysis with diarization and gender detection"""
    
    def __init__(self, use_pyannote: bool = True, huggingface_token: Optional[str] = None):
        self.use_pyannote = use_pyannote and PYANNOTE_AVAILABLE
        self.huggingface_token = huggingface_token
        self.diarization_pipeline = None
        
        if self.use_pyannote:
            self._initialize_pyannote()
    
    def _initialize_pyannote(self):
        """Initialize pyannote.audio pipeline"""
        try:
            if self.huggingface_token:
                # Use token for private models
                self.diarization_pipeline = Pipeline.from_pretrained(
                    "pyannote/speaker-diarization-3.1",
                    use_auth_token=self.huggingface_token
                )
            else:
                # Try without token (for public models)
                self.diarization_pipeline = Pipeline.from_pretrained(
                    "pyannote/speaker-diarization-3.1"
                )
            
            # Use GPU if available
            if TORCH_AVAILABLE and torch.cuda.is_available():
                self.diarization_pipeline = self.diarization_pipeline.to(torch.device("cuda"))
                logger.info("Using GPU for speaker diarization")
            else:
                logger.info("Using CPU for speaker diarization")
                
            logger.info("Pyannote speaker diarization initialized")
            
        except Exception as e:
            logger.warning(f"Failed to initialize pyannote.audio: {e}")
            logger.info("Falling back to basic speaker analysis")
            self.use_pyannote = False
            self.diarization_pipeline = None
    
    def detect_gender_from_pitch(self, audio_path: str, start_time: float, end_time: float) -> Tuple[str, float]:
        """Detect gender based on pitch analysis"""
        try:
            # Load audio segment
            y, sr = librosa.load(audio_path, offset=start_time, duration=end_time-start_time, sr=None)
            
            # Extract pitch using librosa
            pitches, magnitudes = librosa.piptrack(y=y, sr=sr, threshold=0.1)
            
            # Get fundamental frequencies
            f0_values = []
            for t in range(pitches.shape[1]):
                index = magnitudes[:, t].argmax()
                pitch = pitches[index, t]
                if pitch > 0:
                    f0_values.append(pitch)
            
            if not f0_values:
                return 'unknown', 0.5
            
            # Calculate average pitch
            avg_pitch = np.mean(f0_values)
            
            # Gender classification based on pitch
            # Typical ranges: Male 85-180Hz, Female 165-265Hz
            if avg_pitch < 140:
                gender = 'male'
                confidence = min(0.9, (140 - avg_pitch) / 60 + 0.5)
            elif avg_pitch > 180:
                gender = 'female' 
                confidence = min(0.9, (avg_pitch - 180) / 85 + 0.5)
            else:
                # Overlap region - less confident
                if avg_pitch < 160:
                    gender = 'male'
                    confidence = 0.6
                else:
                    gender = 'female'
                    confidence = 0.6
            
            return gender, confidence
            
        except Exception as e:
            logger.error(f"Gender detection failed: {e}")
            return 'unknown', 0.5
    
    def analyze_voice_characteristics(self, audio_path: str, start_time: float, end_time: float) -> Dict:
        """Analyze voice characteristics for a segment"""
        try:
            # Load audio segment
            y, sr = librosa.load(audio_path, offset=start_time, duration=end_time-start_time, sr=None)
            
            # Extract features
            features = {}
            
            # Pitch analysis
            pitches, magnitudes = librosa.piptrack(y=y, sr=sr, threshold=0.1)
            f0_values = [pitches[magnitudes[:, t].argmax(), t] for t in range(pitches.shape[1]) if pitches[magnitudes[:, t].argmax(), t] > 0]
            
            if f0_values:
                features['avg_pitch'] = float(np.mean(f0_values))
                features['pitch_std'] = float(np.std(f0_values))
                features['pitch_min'] = float(np.min(f0_values))
                features['pitch_max'] = float(np.max(f0_values))
            else:
                features.update({'avg_pitch': 0, 'pitch_std': 0, 'pitch_min': 0, 'pitch_max': 0})
            
            # Energy analysis
            features['avg_energy'] = float(np.mean(librosa.feature.rms(y=y)))
            features['energy_std'] = float(np.std(librosa.feature.rms(y=y)))
            
            # Spectral features
            spectral_centroids = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
            features['spectral_centroid'] = float(np.mean(spectral_centroids))
            
            # Zero crossing rate (vocal quality indicator)
            zcr = librosa.feature.zero_crossing_rate(y)[0]
            features['zero_crossing_rate'] = float(np.mean(zcr))
            
            return features
            
        except Exception as e:
            logger.error(f"Voice analysis failed: {e}")
            return {'avg_pitch': 0, 'avg_energy': 0}
    
    def diarize_with_pyannote(self, audio_path: str) -> List[Dict]:
        """Perform speaker diarization using pyannote.audio"""
        if not self.use_pyannote or not self.diarization_pipeline:
            return []
        
        try:
            # Run diarization
            diarization = self.diarization_pipeline(audio_path)
            
            # Convert to our format
            segments = []
            for turn, _, speaker in diarization.itertracks(yield_label=True):
                segments.append({
                    'speaker': speaker,
                    'start_time': turn.start,
                    'end_time': turn.end,
                    'duration': turn.end - turn.start
                })
            
            logger.info(f"Pyannote diarization found {len(segments)} speaker segments")
            return segments
            
        except Exception as e:
            logger.error(f"Pyannote diarization failed: {e}")
            return []
    
    def fallback_speaker_assignment(self, segments: List[SpeakerSegment]) -> List[SpeakerSegment]:
        """Simple fallback speaker assignment based on timing"""
        # Group segments by potential speakers using timing and silence gaps
        current_speaker = "spk1"
        speaker_segments = []
        last_end_time = 0
        
        for segment in segments:
            # If there's a significant gap (>2s), might be a new speaker
            if segment.start_time - last_end_time > 2.0 and len(speaker_segments) > 0:
                # Alternate between speakers for simplicity
                current_speaker = "spk2" if current_speaker == "spk1" else "spk1"
            
            # Update segment with speaker
            segment.speaker = current_speaker
            speaker_segments.append(segment)
            last_end_time = segment.end_time
        
        return speaker_segments
    
    def analyze_speakers(self, audio_path: str, segments: List[SpeakerSegment]) -> Tuple[List[SpeakerSegment], List[SpeakerProfile]]:
        """Main method: perform complete speaker analysis"""
        logger.info(f"Starting speaker analysis for {len(segments)} segments")
        
        # Step 1: Speaker Diarization
        if self.use_pyannote:
            diarization_segments = self.diarize_with_pyannote(audio_path)
            if diarization_segments:
                # Map ASR segments to speaker segments
                segments = self._map_asr_to_diarization(segments, diarization_segments)
            else:
                # Fallback to simple assignment
                segments = self.fallback_speaker_assignment(segments)
        else:
            # Fallback to simple assignment
            segments = self.fallback_speaker_assignment(segments)
        
        # Step 2: Analyze each speaker
        speaker_data = {}
        for segment in segments:
            speaker_id = segment.speaker
            if speaker_id not in speaker_data:
                speaker_data[speaker_id] = {
                    'segments': [],
                    'total_duration': 0,
                    'voice_features': []
                }
            
            speaker_data[speaker_id]['segments'].append(segment)
            speaker_data[speaker_id]['total_duration'] += segment.end_time - segment.start_time
            
            # Analyze voice characteristics for this segment
            features = self.analyze_voice_characteristics(audio_path, segment.start_time, segment.end_time)
            speaker_data[speaker_id]['voice_features'].append(features)
        
        # Step 3: Create speaker profiles
        speaker_profiles = []
        for speaker_id, data in speaker_data.items():
            if not data['voice_features']:
                continue
            
            # Average voice features
            avg_features = {}
            feature_keys = data['voice_features'][0].keys()
            for key in feature_keys:
                values = [f[key] for f in data['voice_features'] if key in f]
                avg_features[key] = np.mean(values) if values else 0
            
            # Gender detection based on pitch
            gender, confidence = 'unknown', 0.5
            if avg_features.get('avg_pitch', 0) > 0:
                avg_pitch = avg_features['avg_pitch']
                if avg_pitch < 140:
                    gender, confidence = 'male', min(0.9, (140 - avg_pitch) / 60 + 0.5)
                elif avg_pitch > 180:
                    gender, confidence = 'female', min(0.9, (avg_pitch - 180) / 85 + 0.5)
                else:
                    gender = 'male' if avg_pitch < 160 else 'female'
                    confidence = 0.6
            
            # Create speaker profile
            profile = SpeakerProfile(
                speaker_id=speaker_id,
                gender=gender,
                confidence=confidence,
                avg_pitch=avg_features.get('avg_pitch', 0),
                avg_energy=avg_features.get('avg_energy', 0),
                duration=data['total_duration'],
                segments_count=len(data['segments'])
            )
            
            speaker_profiles.append(profile)
            logger.info(f"Speaker {speaker_id}: {gender} (confidence: {confidence:.2f}, pitch: {profile.avg_pitch:.1f}Hz)")
        
        return segments, speaker_profiles
    
    def _map_asr_to_diarization(self, asr_segments: List[SpeakerSegment], diarization_segments: List[Dict]) -> List[SpeakerSegment]:
        """Map ASR segments to diarization results"""
        for asr_seg in asr_segments:
            # Find the diarization segment with most overlap
            best_overlap = 0
            best_speaker = "spk1"
            
            asr_start, asr_end = asr_seg.start_time, asr_seg.end_time
            
            for diar_seg in diarization_segments:
                diar_start, diar_end = diar_seg['start_time'], diar_seg['end_time']
                
                # Calculate overlap
                overlap_start = max(asr_start, diar_start)
                overlap_end = min(asr_end, diar_end)
                overlap_duration = max(0, overlap_end - overlap_start)
                
                if overlap_duration > best_overlap:
                    best_overlap = overlap_duration
                    best_speaker = diar_seg['speaker']
            
            # Assign speaker
            asr_seg.speaker = best_speaker
        
        return asr_segments


# Convenience function for pipeline integration
def analyze_speakers_from_audio(
    audio_path: str, 
    asr_segments: List[SpeakerSegment],
    huggingface_token: Optional[str] = None
) -> Tuple[List[SpeakerSegment], List[SpeakerProfile]]:
    """
    Analyze speakers from audio file and ASR segments
    
    Args:
        audio_path: Path to audio file
        asr_segments: List of ASR segments
        huggingface_token: HuggingFace token for pyannote models
    
    Returns:
        Tuple of (updated_segments_with_speakers, speaker_profiles)
    """
    analyzer = SpeakerAnalyzer(use_pyannote=True, huggingface_token=huggingface_token)
    return analyzer.analyze_speakers(audio_path, asr_segments)


def is_speaker_analysis_available() -> bool:
    """Check if speaker analysis dependencies are available"""
    return TORCH_AVAILABLE and PYANNOTE_AVAILABLE