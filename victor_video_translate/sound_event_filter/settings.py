from __future__ import annotations
from dataclasses import dataclass


@dataclass
class SoundFilterSettings:
    enabled: bool = True
    mode: str = "text"  # text | onomatopoeia | sfx
    target_language: str = "th"  # th | lo | en


