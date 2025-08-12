"""
Enhanced Voice Matching System
Supports gender, age, and tone matching for multiple languages
"""
import os
import json
import logging
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import librosa
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.decomposition import PCA
import pickle

logger = logging.getLogger(__name__)

class Gender(Enum):
    MALE = "male"
    FEMALE = "female"
    CHILD = "child"
    ELDERLY = "elderly"

class AgeGroup(Enum):
    CHILD = "child"  # 0-12
    TEEN = "teen"    # 13-19
    YOUNG = "young"  # 20-35
    ADULT = "adult"  # 36-55
    ELDERLY = "elderly"  # 55+

class ToneType(Enum):
    DEEP = "deep"
    MEDIUM = "medium"
    HIGH = "high"
    SOFT = "soft"
    STRONG = "strong"

@dataclass
class VoiceProfile:
    speaker_id: str
    gender: Gender
    age_group: AgeGroup
    tone_type: ToneType
    pitch_mean: float
    pitch_std: float
    energy_mean: float
    energy_std: float
    mfcc_features: np.ndarray
    voice_fingerprint: np.ndarray
    language: str
    accent: Optional[str] = None

@dataclass
class TTSVoice:
    voice_id: str
    name: str
    gender: Gender
    age_group: AgeGroup
    tone_type: ToneType
    language: str
    accent: Optional[str] = None
    quality_score: float
    pitch_range: Tuple[float, float]
    energy_range: Tuple[float, float]
    voice_characteristics: Dict

