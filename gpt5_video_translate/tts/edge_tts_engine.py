from __future__ import annotations
import asyncio
from pathlib import Path
import uuid
import edge_tts
from typing import Callable, Optional, List, Tuple
from ..workflow_types import TranslatedSegment, AudioAsset
from ..utils.ffmpeg import time_stretch
from ..voice.voice_type import VoiceType
from ..utils.audio_effects import apply_effect
import re

SegmentCallback = Optional[Callable[[TranslatedSegment, str, float, float, float], None]]
# callback args: (segment, raw_wav_path, raw_duration, target_duration, atempo_factor)


def _detect_language_segments(text: str) -> List[Tuple[str, str]]:
    """Detect language segments in mixed-language text.
    Returns list of (text_segment, detected_language_code).
    """
    if not text:
        return [("", "en")]
    
    # Language detection patterns
    patterns = {
        # Lao script
        "lo": r"[\u0E80-\u0EFF]+",
        # Thai script  
        "th": r"[\u0E00-\u0E7F]+",
        # Chinese characters
        "zh": r"[\u4E00-\u9FFF]+",
        # Japanese (Hiragana, Katakana, Kanji)
        "ja": r"[\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FFF]+",
        # Korean Hangul
        "ko": r"[\uAC00-\uD7AF]+",
        # Vietnamese (with diacritics)
        "vi": r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]+",
    }
    
    segments = []
    current_pos = 0
    
    # Find all language matches
    matches = []
    for lang_code, pattern in patterns.items():
        for match in re.finditer(pattern, text):
            matches.append((match.start(), match.end(), lang_code, match.group()))
    
    # Sort by position
    matches.sort(key=lambda x: x[0])
    
    # Build segments
    for start, end, lang_code, matched_text in matches:
        # Add non-matching text before this match as English/default
        if start > current_pos:
            non_match = text[current_pos:start].strip()
            if non_match:
                segments.append((non_match, "en"))
        
        # Add the matched text
        segments.append((matched_text, lang_code))
        current_pos = end
    
    # Add remaining text as English/default
    if current_pos < len(text):
        remaining = text[current_pos:].strip()
        if remaining:
            segments.append((remaining, "en"))
    
    # If no segments found, treat as English
    if not segments:
        segments.append((text, "en"))
    
    return segments


async def _synthesize_mixed_language_text(
    text: str, 
    default_voice: str, 
    out_path: str,
    voice_mappings: dict = None,
    character_context: str = None
) -> None:
    """Synthesize text that may contain multiple languages using appropriate voices."""
    if not voice_mappings:
        voice_mappings = {
            "lo": "lo-LA-PhetNeural",  # Lao (neural)
            "th": "th-TH-NiwatNeural",  # Thai
            "zh": "zh-CN-XiaoxiaoNeural",  # Chinese
            "ja": "ja-JP-NanjoNeural",  # Japanese
            "ko": "ko-KR-SunHiNeural",  # Korean
            "vi": "vi-VN-HoaiMyNeural",  # Vietnamese
            "en": "en-US-JennyNeural",  # English
        }
    
    # Detect language segments
    lang_segments = _detect_language_segments(text)
    
    if len(lang_segments) == 1:
        # Single language, use simple synthesis
        lang_code = lang_segments[0][1]
        voice = voice_mappings.get(lang_code, default_voice)
        
        # Enhanced TTS with character context
        if character_context:
            # Add character context to the text for better synthesis
            enhanced_text = f"[Character: {character_context}] {text}"
        else:
            enhanced_text = text
            
        communicate = edge_tts.Communicate(enhanced_text, voice=voice)
        await communicate.save(out_path)
        return
    
    # Multiple languages detected, synthesize each segment separately
    temp_files = []
    try:
        for i, (segment_text, lang_code) in enumerate(lang_segments):
            if not segment_text.strip():
                continue
            
            # Get appropriate voice for this language
            voice = voice_mappings.get(lang_code, default_voice)
            
            # Enhanced TTS with character context
            if character_context:
                enhanced_text = f"[Character: {character_context}] {segment_text}"
            else:
                enhanced_text = segment_text
            
            # Synthesize this segment
            temp_file = str(out_path).replace('.wav', f'_part_{i}.wav')
            communicate = edge_tts.Communicate(enhanced_text, voice=voice)
            await communicate.save(temp_file)
            temp_files.append(temp_file)
        
        # Concatenate all segments
        if len(temp_files) > 1:
            from ..utils.ffmpeg import concat_wavs
            concat_wavs(temp_files, str(out_path))
        elif len(temp_files) == 1:
            # Only one file, just rename
            import shutil
            shutil.move(temp_files[0], str(out_path))
        else:
            # No segments, create empty audio
            communicate = edge_tts.Communicate(" ", default_voice)
            await communicate.save(out_path)
            
    finally:
        # Clean up temp files
        for temp_file in temp_files:
            try:
                Path(temp_file).unlink(missing_ok=True)
            except:
                pass


