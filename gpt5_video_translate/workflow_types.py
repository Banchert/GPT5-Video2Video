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
class TranslatedSegment:
    base: SpeakerSegment
    translated_text: str
    target_language: str


@dataclass
class AudioAsset:
    path: str
    start_time: float
    end_time: float 