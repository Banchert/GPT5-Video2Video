from __future__ import annotations
from dataclasses import dataclass
from typing import List
import numpy as np
from ..workflow_types import SpeakerSegment

@dataclass
class SpeakerProfile:
    speaker_id: str
    embedding: np.ndarray


def diarize_and_embed(audio_path: str) -> List[SpeakerSegment]:
    # TODO: integrate pyannote.audio pipeline for diarization + embeddings
    # Stub: return empty to fall back to ASR segments
    return []


def infer_speaker_profiles(segments: List[SpeakerSegment]) -> List[SpeakerProfile]:
    # TODO: compute embeddings per speaker (ECAPA-TDNN/pyannote) and average
    # Stub: random vectors per distinct speaker label
    profiles: List[SpeakerProfile] = []
    seen = {}
    for s in segments:
        if s.speaker not in seen:
            seen[s.speaker] = True
            profiles.append(SpeakerProfile(speaker_id=s.speaker, embedding=np.random.rand(256)))
    return profiles 