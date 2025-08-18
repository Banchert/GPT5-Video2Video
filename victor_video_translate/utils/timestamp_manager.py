"""
Timestamp Management System ระดับเทพ
จัดการการซิงค์เสียงแปลกับวิดีโอต้นฉบับแบบแม่นยำ
รองรับการแยกตัวละคร การปรับความเร็ว TTS และการทำงานแบบ Real-time
"""

import json
import math
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Any
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class VoiceType(Enum):
    """ประเภทเสียงสำหรับ TTS"""
    MALE_ADULT = "male_adult"
    FEMALE_ADULT = "female_adult"
    MALE_CHILD = "male_child"
    FEMALE_CHILD = "female_child"
    MALE_ELDER = "male_elder"
    FEMALE_ELDER = "female_elder"
    ROBOT = "robot"
    GHOST = "ghost"


@dataclass
class SpeakerProfile:
    """ข้อมูลตัวละครแต่ละคน"""
    speaker_id: str
    voice_type: VoiceType
    edge_tts_voice: str
    gender: str
    age_group: str
    confidence: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "speaker_id": self.speaker_id,
            "voice_type": self.voice_type.value,  # Convert enum to string
            "edge_tts_voice": self.edge_tts_voice,
            "gender": self.gender,
            "age_group": self.age_group,
            "confidence": self.confidence
        }


@dataclass
class TimestampSegment:
    """ข้อมูลแต่ละช่วงเวลาพร้อม Timestamp"""
    segment_id: str
    start_time: float
    end_time: float
    speaker_id: str
    text_original: str
    text_translated: str
    voice_type: VoiceType
    edge_tts_voice: str
    tts_speed: float = 1.0
    silence_padding: float = 0.0
    audio_path: Optional[str] = None
    confidence: float = 0.0
    
    @property
    def duration(self) -> float:
        """ความยาวของ segment"""
        return self.end_time - self.start_time
    
    @property
    def adjusted_duration(self) -> float:
        """ความยาวหลังจากปรับ TTS speed"""
        return self.duration / self.tts_speed
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "segment_id": self.segment_id,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "speaker_id": self.speaker_id,
            "text_original": self.text_original,
            "text_translated": self.text_translated,
            "voice_type": self.voice_type.value,  # Convert enum to string
            "edge_tts_voice": self.edge_tts_voice,
            "tts_speed": self.tts_speed,
            "silence_padding": self.silence_padding,
            "audio_path": self.audio_path,
            "confidence": self.confidence
        }


