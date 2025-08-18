from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Dict


@dataclass
class DetectedLanguage:
    code: str
    probability: float


@dataclass
class WordTime:
    word: str
    start: float
    end: float


@dataclass
class SpeakerSegment:
    segment_id: int
    speaker: str
    start_time: float
    end_time: float
    language: str
    text: str
    words: List[WordTime] = field(default_factory=list)
    metadata: Dict[str, str] = field(default_factory=dict)


@dataclass
class BaseSegment:
    """Base segment สำหรับ compatibility กับ TTS-VICTOR"""
    segment_id: int
    start_time: float
    end_time: float
    
    @classmethod
    def from_speaker_segment(cls, speaker_segment: 'SpeakerSegment'):
        """สร้าง BaseSegment จาก SpeakerSegment"""
        return cls(
            segment_id=speaker_segment.segment_id,
            start_time=speaker_segment.start_time,
            end_time=speaker_segment.end_time
        )


@dataclass
class TranslatedSegment:
    base: SpeakerSegment
    translated_text: str
    target_language: str
    
    @property
    def text(self) -> str:
        """Compatibility property สำหรับ TTS-VICTOR"""
        return self.translated_text or self.base.text


@dataclass
class AudioAsset:
    path: str
    start_time: float
    end_time: float
    
    @property
    def duration(self) -> float:
        """คำนวณระยะเวลาของเสียง"""
        return self.end_time - self.start_time 