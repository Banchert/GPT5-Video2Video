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
import wave
import array
import time
import random
import json
import shutil
from datetime import datetime, timedelta
from .cooperative_rate_limiter import get_rate_limiter
from .smart_chunker import SmartTextChunker
from .tts_cache import get_tts_cache

def _preprocess_text_for_tts(text: str) -> str:
    """Clean and preprocess text for Edge TTS"""
    import re
    
    if not text or not text.strip():
        return ""
    
    # Remove or replace problematic characters
    cleaned = text.strip()
    
    # Remove multiple dots and replace with single period
    cleaned = re.sub(r'\.{3,}', '.', cleaned)
    
    # Remove excessive punctuation
    cleaned = re.sub(r'[?]{2,}', '?', cleaned)
    cleaned = re.sub(r'[!]{2,}', '!', cleaned)
    
    # Remove or replace special characters that cause issues
    # Keep Thai (ก-๙), Lao (\u0E80-\u0EFF), English, numbers, and basic punctuation
    cleaned = re.sub(r'[^\w\s\.,!?;:\-\(\)\[\]\'\"ก-๙\u0E80-\u0EFF]', ' ', cleaned)
    
    # Clean up whitespace
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    
    # Ensure text ends with punctuation
    if cleaned and not cleaned[-1] in '.!?':
        cleaned += '.'
    
    # Minimum length check with language-appropriate fallback
    if len(cleaned) < 2:
        # Check if original contains Lao characters
        if any('\u0E80' <= char <= '\u0EFF' for char in text):
            cleaned = "ສະບາຍດີ."  # Lao fallback
        else:
            cleaned = "สวัสดี."  # Thai fallback
    
    return cleaned



SegmentCallback = Optional[Callable[[TranslatedSegment, str, float, float, float], None]]
# callback args: (segment, raw_wav_path, raw_duration, target_duration, atempo_factor)

# Initialize cooperative rate limiter and smart chunker
def _get_tts_config():
    """Get TTS configuration"""
    config_path = Path(__file__).parent.parent / "config" / "tts_performance_config.json"
    if config_path.exists():
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {
        "tts_max_concurrent": 2,
        "tts_chunk_size": 3000,
        "edge_tts_limits": {"max_text_length": 10000}
    }

# Global instances
_rate_limiter = None
_text_chunker = None

def _get_rate_limiter():
    global _rate_limiter
    if _rate_limiter is None:
        config_path = Path(__file__).parent.parent / "config" / "tts_performance_config.json"
        _rate_limiter = get_rate_limiter(str(config_path) if config_path.exists() else None)
    return _rate_limiter

def _get_text_chunker():
    global _text_chunker
    if _text_chunker is None:
        config_path = Path(__file__).parent.parent / "config" / "tts_performance_config.json"
        _text_chunker = SmartTextChunker(str(config_path) if config_path.exists() else None)
    return _text_chunker



def _convert_lao_to_thai_readable(text: str) -> str:
    """Convert Lao text to Thai-readable approximation for TTS."""
    # Simple character mapping from Lao to Thai equivalents
    lao_to_thai = {
        # Basic consonants
        'ກ': 'ก', 'ຂ': 'ข', 'ຄ': 'ค', 'ງ': 'ง',
        'ຈ': 'จ', 'ສ': 'ส', 'ຊ': 'ช', 'ຍ': 'ญ',
        'ດ': 'ด', 'ຕ': 'ต', 'ຖ': 'ถ', 'ທ': 'ท', 'ນ': 'น',
        'བ': 'บ', 'ປ': 'ป', 'ຜ': 'ผ', 'ຝ': 'ฝ', 'ພ': 'พ', 'ຟ': 'ฟ', 'ມ': 'ม',
        'ຢ': 'ย', 'ຣ': 'ร', 'ລ': 'ล', 'ວ': 'ว',
        'ຫ': 'ห', 'ອ': 'อ', 'ຮ': 'ฮ',
        # Vowels
        'າ': 'า', 'ິ': 'ิ', 'ີ': 'ี', 'ຶ': 'ึ', 'ື': 'ื', 'ຸ': 'ุ', 'ູ': 'ู',
        'ົ': 'อ', 'ໂ': 'โ', 'ໃ': 'ใ', 'ໄ': 'ไ',
        'ເ': 'เ', 'ແ': 'แ', 'ໂ': 'โ', 'ໃ': 'ใ', 'ໄ': 'ไ',
        # Tone marks
        '່': '่', '້': '้', '໊': '๊', '໋': '๋',
        # Numbers
        '໐': '๐', '໑': '๑', '໒': '๒', '໓': '๓', '໔': '๔',
        '໕': '๕', '໖': '๖', '໗': '๗', '໘': '๘', '໙': '๙',
        # Punctuation
        '໌': '์', 'ໍ': 'ำ',
    }
    
    result = ""
    for char in text:
        result += lao_to_thai.get(char, char)
    return result