class TimestampManager:
    """ระบบจัดการ Timestamp ระดับเทพ"""
    
    def __init__(self, working_dir: Path):
        self.working_dir = working_dir
        self.segments: List[TimestampSegment] = []
        self.speaker_profiles: Dict[str, SpeakerProfile] = {}
        self.timeline_data: Dict[str, Any] = {}
        
    def add_segment(self, segment: TimestampSegment) -> None:
        """เพิ่ม segment ใหม่"""
        self.segments.append(segment)
        self.segments.sort(key=lambda x: x.start_time)
        
    def add_speaker_profile(self, profile: SpeakerProfile) -> None:
        """เพิ่มข้อมูลตัวละคร"""
        self.speaker_profiles[profile.speaker_id] = profile
        
    def calculate_tts_speed(self, original_duration: float, tts_duration: float) -> float:
        """คำนวณความเร็ว TTS ที่เหมาะสม"""
        if tts_duration <= 0:
            return 1.0
            
        speed = original_duration / tts_duration
        
        # จำกัดความเร็วระหว่าง 0.5 - 2.0 เท่า
        speed = max(0.5, min(2.0, speed))
        
        return round(speed, 3)
    
    def calculate_silence_padding(self, segment: TimestampSegment) -> float:
        """คำนวณความยาว silence padding ที่ต้องเพิ่ม"""
        if segment.tts_speed >= 1.0:
            return 0.0
            
        # ถ้า TTS ช้าเกินไป ให้เพิ่ม silence
        target_duration = segment.duration
        actual_duration = segment.adjusted_duration
        padding = target_duration - actual_duration
        
        return max(0.0, padding)
    
    def optimize_timeline(self) -> None:
        """ปรับแต่ง timeline ให้เหมาะสมที่สุด"""
        for i, segment in enumerate(self.segments):
            # คำนวณ silence padding
            segment.silence_padding = self.calculate_silence_padding(segment)
            
            # ปรับ start_time ของ segment ถัดไป
            if i < len(self.segments) - 1:
                next_segment = self.segments[i + 1]
                current_end = segment.start_time + segment.adjusted_duration
                
                # ถ้ามี gap ให้ปรับ start_time ของ segment ถัดไป
                if current_end < next_segment.start_time:
                    gap = next_segment.start_time - current_end
                    if gap > 0.1:  # gap มากกว่า 0.1 วินาที
                        next_segment.start_time = current_end
    
    def generate_timeline_json(self) -> Dict[str, Any]:
        """สร้าง JSON สำหรับ Frontend"""
        self.optimize_timeline()
        
        timeline_data = {
            "metadata": {
                "total_segments": len(self.segments),
                "total_duration": self.segments[-1].end_time if self.segments else 0,
                "speakers_count": len(self.speaker_profiles)
            },
            "speakers": {
                speaker_id: profile.to_dict() 
                for speaker_id, profile in self.speaker_profiles.items()
            },
            "segments": [segment.to_dict() for segment in self.segments],
            "timeline": self._generate_timeline_array()
        }
        
        return timeline_data
    
    def _generate_timeline_array(self) -> List[Dict[str, Any]]:
        """สร้าง array สำหรับแสดง timeline บน Frontend"""
        timeline = []
        current_time = 0.0
        
        for segment in self.segments:
            # เพิ่ม silence ก่อน segment ถ้าจำเป็น
            if segment.start_time > current_time:
                silence_duration = segment.start_time - current_time
                if silence_duration > 0.01:
                    timeline.append({
                        "type": "silence",
                        "start": current_time,
                        "end": segment.start_time,
                        "duration": silence_duration
                    })
            
            # เพิ่ม segment
            timeline.append({
                "type": "speech",
                "start": segment.start_time,
                "end": segment.start_time + segment.adjusted_duration,
                "duration": segment.adjusted_duration,
                "segment_id": segment.segment_id,
                "speaker_id": segment.speaker_id,
                "text_original": segment.text_original,
                "text_translated": segment.text_translated,
                "voice_type": segment.voice_type.value,
                "tts_speed": segment.tts_speed
            })
            
            current_time = segment.start_time + segment.adjusted_duration
        
        return timeline
    
    def save_timeline(self, filename: str = "timeline.json") -> Path:
        """บันทึก timeline เป็นไฟล์ JSON"""
        timeline_data = self.generate_timeline_json()
        timeline_path = self.working_dir / filename
        
        with open(timeline_path, 'w', encoding='utf-8') as f:
            json.dump(timeline_data, f, ensure_ascii=False, indent=2)
            
        logger.info(f"Saved timeline to {timeline_path}")
        return timeline_path
    
    def load_timeline(self, filename: str = "timeline.json") -> bool:
        """โหลด timeline จากไฟล์ JSON"""
        timeline_path = self.working_dir / filename
        
        if not timeline_path.exists():
            logger.warning(f"Timeline file not found: {timeline_path}")
            return False
            
        try:
            with open(timeline_path, 'r', encoding='utf-8') as f:
                timeline_data = json.load(f)
                
            # โหลดข้อมูลกลับเข้า memory
            self.timeline_data = timeline_data
            
            # โหลด speaker profiles
            for speaker_id, profile_data in timeline_data.get("speakers", {}).items():
                profile = SpeakerProfile(**profile_data)
                self.speaker_profiles[speaker_id] = profile
            
            # โหลด segments
            self.segments = []
            for segment_data in timeline_data.get("segments", []):
                segment = TimestampSegment(**segment_data)
                self.segments.append(segment)
            
            logger.info(f"Loaded timeline from {timeline_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load timeline: {e}")
            return False
    
    def get_real_time_updates(self, current_segment: int) -> Dict[str, Any]:
        """สร้างข้อมูลสำหรับ Real-time updates"""
        if current_segment >= len(self.segments):
            return {"status": "completed", "progress": 100}
            
        segment = self.segments[current_segment]
        progress = (current_segment / len(self.segments)) * 100
        
        return {
            "status": "processing",
            "progress": round(progress, 1),
            "current_segment": current_segment,
            "total_segments": len(self.segments),
            "current_text": segment.text_translated,
            "current_speaker": segment.speaker_id,
            "estimated_remaining": self._estimate_remaining_time(current_segment)
        }
    
    def _estimate_remaining_time(self, current_segment: int) -> float:
        """ประมาณเวลาที่เหลือ"""
        if current_segment >= len(self.segments):
            return 0.0
            
        remaining_segments = self.segments[current_segment:]
        total_remaining_duration = sum(seg.adjusted_duration for seg in remaining_segments)
        
        # สมมติว่าใช้เวลา 2 วินาทีต่อ segment
        processing_time_per_segment = 2.0
        total_processing_time = len(remaining_segments) * processing_time_per_segment
        
        return total_remaining_duration + total_processing_time


