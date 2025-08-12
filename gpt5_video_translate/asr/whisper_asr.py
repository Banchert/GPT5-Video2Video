from __future__ import annotations
from dataclasses import dataclass
from typing import List, Tuple
from faster_whisper import WhisperModel
from ..workflow_types import SpeakerSegment, WordTime, DetectedLanguage


@dataclass
class ASRResult:
    language: DetectedLanguage
    segments: List[SpeakerSegment]


def transcribe(audio_path: str, device: str = "auto", beam_size: int = 5, vad_filter: bool = True) -> ASRResult:
    # Force CPU usage to avoid CUDA errors
    if device == "auto":
        device = "cpu"
    model = WhisperModel("medium", device=device)

    segments_out: List[SpeakerSegment] = []
    language_code = ""
    language_prob = 0.0

    # Transcribe with word timestamps
    segments, info = model.transcribe(
        audio_path,
        beam_size=beam_size,
        vad_filter=vad_filter,
        language=None,
        word_timestamps=True,
    )
    language_code = info.language
    language_prob = info.language_probability or 0.0

    segment_id = 0
    for seg in segments:
        words = [WordTime(word=w.word, start=w.start or seg.start, end=w.end or seg.end) for w in (seg.words or [])]
        segments_out.append(
            SpeakerSegment(
                segment_id=segment_id,
                speaker="spk_1",
                start_time=float(seg.start),
                end_time=float(seg.end),
                language=language_code,
                text=seg.text.strip(),
                words=words,
                metadata={},
            )
        )
        segment_id += 1

    return ASRResult(language=DetectedLanguage(code=language_code, probability=language_prob), segments=segments_out) 