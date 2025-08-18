from __future__ import annotations
from typing import Dict
from .settings import SoundFilterSettings
from .detector import detect_events


DEFAULT_MAPPING_TH: Dict[str, Dict[str, str]] = {
    "laugh": {"text": "(หัวเราะ)", "ono": "555", "sfx": "<sound:laugh>"},
    "applause": {"text": "(ปรบมือ)", "ono": "แปะ แปะ แปะ", "sfx": "<sound:applause>"},
    "cry": {"text": "(ร้องไห้)", "ono": "ฮือ ฮือ", "sfx": "<sound:cry>"},
    "cheer": {"text": "(โห่ร้อง)", "ono": "เย้ เย้ เย้", "sfx": "<sound:cheer>"},
}

DEFAULT_MAPPING_LO: Dict[str, Dict[str, str]] = {
    "laugh": {"text": "(ຫົວເຮາະ)", "ono": "555", "sfx": "<sound:laugh>"},
    "applause": {"text": "(ປົບມື)", "ono": "ປະ໋ະ ປະ໋ະ ປະ໋ະ", "sfx": "<sound:applause>"},
    "cry": {"text": "(ຮ້ອງໄຫ້)", "ono": "ຮື້ອ ຮື້ອ", "sfx": "<sound:cry>"},
    "cheer": {"text": "(ໂຫ່ຮ້ອງ)", "ono": "ເຢ້ ເຢ້ ເຢ້", "sfx": "<sound:cheer>"},
}


def _normalize_event_key(ev: str) -> str:
    ev = (ev or "").lower()
    if "laugh" in ev or "haha" in ev or "laughing" in ev:
        return "laugh"
    if "applause" in ev or "clap" in ev or "clapping" in ev:
        return "applause"
    if "cry" in ev or "sob" in ev or "crying" in ev:
        return "cry"
    if "cheer" in ev or "crowd" in ev:
        return "cheer"
    return ev


def apply_sound_event_filter(text: str, settings: SoundFilterSettings) -> str:
    if not settings.enabled:
        return text
    mode = settings.mode.strip().lower() if settings.mode else "text"
    target = (settings.target_language or "th").lower()
    mapping = DEFAULT_MAPPING_LO if target.startswith("lo") else DEFAULT_MAPPING_TH

    events = detect_events(text)
    if not events:
        return text

    out = text
    # replace from right to left to preserve indices
    for ev, (start, end) in reversed(events):
        key = _normalize_event_key(ev)
        rep_map = mapping.get(key)
        if not rep_map:
            continue
        repl = rep_map["text"] if mode == "text" else rep_map["ono"] if mode == "onomatopoeia" else rep_map["sfx"]
        out = out[:start] + repl + out[end:]

    return out