class VoiceMatcher:
    """ระบบจับคู่เสียงกับตัวละคร"""
    
    def __init__(self):
        self.voice_mappings = {
            VoiceType.MALE_ADULT: {
                "th": "th-TH-NiwatNeural",
                "lo": "lo-LA-Standard-A",  # tentative Lao voice; will be validated dynamically
                "en": "en-US-DavisNeural",
                "ja": "ja-JP-NanjoNeural"
            },
            VoiceType.FEMALE_ADULT: {
                "th": "th-TH-PremwadeeNeural",
                "lo": "lo-LA-Standard-A",  # tentative Lao female/standard
                "en": "en-US-JennyNeural",
                "ja": "ja-JP-NanamiNeural"
            },
            VoiceType.MALE_CHILD: {
                "th": "th-TH-NiwatNeural",  # ใช้เสียงผู้ใหญ่แต่ปรับ pitch
                "lo": "lo-LA-Standard-A",
                "en": "en-US-DavisNeural",
                "ja": "ja-JP-NanjoNeural"
            },
            VoiceType.FEMALE_CHILD: {
                "th": "th-TH-PremwadeeNeural",
                "lo": "lo-LA-Standard-A",
                "en": "en-US-JennyNeural",
                "ja": "ja-JP-NanamiNeural"
            },
            VoiceType.MALE_ELDER: {
                "th": "th-TH-NiwatNeural",
                "lo": "lo-LA-Standard-A",
                "en": "en-US-DavisNeural",
                "ja": "ja-JP-NanjoNeural"
            },
            VoiceType.FEMALE_ELDER: {
                "th": "th-TH-PremwadeeNeural",
                "lo": "lo-LA-Standard-A",
                "en": "en-US-JennyNeural",
                "ja": "ja-JP-NanamiNeural"
            }
        }
    
    def detect_voice_type(self, speaker_id: str, gender: str, age_group: str) -> VoiceType:
        """ตรวจจับประเภทเสียงจากข้อมูลตัวละคร"""
        if gender == "male":
            if age_group == "child":
                return VoiceType.MALE_CHILD
            elif age_group == "elder":
                return VoiceType.MALE_ELDER
            else:
                return VoiceType.MALE_ADULT
        else:  # female
            if age_group == "child":
                return VoiceType.FEMALE_CHILD
            elif age_group == "elder":
                return VoiceType.FEMALE_ELDER
            else:
                return VoiceType.FEMALE_ADULT
    
    def get_voice_for_language(self, voice_type: VoiceType, language: str) -> str:
        """เลือกเสียงที่เหมาะสมสำหรับภาษา"""
        language_code = language.split('-')[0] if '-' in language else language
        
        if voice_type in self.voice_mappings:
            return self.voice_mappings[voice_type].get(language_code, "en-US-JennyNeural")
        
        return "en-US-JennyNeural"  # fallback
