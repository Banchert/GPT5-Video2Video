from __future__ import annotations
from pathlib import Path
from typing import Iterable
from ..workflow_types import SpeakerSegment, TranslatedSegment


def _fmt_time(sec: float) -> str:
    if sec < 0:
        sec = 0.0
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    ms = int((sec - int(sec)) * 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def write_srt_from_segments(segments: Iterable[SpeakerSegment], out_path: Path) -> None:
    lines: list[str] = []
    for i, seg in enumerate(segments, start=1):
        start = _fmt_time(seg.start_time)
        end = _fmt_time(seg.end_time)
        txt = seg.text.strip()
        lines.append(str(i))
        lines.append(f"{start} --> {end}")
        lines.append(txt if txt else "")
        lines.append("")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def write_srt_from_translated(segments: Iterable[TranslatedSegment], out_path: Path) -> None:
    lines: list[str] = []
    for i, tseg in enumerate(segments, start=1):
        seg = tseg.base
        start = _fmt_time(seg.start_time)
        end = _fmt_time(seg.end_time)
        txt = (tseg.translated_text or "").strip()
        lines.append(str(i))
        lines.append(f"{start} --> {end}")
        lines.append(txt)
        lines.append("")
    out_path.write_text("\n".join(lines), encoding="utf-8") 