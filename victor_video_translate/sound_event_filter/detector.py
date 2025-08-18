from __future__ import annotations
import re
from typing import List, Tuple


EVENT_PATTERN = re.compile(r"\[(?P<event>[^\]]+)\]")


def detect_events(text: str) -> List[Tuple[str, Tuple[int, int]]]:
    """Return list of (event_key, (start_idx, end_idx)) matched in text.
    Examples: [applause], [laughing], [crying]
    """
    if not text:
        return []
    out = []
    for m in EVENT_PATTERN.finditer(text):
        ev = (m.group("event") or "").strip().lower()
        out.append((ev, (m.start(), m.end())))
    return out