def _detect_language_segments(text: str) -> List[Tuple[str, str]]:
    """Detect language segments in mixed-language text.
    Returns list of (text_segment, detected_language_code).
    """
    if not text or not text.strip():
        return [(text or "", "en")]
    
    # Language detection patterns
    patterns = {
        # Lao script
        "lo": r"[\u0E80-\u0EFF]+",
        # Thai script  
        "th": r"[\u0E00-\u0E7F]+",
        # Explicit English (Latin letters, include digits/apostrophes/hyphen inside words)
        "en": r"[A-Za-z][A-Za-z0-9'’\-]*",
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
        i = 0
        while i < len(matches):
            start, end, lang_code, matched_text = matches[i]
        # Add non-matching text before this match as English/default
        if start > current_pos:
            non_match = text[current_pos:start].strip()
            if non_match:
                    segments.append((non_match, "en"))

            # Merge continuous English tokens into one to reduce over-segmentation
            if lang_code == "en":
                j = i + 1
                merged_text = matched_text
                last_end = end
                while j < len(matches) and matches[j][2] == "en" and matches[j][0] <= last_end + 1:
                    _, end2, _, t2 = matches[j]
                    merged_text += " " + t2
                    last_end = end2
                    j += 1
                segments.append((merged_text, "en"))
                current_pos = last_end
                i = j
                continue

            # Add the matched text normally
            segments.append((matched_text, lang_code))
            current_pos = end
            i += 1
    
    # Add remaining text as English/default
    if current_pos < len(text):
        remaining = text[current_pos:].strip()
        if remaining:
            segments.append((remaining, "en"))
    
    # If no segments found, treat as English
    if not segments:
        segments.append((text, "en"))
    
    return segments


def _split_text_by_buckets(text: str, buckets: int) -> list[str]:
    text = (text or "").strip()
    if buckets <= 1 or len(text) <= 1:
        return [text]
    # split by spaces roughly evenly
    words = text.split()
    if not words:
        return [text]
    n = max(1, buckets)
    chunk_size = max(1, len(words) // n)
    chunks = []
    for i in range(0, len(words), chunk_size):
        if len(chunks) == n - 1:
            chunks.append(" ".join(words[i:]))
            break
        chunks.append(" ".join(words[i:i + chunk_size]))
    return [c for c in chunks if c]


def _compute_speed_rates_from_words(word_times: list) -> list[str]:
    try:
        if not word_times or len(word_times) < 2:
            return []
        durations = []
        for wt in word_times:
            try:
                durations.append(max(0.03, float(wt.end) - float(wt.start)))
            except Exception:
                continue
        if not durations:
            return []
        import statistics
        median_dur = statistics.median(durations)
        # bucket count: 3 to 6 depending on words
        num_buckets = max(3, min(6, len(durations) // 3))
        bucket_size = max(1, len(durations) // num_buckets)
        rates = []
        for i in range(0, len(durations), bucket_size):
            bucket = durations[i:i + bucket_size]
            if not bucket:
                continue
            avg = sum(bucket) / len(bucket)
            # factor >1 speeds up if original was shorter than median
            factor = median_dur / max(1e-3, avg)
            factor = max(0.7, min(1.4, factor))
            # convert to Edge rate string
            pct = max(-50.0, min(50.0, (factor - 1.0) * 100.0))
            sign = '+' if pct >= 0 else ''
            rates.append(f"{sign}{pct:.0f}%")
        return rates
    except Exception:
        return []


async def _synthesize_mixed_language_text(
    text: str,
    default_voice: str,
    out_path: str,
    voice_mappings: dict = None,
    character_context: str = None,
    rate: str | None = None,
    speed_rates: list[str] | None = None
) -> None:
    """Synthesize text that may contain multiple languages using appropriate voices.
    Fix: handle Lao+English by segmenting; do NOT treat presence of Lao as whole-text Lao.
    """
    if not voice_mappings:
        voice_mappings = {
            "lo": "lo-LA-ChanthavongNeural",
            "th": "th-TH-NiwatNeural",
            "zh": "zh-CN-XiaoxiaoNeural",
            "ja": "ja-JP-NanjoNeural",
            "ko": "ko-KR-SunHiNeural",
            "vi": "vi-VN-HoaiMyNeural",
            "en": "en-US-JennyNeural",
            "es": "es-ES-ElviraNeural",
            "fr": "fr-FR-DeniseNeural",
            "de": "de-DE-KatjaNeural",
        }

    # 1) Detect language segments (works for Lao/Thai/others). Default to English for unknown parts
    lang_segments = _detect_language_segments(text)
    if not lang_segments:
        lang_segments = [(text or "", "en")]

    # 2) If single-language, optionally split by speed_rates
    if len(lang_segments) == 1:
        seg_text, lang_code = lang_segments[0]
        voice = voice_mappings.get(lang_code, default_voice)
        if speed_rates and len(speed_rates) > 1:
            chunks = _split_text_by_buckets(seg_text, len(speed_rates))
            temp_files = []
            try:
                for i, chunk in enumerate(chunks):
                    r = speed_rates[i] if i < len(speed_rates) else speed_rates[-1]
                    enhanced_text = f"[Character: {character_context}] {chunk}" if character_context else chunk
                    tmp = str(out_path).replace('.wav', f'_spd_{i}.wav')
                    await _synthesize_one(enhanced_text, voice, tmp, r)
                    temp_files.append(tmp)
                if len(temp_files) > 1:
                    from ..utils.ffmpeg import concat_wavs
                    concat_wavs(temp_files, str(out_path))
                elif len(temp_files) == 1:
                    import shutil
                    shutil.move(temp_files[0], str(out_path))
                else:
                    from ..utils.audio_effects import _write_silence_wav
                    _write_silence_wav(1.0, out_path)
            finally:
                for f in temp_files:
                    try:
                        Path(f).unlink(missing_ok=True)
                    except:
                        pass
            return
        else:
            enhanced_text = f"[Character: {character_context}] {seg_text}" if character_context else seg_text
            await _synthesize_one(enhanced_text, voice, out_path, rate)
            return

    # 3) Mixed-language: synthesize per segment with its appropriate voice and concatenate
    temp_files = []
    try:
        rate_idx = 0
        for i, (segment_text, lang_code) in enumerate(lang_segments):
            if not segment_text.strip():
                continue
            voice = voice_mappings.get(lang_code, default_voice)
            # If speed_rates provided, further split this language segment by rates
            if speed_rates and len(speed_rates) > 1:
                sub_chunks = _split_text_by_buckets(segment_text, max(1, len(speed_rates) - rate_idx))
                for j, chunk in enumerate(sub_chunks):
                    r = speed_rates[rate_idx] if rate_idx < len(speed_rates) else speed_rates[-1]
                    rate_idx += 1
                    enhanced_text = f"[Character: {character_context}] {chunk}" if character_context else chunk
                    temp_file = str(out_path).replace('.wav', f'_part_{i}_{j}.wav')
                    await _synthesize_one(enhanced_text, voice, temp_file, r)
                    temp_files.append(temp_file)
            else:
                enhanced_text = f"[Character: {character_context}] {segment_text}" if character_context else segment_text
                temp_file = str(out_path).replace('.wav', f'_part_{i}.wav')
                await _synthesize_one(enhanced_text, voice, temp_file, rate)
                temp_files.append(temp_file)

        if len(temp_files) > 1:
            from ..utils.ffmpeg import concat_wavs
            concat_wavs(temp_files, str(out_path))
        elif len(temp_files) == 1:
            import shutil
            shutil.move(temp_files[0], str(out_path))
        else:
            from ..utils.audio_effects import _write_silence_wav
            _write_silence_wav(1.0, out_path)
    finally:
        for temp_file in temp_files:
            try:
                Path(temp_file).unlink(missing_ok=True)
            except:
                pass
    return


async def _pick_edge_voice_for_language_async(language: str, fallback: str) -> str:
    """Pick an Edge TTS voice for given language code (e.g., 'lo' or 'th').
    Respects user's target language choice.
    """
    base = language.split('-')[0].lower() if language else ""
    
    # Direct mapping for common languages based on user's choice
    direct_voice_mapping = {
        "lo": "lo-LA-ChanthavongNeural",  # Lao male voice - if user chose Lao
        "lo-LA": "lo-LA-ChanthavongNeural",  # Lao male voice
        "th": "th-TH-NiwatNeural",  # Thai male voice - if user chose Thai
        "th-TH": "th-TH-NiwatNeural",  # Thai male voice
        "en": "en-US-JennyNeural",  # English female voice - if user chose English
        "en-US": "en-US-JennyNeural",  # English female voice
        "zh": "zh-CN-XiaoxiaoNeural",  # Chinese female voice
        "zh-CN": "zh-CN-XiaoxiaoNeural",  # Chinese female voice
        "ja": "ja-JP-NanjoNeural",  # Japanese male voice
        "ja-JP": "ja-JP-NanjoNeural",  # Japanese male voice
        "ko": "ko-KR-SunHiNeural",  # Korean female voice
        "ko-KR": "ko-KR-SunHiNeural",  # Korean female voice
    }
    
    # Check direct mapping first - respect user's language choice
    if language in direct_voice_mapping:
        print(f"🎯 User chose {language}, using voice: {direct_voice_mapping[language]}")
        return direct_voice_mapping[language]
    
    # If user chose Lao, use Lao voice
    if base == "lo":
        print(f"🎯 User chose Lao language, using Lao voice: lo-LA-ChanthavongNeural")
        return "lo-LA-ChanthavongNeural"
    
    # If user chose Thai, use Thai voice
    if base == "th":
        print(f"🎯 User chose Thai language, using Thai voice: th-TH-NiwatNeural")
        return "th-TH-NiwatNeural"
    
    # If user chose English, use English voice
    if base == "en":
        print(f"🎯 User chose English language, using English voice: en-US-JennyNeural")
        return "en-US-JennyNeural"
    
    # Try to get voices from Edge TTS (fallback approach)
    try:
        from edge_tts import VoicesManager  # type: ignore
        mgr = await VoicesManager.create()
        voices = mgr.voices
        
        # Try exact locale match first
        for v in voices:
            short_name = v.get('ShortName', '')
            locale = v.get('Locale', '')
            if language and (locale.lower() == language.lower() or short_name.lower().startswith(language.lower() + '-')):
                print(f"🎯 Found exact voice match for {language}: {short_name}")
                return short_name
        
        # Try base language match
        for v in voices:
            short_name = v.get('ShortName', '')
            locale = v.get('Locale', '')
            if short_name.lower().startswith(base + "-"):
                print(f"🎯 Found base language voice for {base}: {short_name}")
                return short_name
                
    except Exception as e:
        print(f"⚠️ Could not access Edge TTS voices: {e}")
    
    # Final fallback - use the fallback voice provided (respects user's choice)
    print(f"⚠️ Using fallback voice: {fallback}")
    return fallback


def pick_edge_voice_for_language(language: str, fallback: str) -> str:
    """Synchronous wrapper to get an appropriate Edge TTS voice by language.
    Falls back to Thai for Lao if available, else to fallback.
    """
    try:
        # Try to get current event loop
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # If loop is already running, create a new thread
            import concurrent.futures
            import threading
            
            def run_in_thread():
                new_loop = asyncio.new_event_loop()
                asyncio.set_event_loop(new_loop)
                try:
                    return new_loop.run_until_complete(_pick_edge_voice_for_language_async(language, fallback))
                finally:
                    new_loop.close()
            
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(run_in_thread)
                return future.result(timeout=30)
        else:
            return loop.run_until_complete(_pick_edge_voice_for_language_async(language, fallback))
    except:
        # Fallback approach
        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(_pick_edge_voice_for_language_async(language, fallback))
        finally:
            loop.close()


async def _synthesize_one(text: str, voice: str, out_path: str, rate: str | None = None) -> None:
    """Synthesize single text segment with cooperative rate limiting and caching"""
    rate_limiter = _get_rate_limiter()
    config = _get_tts_config()
    
    # Get TTS cache
    tts_cache = get_tts_cache(config)
    
    # Preprocess text for better TTS compatibility
    original_text = text
    text = _preprocess_text_for_tts(text)
    
    # Check for Lao characters in both original and cleaned text
    has_lao_original = any('\u0E80' <= char <= '\u0EFF' for char in original_text)
    has_lao_cleaned = any('\u0E80' <= char <= '\u0EFF' for char in text)
    
    if text != original_text:
        print(f"   🧹 Cleaned text: '{original_text[:30]}...' -> '{text[:30]}...'")
        if has_lao_original and not has_lao_cleaned:
            print(f"   ⚠️ WARNING: Lao characters were removed during preprocessing!")
        elif has_lao_original and has_lao_cleaned:
            print(f"   ✅ Lao characters preserved during preprocessing")
    
    if not text.strip():
        print(f"   ⚠️ Text became empty after preprocessing, creating silent audio")
        await _write_silence_wav(out_path, 1.0)
        return

    # Check cache first
    print(f"🔍 Checking cache for: '{text[:50]}...' with voice: {voice}")
    
    # Check if text contains Thai characters
    has_thai = any('\u0e00' <= char <= '\u0e7f' for char in text)
    if has_thai:
        print(f"   🇹🇭 Thai text detected in: '{text[:50]}...'")
    
    cached_audio = tts_cache.get_cached_audio(text, voice, "edge_tts")
    if cached_audio:
        try:
            # Copy cached audio to output path
            shutil.copy2(cached_audio, out_path)
            print(f"   ⚡ CACHE HIT! Using cached audio: {Path(cached_audio).name} -> {Path(out_path).name}")
            print(f"   🚀 Skipped TTS synthesis for: '{text[:50]}...'")
            return
        except Exception as e:
            print(f"   ⚠️ Failed to use cached audio: {e}, generating new...")
    else:
        print(f"   🔄 Cache MISS - will generate new audio for: '{text[:50]}...'")
    
    # Use cooperative rate limiting with context manager
    async with rate_limiter.acquire(f"tts_{Path(out_path).stem}"):
        max_retries = config.get("edge_tts_limits", {}).get("max_retries", 5)  # Increased retries
        retry_delays = config.get("edge_tts_limits", {}).get("retry_delays", [3, 6, 12, 25, 50])  # Progressive delays
        timeout = config.get("edge_tts_limits", {}).get("request_timeout", 45)  # Longer timeout
        
        for retry_count in range(max_retries):
            try:
                print(f"🎤 Synthesizing: '{text[:50]}...' with voice: {voice} (attempt {retry_count + 1})")
                
                # Create communicate object with timeout
                communicate = edge_tts.Communicate(text, voice=voice, rate=rate or "+0%")
                
                # Add timeout wrapper
                await asyncio.wait_for(communicate.save(out_path), timeout=timeout)
                
                # Verify file was created and has content
                if Path(out_path).exists():
                    file_size = Path(out_path).stat().st_size
                    if file_size > 0:
                        print(f"   ✅ Success: {file_size} bytes -> {out_path}")
                        
                        # Verify audio file has actual content
                        try:
                            from ..utils.ffmpeg import probe
                            info = probe(out_path)
                            duration = float(info.get("format", {}).get("duration", 0.0)) or 0.001
                            file_size = Path(out_path).stat().st_size
                            
                            # Check if this is likely a silent/empty audio file with dynamic threshold
                            text_length = len(text)
                            min_threshold = max(5000, min(15000, text_length * 100))
                            
                            if file_size < min_threshold:
                                print(f"   ⚠️ WARNING: Generated audio file is small ({file_size} bytes < {min_threshold} threshold)")
                                print(f"   📝 Text: '{text}' (length: {text_length})")
                                print(f"   🎵 Voice: {voice}")
                            else:
                                print(f"   ✅ Generated audio: {file_size} bytes (>{min_threshold} threshold, text length: {text_length})")
                            
                            print(f"   ⏱️ Duration: {duration:.2f}s")
                                
                            # Cache the generated audio for future use
                            tts_cache.store_audio(text, voice, out_path, duration, "edge_tts")
                            print(f"   💾 Cached audio for '{text[:30]}...': {Path(out_path).name} ({file_size} bytes, {duration:.2f}s)")
                        except Exception as cache_error:
                            print(f"   ⚠️ Failed to cache audio: {cache_error}")
                        
                        return  # Success - rate limiter context will record this
                    else:
                        print(f"   ⚠️ Empty file created: {out_path}")
                        raise ValueError(f"Empty audio file generated: {out_path}")
                else:
                    print(f"   ❌ File not created: {out_path}")
                    raise ValueError(f"Audio file not created: {out_path}")
                    
            except asyncio.TimeoutError:
                print(f"   ⏰ TTS request timed out (attempt {retry_count + 1}/{max_retries})")
                if retry_count < max_retries - 1:
                    delay = retry_delays[min(retry_count, len(retry_delays) - 1)]
                    print(f"   ⏳ Waiting {delay}s before retry...")
                    await asyncio.sleep(delay)
                continue
                
            except Exception as e:
                error_str = str(e).lower()
                
                # Check for specific Edge TTS "no audio" error
                if 'no audio was received' in error_str:
                    print(f"   🔇 Edge TTS returned no audio (attempt {retry_count + 1}/{max_retries})")
                    print(f"   📝 Text causing issue: '{text}'")
                    print(f"   🎵 Voice: {voice}")
                    
                    # Try with simplified text on retry
                    if retry_count < max_retries - 1:
                        # Simplify text further for retry
                        simple_text = text.replace('...', '.').replace('..', '.').strip()
                        if len(simple_text) > 80:
                            simple_text = simple_text[:80] + '.'
                        text = simple_text
                        print(f"   🔄 Retry with simplified text: '{text}'")
                        delay = retry_delays[min(retry_count, len(retry_delays) - 1)]
                        print(f"   ⏳ Waiting {delay}s before retry...")
                        await asyncio.sleep(delay)
                    continue

                # Check for rate limiting errors
                elif any(keyword in error_str for keyword in ['rate limit', 'too many requests', '429', 'throttle']):
                    print(f"   🚫 Rate limited by Edge TTS (attempt {retry_count + 1}/{max_retries})")
                    if retry_count < max_retries - 1:
                        # Longer wait for rate limiting
                        delay = min(15 * (2 ** retry_count), 120)  # Increased backoff
                        print(f"   ⏳ Rate limit backoff: {delay}s...")
                        await asyncio.sleep(delay)
                    continue
                
                # Check for network errors
                elif any(keyword in error_str for keyword in ['network', 'connection', 'timeout', 'dns']):
                    print(f"   🌐 Network error (attempt {retry_count + 1}/{max_retries}): {e}")
                    if retry_count < max_retries - 1:
                        delay = 5 + random.uniform(1, 5)  # 5-10s with jitter
                        print(f"   ⏳ Network retry in {delay:.1f}s...")
                        await asyncio.sleep(delay)
                    continue
                
                # Check for text encoding issues
                elif any(keyword in error_str for keyword in ['encoding', 'utf', 'unicode', 'character']):
                    print(f"   🔤 Text encoding issue (attempt {retry_count + 1}/{max_retries}): {e}")
                    if retry_count < max_retries - 1:
                        # Try with cleaned text
                        cleaned_text = re.sub(r'[^\w\s\.,!?;:\-\(\)\[\]\'\"ก-๙\u0E80-\u0EFF]', ' ', text)
                        if cleaned_text != text:
                            text = cleaned_text
                            print(f"   🔄 Retry with cleaned text: '{text[:50]}...'")
                            delay = retry_delays[min(retry_count, len(retry_delays) - 1)]
                            print(f"   ⏳ Waiting {delay}s before retry...")
                            await asyncio.sleep(delay)
                    continue
                
                # Other errors - don't retry
                print(f"   ❌ TTS synthesis failed: {e}")
                print(f"   📝 Text: '{text[:100]}...'")
                print(f"   🎵 Voice: {voice}")
                print(f"   📁 Output: {out_path}")
                raise
        
        # All retries exhausted
        raise Exception(f"TTS synthesis failed after {max_retries} attempts for: {text[:50]}...")


def synthesize_segments_edge(
    segments: list[TranslatedSegment],
    voice_default: str,
    work_dir: Path,
    on_segment: SegmentCallback = None,
    enable_mixed_language: bool = True,
    speaker_profiles: dict = None,
    max_concurrency: int = 4,
) -> list[AudioAsset]:
    work_dir.mkdir(parents=True, exist_ok=True)
    
    # Get rate limiter and show stats
    rate_limiter = _get_rate_limiter()
    stats = rate_limiter.get_performance_stats()
    
    print(f"🎵 Starting TTS job with {len(segments)} segments...")
    print(f"📊 Rate limiter stats: Success rate: {stats['success_rate']:.2%}, Active: {stats['active_requests']}")
    
    # Check if we should process this batch
    if not rate_limiter.should_process_batch(len(segments)):
        print(f"⚠️ System under stress, processing segments sequentially...")
        max_concurrency = 1

    assets: list[AudioAsset] = []

    def _write_silence_wav(seconds: float, out_path: Path, sample_rate: int = 16000) -> None:
        duration = max(0.01, float(seconds))
        num_frames = int(duration * sample_rate)
        with wave.open(str(out_path), 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)  # 16-bit PCM
            wf.setframerate(sample_rate)
            silent = array.array('h', [0] * num_frames)
            wf.writeframes(silent.tobytes())

    def _rate_from_factor(factor: float) -> str:
        pct = max(-50.0, min(50.0, (factor - 1.0) * 100.0))
        sign = '+' if pct >= 0 else ''
        return f"{sign}{pct:.0f}%"

    async def _process_one(seg: TranslatedSegment):
        # Create unique key for this segment and check if already processed
        segment_key = f"{seg.base.segment_id}_{hash(seg.translated_text or '')}_{voice_default}"
        output_file = work_dir / f"tts_{seg.base.segment_id}_aligned.wav"
        
        # Skip if output file already exists and is valid, but still create asset
        if output_file.exists() and output_file.stat().st_size > 5000:
            print(f"   ⏭️ Skipping TTS for segment {seg.base.segment_id} - output file already exists ({output_file.stat().st_size} bytes)")
            # Still create asset from existing file
            try:
                assets.append(AudioAsset(path=str(output_file), start_time=seg.base.start_time, end_time=seg.base.end_time))
                print(f"   ✅ Created asset from existing file: {output_file.name}")
            except Exception as e:
                print(f"   ⚠️ Failed to create asset from existing file: {e}")
                # Continue with TTS synthesis as fallback
            else:
                return
        
        # Use consistent output file naming
        raw = work_dir / f"tts_{seg.base.segment_id}_temp.wav"
        target_dur = max(0.01, seg.base.end_time - seg.base.start_time)
        
        print(f"\n🎵 Processing TTS segment {seg.base.segment_id} [UNIQUE PROCESSING]")
        print(f"   📝 Original: '{seg.base.text[:50] if seg.base.text else 'None'}...'")
        print(f"   🌍 Translated: '{seg.translated_text[:50] if seg.translated_text else 'None'}...'")
        print(f"   🎤 Voice: {voice_default}")
        print(f"   ⏱️ Target duration: {target_dur:.2f}s")
        print(f"   📁 Temp file: {raw.name}")
        print(f"   🎯 Final output: {output_file.name}")
        
        # Get character context from speaker profile
        character_context = None
        if speaker_profiles and seg.base.speaker in speaker_profiles:
            profile = speaker_profiles[seg.base.speaker]
            voice_type = getattr(profile, 'voice_type', None)
            gender = getattr(profile, 'gender', 'unknown')
            age_group = getattr(profile, 'age_group', 'unknown')
            if voice_type:
                character_context = f"{voice_type.value}, {gender}, {age_group}"
        
            # Build speed rates from ASR word timings for natural pacing
            speed_rates = []
            try:
                if seg.base.words and len(seg.base.words) >= 2:
                    speed_rates = _compute_speed_rates_from_words(seg.base.words)
            except Exception:
                speed_rates = []

            # Choose synthesis method based on mixed language setting
        try:
            print(f"   🚀 Starting TTS synthesis...")
            if enable_mixed_language:
                print(f"   🌐 Mixed language mode enabled")
                await _synthesize_mixed_language_text(
                    seg.translated_text or "",
                    voice_default,
                    str(raw),
                    character_context=character_context,
                        speed_rates=speed_rates,
                    )
            else:
                    # If we have speed rates, split into chunks aligned to rates
                    if speed_rates and len(speed_rates) > 1:
                        chunks = _split_text_by_buckets(seg.translated_text or "", len(speed_rates))
                        temp_parts = []
                        try:
                            for i, chunk in enumerate(chunks):
                                r = speed_rates[i] if i < len(speed_rates) else speed_rates[-1]
                                enhanced_text = f"[Character: {character_context}] {chunk}" if character_context else chunk
                                tmp = str(raw).replace('_temp.wav', f'_temp_part_{i}.wav')
                                await _synthesize_one(enhanced_text, voice_default, tmp, r)
                                temp_parts.append(tmp)
                            if len(temp_parts) > 1:
                                from ..utils.ffmpeg import concat_wavs
                                concat_wavs(temp_parts, str(raw))
                            elif len(temp_parts) == 1:
                                import shutil
                                shutil.move(temp_parts[0], str(raw))
                            else:
                                from ..utils.audio_effects import _write_silence_wav
                                _write_silence_wav(1.0, str(raw))
                        finally:
                            for p in temp_parts:
                                try:
                                    Path(p).unlink(missing_ok=True)
                                except:
                                    pass
                    else:
                        enhanced_text = f"[Character: {character_context}] {seg.translated_text or ''}" if character_context else (seg.translated_text or "")
                        await _synthesize_one(enhanced_text, voice_default, str(raw))
            
            # Check if synthesis was successful with adjusted threshold
            file_size = raw.stat().st_size if raw.exists() else 0
            
            # Adjust threshold based on text length
            text_length = len(seg.translated_text or "")
            min_threshold = max(5000, min(15000, text_length * 100))  # Dynamic threshold
            
            if file_size > min_threshold:
                print(f"   ✅ TTS SUCCESS: Generated {file_size} bytes (>{min_threshold} threshold)")
            else:
                print(f"   ⚠️ TTS generated small/empty file: {file_size} bytes (<{min_threshold} threshold)")
                
        except Exception as e:
            print(f"   ❌ TTS FAILED for segment {seg.base.segment_id}: {e}")
            print(f"   📝 Text: '{seg.translated_text[:100] if seg.translated_text else 'None'}...'")
            print(f"   🎵 Voice: {voice_default}")
            print(f"   ⚠️ Creating silent audio fallback...")
            _write_silence_wav(target_dur, raw)

        # compute durations
        from ..utils.ffmpeg import probe
        info = probe(str(raw))
        raw_dur = float(info.get("format", {}).get("duration", 0.0)) or 0.001

        # if far off, re-synthesize with edge rate
        try:
            factor_to_target = target_dur / max(raw_dur, 1e-6)
            if abs(factor_to_target - 1.0) > 0.15:
                rate = _rate_from_factor(factor_to_target)
                raw2 = work_dir / f"tts_{seg.base.segment_id}_rate_adjusted.wav"
                if enable_mixed_language:
                    await _synthesize_mixed_language_text(
                        seg.translated_text or "",
                        voice_default,
                        str(raw2),
                        character_context=character_context,
                        rate=rate,
                    )
                else:
                    enhanced_text = f"[Character: {character_context}] {seg.translated_text or ''}" if character_context else (seg.translated_text or "")
                    await _synthesize_one(enhanced_text, voice_default, str(raw2), rate=rate)
                raw = raw2
                info = probe(str(raw))
                raw_dur = float(info.get("format", {}).get("duration", 0.0)) or 0.001
        except Exception as e:
            print(f"   ⚠️ Rate-adjusted TTS retry failed for segment {seg.base.segment_id}: {e}")
            # Keep using the original raw file

        # emit callback
        factor = raw_dur / target_dur if target_dur > 0 else 1.0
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

        from ..utils.ffmpeg import force_duration_exact
        aligned = work_dir / f"tts_{seg.base.segment_id}_aligned.wav"
        try:
            force_duration_exact(str(wav_path), str(aligned), target_dur)
            wav_path = aligned
        except Exception:
            pass

        # Copy final file to consistent output location
        try:
            import shutil
            shutil.copy2(str(wav_path), str(output_file))
            print(f"   ✅ Final output: {output_file.name} ({output_file.stat().st_size} bytes)")
        except Exception as e:
            print(f"   ⚠️ Failed to copy final file: {e}")
        
        # Create and add asset
        try:
            asset = AudioAsset(path=str(wav_path), start_time=seg.base.start_time, end_time=seg.base.end_time)
            assets.append(asset)
            print(f"   📦 Asset created: {asset.path}")
        except Exception as e:
            print(f"   ❌ Failed to create asset: {e}")
            # Try to create asset from output_file as fallback
            try:
                asset = AudioAsset(path=str(output_file), start_time=seg.base.start_time, end_time=seg.base.end_time)
                assets.append(asset)
                print(f"   📦 Asset created from output file: {asset.path}")
            except Exception as e2:
                print(f"   ❌ Failed to create asset from output file: {e2}")

    async def _runner():
        # Use cooperative rate limiting instead of hard concurrency limits
        config = _get_tts_config()
        configured_concurrency = config.get("tts_max_concurrent", 2)
        conservative_concurrency = min(max_concurrency, configured_concurrency)
        
        # The rate limiter handles the actual throttling, but we still use semaphore for resource management
        sem = asyncio.Semaphore(max(1, int(conservative_concurrency)))
        
        async def _guarded(seg: TranslatedSegment):
            # Note: Rate limiting is now handled inside _process_one via _synthesize_one
            async with sem:
                await _process_one(seg)
        
        print(f"🎵 Starting TTS with cooperative rate limiting (max {conservative_concurrency} concurrent)...")
        print(f"📊 Total segments to process: {len(segments)}")
        
        print("\n" + "="*60)
        print("🎤 TTS SYNTHESIS STARTING")
        print("="*60)
        
        await asyncio.gather(*[_guarded(s) for s in segments], return_exceptions=True)
        
        # Count successes and failures
        success_count = 0
        failure_count = 0
        
        print("\n" + "="*60)
        print("📊 TTS SYNTHESIS SUMMARY")
        print("="*60)
        
        for seg in segments:
            output_file = work_dir / f"tts_{seg.base.segment_id}_aligned.wav"
            if output_file.exists() and output_file.stat().st_size > 5000:  # Lowered threshold
                success_count += 1
                print(f"✅ Segment {seg.base.segment_id}: SUCCESS ({output_file.stat().st_size} bytes)")
            else:
                failure_count += 1
                print(f"❌ Segment {seg.base.segment_id}: FAILED/SMALL ({output_file.stat().st_size if output_file.exists() else 0} bytes)")
        
        # Verify assets were created
        print(f"\n📦 ASSETS VERIFICATION:")
        print(f"   Expected segments: {len(segments)}")
        print(f"   Assets created: {len(assets)}")
        if len(assets) != len(segments):
            print(f"   ⚠️ Mismatch detected! Some assets may be missing.")
        
        print(f"\n🎯 FINAL TTS RESULTS:")
        print(f"   ✅ Successful: {success_count}/{len(segments)} ({success_count/len(segments)*100:.1f}%)")
        print(f"   ❌ Failed: {failure_count}/{len(segments)} ({failure_count/len(segments)*100:.1f}%)")
        print(f"   📦 Total Assets Created: {len(assets)}")
        print("="*60)

    try:
        # Try to get current event loop
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # If loop is already running, create a new thread
            import concurrent.futures
            
            def run_in_thread():
                new_loop = asyncio.new_event_loop()
                asyncio.set_event_loop(new_loop)
                try:
                    print("🔄 Running TTS in new thread...")
                    new_loop.run_until_complete(_runner())
                    print("✅ TTS thread completed successfully")
                except Exception as e:
                    print(f"❌ TTS thread failed: {e}")
                    import traceback
                    traceback.print_exc()
                    raise
                finally:
                    new_loop.close()
            
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(run_in_thread)
                future.result(timeout=300)  # 5 minute timeout
        else:
            print("🔄 Running TTS in current loop...")
            loop.run_until_complete(_runner())
            print("✅ TTS completed successfully")
    except Exception as e:
        print(f"❌ TTS execution failed: {e}")
        import traceback
        traceback.print_exc()
        
        # Fallback approach
        print("🔄 Trying fallback approach...")
        loop = asyncio.new_event_loop()
        try:
            loop.run_until_complete(_runner())
            print("✅ TTS fallback completed successfully")
        except Exception as e2:
            print(f"❌ TTS fallback also failed: {e2}")
            traceback.print_exc()
            raise e2
        finally:
            loop.close()

    # Ensure we always return a list, never None
    if assets is None:
        assets = []
        print("⚠️ TTS generated no assets, returning empty list")
    
    # Final assets verification
    print(f"\n🎤 TTS COMPLETION SUMMARY:")
    print(f"   Total assets generated: {len(assets)}")
    print(f"   Expected assets: {len(segments)}")
    
    if len(assets) == 0:
        print("   ❌ CRITICAL: No assets were created!")
        print("   🔍 This usually means all segments were skipped but assets weren't created from existing files")
    elif len(assets) < len(segments):
        print(f"   ⚠️ WARNING: Only {len(assets)}/{len(segments)} assets created")
    else:
        print("   ✅ All expected assets created successfully")
    
    # Debug output for each asset
    for i, asset in enumerate(assets):
        if asset and hasattr(asset, 'path'):
            print(f"   Asset {i}: {asset.path}")
        else:
            print(f"   Asset {i}: Invalid or None")
    
    return assets 