async def _pick_edge_voice_for_language_async(language: str, fallback: str) -> str:
    """Pick an Edge TTS voice for given language code (e.g., 'lo' or 'lo-LA').
    Fallback to Thai ('th') or provided fallback if not found.
    """
    base = language.split('-')[0].lower() if language else ""
    try:
        from edge_tts import VoicesManager  # type: ignore
        mgr = await VoicesManager.create()
        voices = await mgr.get_voices()
        # Try exact locale match first
        for v in voices:
            loc = (getattr(v, "Locale", "") or getattr(v, "locale", "")).lower()
            if language and loc == language.lower():
                return getattr(v, "ShortName", getattr(v, "Name", fallback))
        # Try base language match
        for v in voices:
            loc = (getattr(v, "Locale", "") or getattr(v, "locale", "")).lower()
            if loc.startswith(base + "-"):
                return getattr(v, "ShortName", getattr(v, "Name", fallback))
        # If Lao not found, try Thai as closest
        if base == "lo":
            for v in voices:
                loc = (getattr(v, "Locale", "") or getattr(v, "locale", "")).lower()
                if loc.startswith("th-"):
                    return getattr(v, "ShortName", getattr(v, "Name", fallback))
    except Exception:
        pass
    return fallback


def pick_edge_voice_for_language(language: str, fallback: str) -> str:
    """Synchronous wrapper to get an appropriate Edge TTS voice by language.
    Falls back to Thai for Lao if available, else to fallback.
    """
    try:
        return asyncio.run(_pick_edge_voice_for_language_async(language, fallback))
    except RuntimeError:
        # If already in an event loop, create a new loop
        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(_pick_edge_voice_for_language_async(language, fallback))
        finally:
            loop.close()


async def _synthesize_one(text: str, voice: str, out_path: str) -> None:
    communicate = edge_tts.Communicate(text, voice=voice)
    await communicate.save(out_path)


def synthesize_segments_edge(
    segments: list[TranslatedSegment],
    voice_default: str,
    work_dir: Path,
    on_segment: SegmentCallback = None,
    enable_mixed_language: bool = True,
    speaker_profiles: dict = None,
) -> list[AudioAsset]:
    work_dir.mkdir(parents=True, exist_ok=True)

    assets: list[AudioAsset] = []

    for seg in segments:
        raw = work_dir / f"tts_{seg.base.segment_id}_{uuid.uuid4().hex}.wav"
        
        # Get character context from speaker profile
        character_context = None
        if speaker_profiles and seg.base.speaker in speaker_profiles:
            profile = speaker_profiles[seg.base.speaker]
            voice_type = getattr(profile, 'voice_type', None)
            gender = getattr(profile, 'gender', 'unknown')
            age_group = getattr(profile, 'age_group', 'unknown')
            if voice_type:
                character_context = f"{voice_type.value}, {gender}, {age_group}"
        
        # Choose synthesis method based on mixed language setting
        if enable_mixed_language:
            # Use mixed language synthesis
            asyncio.run(_synthesize_mixed_language_text(
                seg.translated_text or "", 
                voice_default, 
                str(raw),
                character_context=character_context
            ))
        else:
            # Use simple single-voice synthesis with character context
            if character_context:
                enhanced_text = f"[Character: {character_context}] {seg.translated_text or ''}"
            else:
                enhanced_text = seg.translated_text or ""
            asyncio.run(_synthesize_one(enhanced_text, voice_default, str(raw)))

        # compute durations
        from ..utils.ffmpeg import probe
        info = probe(str(raw))
        raw_dur = float(info.get("format", {}).get("duration", 0.0)) or 0.001
        target_dur = max(0.01, seg.base.end_time - seg.base.start_time)
        factor = raw_dur / target_dur if target_dur > 0 else 1.0
        # emit callback before stretching (so client can know tts_speed = target/raw)
        try:
            if on_segment:
                on_segment(seg, str(raw), raw_dur, target_dur, factor)
        except Exception:
            pass

        stretched = work_dir / f"tts_{seg.base.segment_id}_retime.wav"
        wav_path = raw
        if abs(factor - 1.0) > 0.02:
            time_stretch(str(raw), str(stretched), factor)
            wav_path = stretched

        # Optional timbre effect by voice type
        effect_map = {
            VoiceType.ROBOT: "robot",
            VoiceType.GHOST: "ghost",
            VoiceType.MALE_ELDER: "elder",
            VoiceType.FEMALE_ELDER: "elder",
            VoiceType.MALE_CHILD: "child",
            VoiceType.FEMALE_CHILD: "child",
        }
        try:
            effect = None
            if speaker_profiles and seg.base.speaker in speaker_profiles:
                profile = speaker_profiles[seg.base.speaker]
                vtype = getattr(profile, 'voice_type', None)
                effect = effect_map.get(vtype)
            if effect:
                effected = work_dir / f"tts_{seg.base.segment_id}_effect.wav"
                apply_effect(str(wav_path), str(effected), effect)
                wav_path = effected
        except Exception:
            pass

        assets.append(AudioAsset(path=str(wav_path), start_time=seg.base.start_time, end_time=seg.base.end_time))

    return assets 