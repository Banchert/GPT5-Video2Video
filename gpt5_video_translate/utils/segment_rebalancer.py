from __future__ import annotations
from dataclasses import replace
from typing import List, Tuple

from ..workflow_types import SpeakerSegment, WordTime
from ..config import Config


PUNCTUATIONS = "。．.?!！？；;:,…，,、"  # broader set for multi-language


def _split_text_on_punctuation(text: str) -> List[str]:
    if not text:
        return [""]
    chunks: List[str] = []
    buf: List[str] = []
    for ch in text:
        buf.append(ch)
        if ch in PUNCTUATIONS:
            chunks.append("".join(buf).strip())
            buf = []
    if buf:
        rest = "".join(buf).strip()
        if rest:
            chunks.append(rest)
    # merge tiny tails into previous chunk to avoid 1-2 char fragments
    normalized: List[str] = []
    for part in chunks:
        if normalized and len(part) <= 2:
            normalized[-1] = (normalized[-1] + " " + part).strip()
        else:
            normalized.append(part)
    return [c for c in normalized if c]


def _approx_time_ranges_by_chars(
    text: str, start: float, end: float, pieces: List[str]
) -> List[Tuple[float, float]]:
    duration = max(0.0, end - start)
    total_chars = max(1, len(text))
    ranges: List[Tuple[float, float]] = []
    cursor = start
    acc = 0
    for i, p in enumerate(pieces):
        if i == len(pieces) - 1:
            ranges.append((cursor, end))
        else:
            acc += len(p)
            ratio = min(1.0, max(0.0, acc / total_chars))
            t = start + ratio * duration
            ranges.append((cursor, t))
            cursor = t
    return ranges


def _time_at_char_index(words: List[WordTime], text: str, char_index: int, fallback: float) -> float:
    if not words:
        return fallback
    # Find closest word boundary around the char index
    # Build a simple mapping of text to words; Whisper words already have timing
    pos = 0
    for w in words:
        w_text = w.word or ""
        start_pos = text.find(w_text, pos)
        if start_pos < 0:
            continue
        end_pos = start_pos + len(w_text)
        if start_pos <= char_index <= end_pos:
            # pick closer edge
            left_dist = char_index - start_pos
            right_dist = end_pos - char_index
            return float(w.start if left_dist <= right_dist else w.end)
        pos = end_pos
    return fallback


def _split_segment_with_words(seg: SpeakerSegment, pieces: List[str]) -> List[SpeakerSegment]:
    # Estimate time splits using word timestamps when available
    new_segments: List[SpeakerSegment] = []
    if not pieces:
        return [seg]
    if not seg.words:
        ranges = _approx_time_ranges_by_chars(seg.text, seg.start_time, seg.end_time, pieces)
    else:
        # compute split times at cumulative char indices nearest to word boundaries
        ranges: List[Tuple[float, float]] = []
        total = len(seg.text)
        cum = 0
        starts: List[float] = [seg.start_time]
        for i, p in enumerate(pieces[:-1]):
            cum += len(p)
            t = _time_at_char_index(seg.words, seg.text, cum, seg.start_time + (seg.end_time - seg.start_time) * (cum / max(1, total)))
            starts.append(t)
        starts.append(seg.end_time)
        for a, b in zip(starts[:-1], starts[1:]):
            ranges.append((a, b))

    for (st, en), txt in zip(ranges, pieces):
        new_segments.append(
            replace(
                seg,
                start_time=float(st),
                end_time=float(en),
                text=txt.strip(),
            )
        )
    return new_segments


def _maybe_split(seg: SpeakerSegment, cfg: Config) -> List[SpeakerSegment]:
    text_len = len(seg.text or "")
    duration = max(0.0, seg.end_time - seg.start_time)
    too_long = text_len > cfg.rebalancer_max_chars or duration > cfg.rebalancer_max_duration_s
    if not too_long:
        return [seg]

    pieces = _split_text_on_punctuation(seg.text)
    if len(pieces) <= 1:
        # fallback: hard split by characters roughly at target size
        target = max(cfg.rebalancer_target_chars, 1)
        pieces = [seg.text[i : i + target] for i in range(0, len(seg.text), target)]

    return _split_segment_with_words(seg, pieces)


def _can_merge(a: SpeakerSegment, b: SpeakerSegment, cfg: Config) -> bool:
    if a.speaker != b.speaker:
        return False
    gap = max(0.0, b.start_time - a.end_time)
    if gap > cfg.rebalancer_max_merge_gap_s:
        return False
    merged_len = len((a.text or "").strip()) + 1 + len((b.text or "").strip())
    merged_dur = (b.end_time - a.start_time)
    if merged_len > cfg.rebalancer_max_chars:
        return False
    if merged_dur > cfg.rebalancer_max_duration_s:
        return False
    return True


def _merge_pass(segments: List[SpeakerSegment], cfg: Config) -> List[SpeakerSegment]:
    if not segments:
        return []
    merged: List[SpeakerSegment] = []
    buf = segments[0]
    for nxt in segments[1:]:
        if _can_merge(buf, nxt, cfg):
            # merge
            buf = replace(
                buf,
                end_time=nxt.end_time,
                text=((buf.text or "").strip() + " " + (nxt.text or "").strip()).strip(),
                words=(buf.words + nxt.words),
            )
        else:
            merged.append(buf)
            buf = nxt
    merged.append(buf)
    return merged


def rebalance_segments(segments: List[SpeakerSegment], cfg: Config) -> List[SpeakerSegment]:
    if not cfg.rebalancer_enable or not segments:
        return segments

    # First, split overly long segments
    split_list: List[SpeakerSegment] = []
    for seg in segments:
        split_list.extend(_maybe_split(seg, cfg))

    # Then, merge adjacent short ones where reasonable
    merged_once = _merge_pass(split_list, cfg)

    # Optionally run a second merge pass for stability
    merged_twice = _merge_pass(merged_once, cfg)

    # Renumber segment ids to be continuous and sorted by time
    merged_twice.sort(key=lambda s: (s.start_time, s.end_time))
    out: List[SpeakerSegment] = []
    for i, s in enumerate(merged_twice):
        out.append(replace(s, segment_id=i))
    return out


