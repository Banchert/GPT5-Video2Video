from __future__ import annotations
from typing import Dict, List
from ..workflow_types import SpeakerSegment

# Simple heuristic mapping by language/desired target
# Edge TTS has native Lao voices available!
EDGE_TTS_VOICES_LAO = [
    ("lo-LA-ChanthavongNeural", "male"),    # Native Lao male voice
    ("lo-LA-KeomanyNeural", "female"),      # Native Lao female voice
]
EDGE_TTS_VOICES_THAI = [
    ("th-TH-NiwatNeural", "male"),
    ("th-TH-PremwadeeNeural", "female"),
]


def match_speakers_to_voices(segments: List[SpeakerSegment], target_language: str) -> Dict[str, str]:
    # TODO: use embeddings and classification (male/female/age)
    # For now, alternate male/female per distinct speaker
    distinct = []
    for s in segments:
        if s.speaker not in distinct:
            distinct.append(s.speaker)
    if target_language in ("lo", "lo-LA"):
        voices = EDGE_TTS_VOICES_LAO
    elif target_language in ("th", "th-TH"):
        voices = EDGE_TTS_VOICES_THAI
    else:
        voices = EDGE_TTS_VOICES_THAI
    mapping: Dict[str, str] = {}
    for i, spk in enumerate(distinct):
        mapping[spk] = voices[i % len(voices)][0]
    return mapping 