class EnhancedVoiceMatcher:
    """Enhanced voice matching system with advanced features"""
    
    def __init__(self, voice_db_path: str = "voice_database.json"):
        self.voice_db_path = voice_db_path
        self.voice_profiles = {}
        self.tts_voices = {}
        self.pca_model = None
        self.feature_dim = 128
        
        self._load_voice_database()
        self._initialize_pca()
    
    def _load_voice_database(self):
        """Load voice database from file"""
        if os.path.exists(self.voice_db_path):
            try:
                with open(self.voice_db_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.voice_profiles = data.get('profiles', {})
                    self.tts_voices = data.get('tts_voices', {})
                logger.info(f"Loaded {len(self.voice_profiles)} voice profiles and {len(self.tts_voices)} TTS voices")
            except Exception as e:
                logger.error(f"Error loading voice database: {e}")
    
    def _save_voice_database(self):
        """Save voice database to file"""
        try:
            data = {
                'profiles': self.voice_profiles,
                'tts_voices': self.tts_voices
            }
            with open(self.voice_db_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            logger.info("Voice database saved successfully")
        except Exception as e:
            logger.error(f"Error saving voice database: {e}")
    
    def _initialize_pca(self):
        """Initialize PCA model for feature reduction"""
        try:
            # Collect all voice fingerprints
            fingerprints = []
            for profile in self.voice_profiles.values():
                if 'voice_fingerprint' in profile:
                    fingerprints.append(profile['voice_fingerprint'])
            
            if len(fingerprints) > 10:
                self.pca_model = PCA(n_components=self.feature_dim)
                self.pca_model.fit(np.array(fingerprints))
                logger.info("PCA model initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing PCA: {e}")
    
    def extract_voice_features(self, audio_path: str) -> Dict:
        """Extract comprehensive voice features from audio"""
        try:
            # Load audio
            y, sr = librosa.load(audio_path, sr=22050)
            
            # Extract pitch features
            pitches, magnitudes = librosa.piptrack(y=y, sr=sr)
            pitch_values = pitches[magnitudes > 0.1]
            
            if len(pitch_values) == 0:
                pitch_values = np.array([0])
            
            # Extract energy features
            energy = librosa.feature.rms(y=y)[0]
            
            # Extract MFCC features
            mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
            mfcc_mean = np.mean(mfcc, axis=1)
            mfcc_std = np.std(mfcc, axis=1)
            
            # Extract spectral features
            spectral_centroids = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
            spectral_rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)[0]
            
            # Create voice fingerprint
            voice_fingerprint = np.concatenate([
                mfcc_mean,
                mfcc_std,
                [np.mean(spectral_centroids)],
                [np.std(spectral_centroids)],
                [np.mean(spectral_rolloff)],
                [np.std(spectral_rolloff)]
            ])
            
            # Determine gender based on pitch
            pitch_mean = np.mean(pitch_values)
            if pitch_mean < 150:
                gender = Gender.MALE
            elif pitch_mean > 200:
                gender = Gender.FEMALE
            else:
                gender = Gender.FEMALE  # Default to female for ambiguous cases
            
            # Determine age group (simplified)
            age_group = AgeGroup.ADULT  # Default
            
            # Determine tone type
            energy_mean = np.mean(energy)
            if energy_mean < 0.1:
                tone_type = ToneType.SOFT
            elif energy_mean > 0.3:
                tone_type = ToneType.STRONG
            else:
                tone_type = ToneType.MEDIUM
            
            return {
                'pitch_mean': float(pitch_mean),
                'pitch_std': float(np.std(pitch_values)),
                'energy_mean': float(np.mean(energy)),
                'energy_std': float(np.std(energy)),
                'mfcc_features': mfcc_mean.tolist(),
                'voice_fingerprint': voice_fingerprint.tolist(),
                'gender': gender.value,
                'age_group': age_group.value,
                'tone_type': tone_type.value
            }
            
        except Exception as e:
            logger.error(f"Error extracting voice features: {e}")
            return {}
    
    def create_voice_profile(self, speaker_id: str, audio_path: str, 
                           language: str, accent: Optional[str] = None) -> VoiceProfile:
        """Create voice profile from audio file"""
        features = self.extract_voice_features(audio_path)
        
        if not features:
            raise ValueError("Failed to extract voice features")
        
        profile = VoiceProfile(
            speaker_id=speaker_id,
            gender=Gender(features['gender']),
            age_group=AgeGroup(features['age_group']),
            tone_type=ToneType(features['tone_type']),
            pitch_mean=features['pitch_mean'],
            pitch_std=features['pitch_std'],
            energy_mean=features['energy_mean'],
            energy_std=features['energy_std'],
            mfcc_features=np.array(features['mfcc_features']),
            voice_fingerprint=np.array(features['voice_fingerprint']),
            language=language,
            accent=accent
        )
        
        # Save to database
        self.voice_profiles[speaker_id] = {
            'speaker_id': profile.speaker_id,
            'gender': profile.gender.value,
            'age_group': profile.age_group.value,
            'tone_type': profile.tone_type.value,
            'pitch_mean': profile.pitch_mean,
            'pitch_std': profile.pitch_std,
            'energy_mean': profile.energy_mean,
            'energy_std': profile.energy_std,
            'mfcc_features': profile.mfcc_features.tolist(),
            'voice_fingerprint': profile.voice_fingerprint.tolist(),
            'language': profile.language,
            'accent': profile.accent
        }
        
        self._save_voice_database()
        logger.info(f"Created voice profile for speaker {speaker_id}")
        
        return profile
    
    def add_tts_voice(self, voice: TTSVoice):
        """Add TTS voice to database"""
        self.tts_voices[voice.voice_id] = {
            'voice_id': voice.voice_id,
            'name': voice.name,
            'gender': voice.gender.value,
            'age_group': voice.age_group.value,
            'tone_type': voice.tone_type.value,
            'language': voice.language,
            'accent': voice.accent,
            'quality_score': voice.quality_score,
            'pitch_range': voice.pitch_range,
            'energy_range': voice.energy_range,
            'voice_characteristics': voice.voice_characteristics
        }
        
        self._save_voice_database()
        logger.info(f"Added TTS voice: {voice.name}")
    
    def find_best_voice_match(self, speaker_id: str, target_language: str) -> Optional[str]:
        """Find best TTS voice match for a speaker"""
        if speaker_id not in self.voice_profiles:
            logger.warning(f"Voice profile not found for speaker {speaker_id}")
            return None
        
        profile_data = self.voice_profiles[speaker_id]
        profile = VoiceProfile(
            speaker_id=profile_data['speaker_id'],
            gender=Gender(profile_data['gender']),
            age_group=AgeGroup(profile_data['age_group']),
            tone_type=ToneType(profile_data['tone_type']),
            pitch_mean=profile_data['pitch_mean'],
            pitch_std=profile_data['pitch_std'],
            energy_mean=profile_data['energy_mean'],
            energy_std=profile_data['energy_std'],
            mfcc_features=np.array(profile_data['mfcc_features']),
            voice_fingerprint=np.array(profile_data['voice_fingerprint']),
            language=profile_data['language'],
            accent=profile_data['accent']
        )
        
        # Filter TTS voices by language
        available_voices = [
            voice_id for voice_id, voice_data in self.tts_voices.items()
            if voice_data['language'] == target_language
        ]
        
        if not available_voices:
            logger.warning(f"No TTS voices available for language: {target_language}")
            return None
        
        # Calculate similarity scores
        scores = []
        for voice_id in available_voices:
            voice_data = self.tts_voices[voice_id]
            score = self._calculate_voice_similarity(profile, voice_data)
            scores.append((voice_id, score))
        
        # Sort by score (highest first)
        scores.sort(key=lambda x: x[1], reverse=True)
        
        best_voice_id = scores[0][0]
        best_score = scores[0][1]
        
        logger.info(f"Best voice match for {speaker_id}: {best_voice_id} (score: {best_score:.3f})")
        
        return best_voice_id if best_score > 0.5 else None
    
    def _calculate_voice_similarity(self, profile: VoiceProfile, voice_data: Dict) -> float:
        """Calculate similarity between voice profile and TTS voice"""
        # Gender match (highest weight)
        gender_match = 1.0 if Gender(voice_data['gender']) == profile.gender else 0.0
        
        # Age group match
        age_match = 1.0 if AgeGroup(voice_data['age_group']) == profile.age_group else 0.5
        
        # Tone type match
        tone_match = 1.0 if ToneType(voice_data['tone_type']) == profile.tone_type else 0.5
        
        # Pitch compatibility
        pitch_min, pitch_max = voice_data['pitch_range']
        pitch_compatibility = 1.0 if pitch_min <= profile.pitch_mean <= pitch_max else 0.0
        
        # Energy compatibility
        energy_min, energy_max = voice_data['energy_range']
        energy_compatibility = 1.0 if energy_min <= profile.energy_mean <= energy_max else 0.0
        
        # Quality score
        quality_score = voice_data['quality_score']
        
        # Calculate weighted score
        weights = {
            'gender': 0.3,
            'age': 0.2,
            'tone': 0.15,
            'pitch': 0.15,
            'energy': 0.1,
            'quality': 0.1
        }
        
        total_score = (
            gender_match * weights['gender'] +
            age_match * weights['age'] +
            tone_match * weights['tone'] +
            pitch_compatibility * weights['pitch'] +
            energy_compatibility * weights['energy'] +
            quality_score * weights['quality']
        )
        
        return total_score
    
    def get_voice_mapping(self, speakers: List[str], target_language: str) -> Dict[str, str]:
        """Get voice mapping for multiple speakers"""
        mapping = {}
        
        for speaker_id in speakers:
            best_voice = self.find_best_voice_match(speaker_id, target_language)
            if best_voice:
                mapping[speaker_id] = best_voice
            else:
                # Fallback to default voice
                default_voice = self._get_default_voice(target_language)
                mapping[speaker_id] = default_voice
        
        return mapping
    
    def _get_default_voice(self, language: str) -> str:
        """Get default voice for language"""
        # Find highest quality voice for the language
        voices = [
            (voice_id, voice_data) for voice_id, voice_data in self.tts_voices.items()
            if voice_data['language'] == language
        ]
        
        if not voices:
            # Return first available voice
            return list(self.tts_voices.keys())[0] if self.tts_voices else None
        
        # Return highest quality voice
        best_voice = max(voices, key=lambda x: x[1]['quality_score'])
        return best_voice[0]
    
    def get_voice_statistics(self) -> Dict:
        """Get voice database statistics"""
        gender_stats = {}
        age_stats = {}
        language_stats = {}
        
        for profile in self.voice_profiles.values():
            gender = profile['gender']
            age = profile['age_group']
            language = profile['language']
            
            gender_stats[gender] = gender_stats.get(gender, 0) + 1
            age_stats[age] = age_stats.get(age, 0) + 1
            language_stats[language] = language_stats.get(language, 0) + 1
        
        return {
            'total_profiles': len(self.voice_profiles),
            'total_tts_voices': len(self.tts_voices),
            'gender_distribution': gender_stats,
            'age_distribution': age_stats,
            'language_distribution': language_stats
        }

# Global voice matcher instance
voice_matcher = EnhancedVoiceMatcher()
