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
from .victor_bridge import synthesize_segments_victor, get_victor_bridge
from .tts_audio_validator import validate_tts_batch, TTSAudioValidator

def _preprocess_text_for_tts(text: str, target_language: str = "auto") -> str:
    """Clean and preprocess text for Edge TTS with language-specific improvements"""
    import re
    
    if not text or not text.strip():
        return ""
    
    # Remove or replace problematic characters
    cleaned = text.strip()
    
    # English-specific preprocessing for better pronunciation
    if target_language == "en" or (target_language == "auto" and _is_primarily_english(text)):
        # Improve technical term pronunciation
        cleaned = _preprocess_english_technical_terms(cleaned)
        # Handle URLs and special content
        cleaned = _preprocess_english_urls_and_special(cleaned)
        # Improve number and unit pronunciation
        cleaned = _preprocess_english_numbers(cleaned)
    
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
        elif any('\u0e00' <= char <= '\u0e7f' for char in text):
            cleaned = "สวัสดี."  # Thai fallback
        else:
            cleaned = "Hello."  # English fallback
    
    return cleaned

def _is_primarily_english(text: str) -> bool:
    """Check if text is primarily English"""
    import re
    if not text:
        return True
    english_chars = len(re.findall(r'[A-Za-z]', text))
    total_chars = len(re.sub(r'\s', '', text))
    return total_chars > 0 and english_chars / total_chars > 0.6

def _preprocess_english_technical_terms(text: str) -> str:
    """Improve pronunciation of technical terms in English"""
    import re
    
    # Technical term replacements for better pronunciation
    tech_replacements = {
        # API/Programming terms
        r'\bAPI\b': 'A P I',
        r'\bURL\b': 'U R L', 
        r'\bHTTP\b': 'H T T P',
        r'\bHTTPS\b': 'H T T P S',
        r'\bJSON\b': 'J S O N',
        r'\bXML\b': 'X M L',
        r'\bCSS\b': 'C S S',
        r'\bHTML\b': 'H T M L',
        r'\bSQL\b': 'S Q L',
        r'\bCPU\b': 'C P U',
        r'\bGPU\b': 'G P U',
        r'\bRAM\b': 'R A M',
        r'\bUSB\b': 'U S B',
        r'\bWiFi\b': 'Wi Fi',
        r'\bLAN\b': 'L A N',
        
        # File extensions
        r'\.txt\b': ' dot txt',
        r'\.pdf\b': ' dot P D F',
        r'\.mp4\b': ' dot M P 4',
        r'\.wav\b': ' dot wav',
        r'\.mp3\b': ' dot M P 3',
        
        # Common abbreviations
        r'\betc\b': 'et cetera',
        r'\be\.g\.\b': 'for example',
        r'\bi\.e\.\b': 'that is',
    }
    
    result = text
    for pattern, replacement in tech_replacements.items():
        result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
    
    return result

def _preprocess_english_urls_and_special(text: str) -> str:
    """Handle URLs and special content for better pronunciation"""
    import re
    
    # URL handling
    text = re.sub(r'https?://', 'H T T P ', text)
    text = re.sub(r'www\.', 'w w w dot ', text)
    text = re.sub(r'\.com\b', ' dot com', text)
    text = re.sub(r'\.org\b', ' dot org', text)
    text = re.sub(r'\.net\b', ' dot net', text)
    
    # Email handling
    text = re.sub(r'@', ' at ', text)
    
    # Version numbers (e.g., v1.2.3 -> version 1 point 2 point 3)
    text = re.sub(r'v(\d+)\.(\d+)\.(\d+)', r'version \1 point \2 point \3', text)
    
    return text

def _preprocess_english_numbers(text: str) -> str:
    """Improve number and unit pronunciation in English"""
    import re
    
    # Percentage
    text = re.sub(r'(\d+)%', r'\1 percent', text)
    
    # Common units
    unit_replacements = {
        r'(\d+)\s*GB\b': r'\1 gigabytes',
        r'(\d+)\s*MB\b': r'\1 megabytes', 
        r'(\d+)\s*KB\b': r'\1 kilobytes',
        r'(\d+)\s*Hz\b': r'\1 hertz',
        r'(\d+)\s*kHz\b': r'\1 kilohertz',
        r'(\d+)\s*MHz\b': r'\1 megahertz',
        r'(\d+)\s*GHz\b': r'\1 gigahertz',
        r'(\d+)\s*ms\b': r'\1 milliseconds',
        r'(\d+)\s*sec\b': r'\1 seconds',
        r'(\d+)\s*min\b': r'\1 minutes',
    }
    
    for pattern, replacement in unit_replacements.items():
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    
    return text

def _get_best_english_voice(text: str) -> str:
    """Select the best English voice based on text content"""
    import re
    
    if not text:
        return "en-US-JennyNeural"  # Default
    
    text_lower = text.lower()
    
    # Technical content - use clear, articulate voices
    technical_patterns = [
        r'\b(?:api|url|http|json|xml|cpu|gpu|ram|programming|code|algorithm|database|server|network)\b',
        r'\b(?:software|hardware|technology|technical|system|application|development)\b',
        r'\b(?:error|exception|timeout|connection|authentication|configuration)\b',
        r'\.(?:com|org|net|edu|gov)\b',
        r'\d+\s*(?:gb|mb|kb|hz|khz|mhz|ghz|ms|sec|min|%)\b'
    ]
    
    is_technical = any(re.search(pattern, text_lower) for pattern in technical_patterns)
    
    if is_technical:
        # Use more professional, clear voices for technical content
        return "en-US-AriaNeural"  # Clear, professional
    
    # News/Information content - use news-style voices
    news_patterns = [
        r'\b(?:news|report|update|announcement|breaking|information)\b',
        r'\b(?:according|sources|officials|government|statement)\b'
    ]
    
    is_news = any(re.search(pattern, text_lower) for pattern in news_patterns)
    
    if is_news:
        return "en-US-DavisNeural"  # News anchor style
    
    # Conversational content - use friendly voices
    casual_patterns = [
        r'\b(?:hey|hi|hello|thanks|please|awesome|great|cool)\b',
        r'\b(?:let\'s|we\'ll|you\'ll|i\'ll|don\'t|won\'t|can\'t)\b'
    ]
    
    is_casual = any(re.search(pattern, text_lower) for pattern in casual_patterns)
    
    if is_casual:
        return "en-US-JennyNeural"  # Friendly, natural
    
    # Educational content - use clear teaching voices
    educational_patterns = [
        r'\b(?:learn|study|example|explain|understand|demonstrate|tutorial)\b',
        r'\b(?:first|second|third|next|then|finally|remember|important)\b'
    ]
    
    is_educational = any(re.search(pattern, text_lower) for pattern in educational_patterns)
    
    if is_educational:
        return "en-US-SaraNeural"  # Clear, educational
    
    # Default to Jenny for general content
    return "en-US-JennyNeural"

def _get_best_thai_voice(text: str) -> str:
    """Select the best Thai voice based on text content and context"""
    import re
    
    if not text:
        return "th-TH-NiwatNeural"  # Default male voice
    
    text_lower = text.lower()
    
    # Female indicators
    female_patterns = [
        r'\b(?:ดิฉัน|หนู|เธอ|เด็กผู้หญิง|ผู้หญิง|สาว|แม่|ยาย|ป้า|น้า|พี่สาว|น้องสาว)\b',
        r'\b(?:ค่ะ|คะ|จ้ะ|ค่า)\b',  # Female politeness particles
        r'\b(?:สวยงาม|เก่งมาก|น่ารัก|นุ่มนวล|อ่อนหวาน)\b'  # Typically feminine adjectives
    ]
    
    is_female_context = any(re.search(pattern, text) for pattern in female_patterns)
    
    if is_female_context:
        # Choose between available female Thai voices
        return "th-TH-AcharaNeural"  # Clear, bright female voice
    
    # Check for formal/official context
    formal_patterns = [
        r'\b(?:ขออนุญาต|เรียนท่าน|กราบเรียน|ด้วยความเคารพ|อย่างเป็นทางการ)\b',
        r'\b(?:การประชุม|รายงาน|แจ้งผล|ประกาศ|ข่าวประชาสัมพันธ์)\b'
    ]
    
    is_formal = any(re.search(pattern, text) for pattern in formal_patterns)
    
    if is_formal:
        return "th-TH-NiwatNeural"  # Professional male voice
    
    # Default male voice for general content
    return "th-TH-NiwatNeural"

def _get_best_lao_voice(text: str) -> str:
    """Select the best Lao voice based on text content and context"""
    import re
    
    if not text:
        return "lo-LA-ChanthavongNeural"  # Default voice
    
    # Check for female context indicators
    female_patterns = [
        r'\b(?:ຂ້ຳ|ເຮົາ|ຜູ້ຍິງ|ແມ່|ແມ່ບ້ານ|ປ້າ|ອາ|ພີ່ສາວ|ນ້ອງສາວ)\b',
        r'\b(?:ຄ້າ|ຄະ|ຈ້າ)\b',  # Female politeness particles in Lao
        r'\b(?:ງາມ|ສວຍ|ດີ|ອ່ອນໂຍນ)\b'  # Typically feminine descriptors
    ]
    
    is_female_context = any(re.search(pattern, text) for pattern in female_patterns)
    
    if is_female_context:
        # Use female Lao voice if available
        return "lo-LA-KeomanyNeural"  # Female Lao voice
    
    # Default to male/neutral voice
    return "lo-LA-ChanthavongNeural"

def _get_best_chinese_voice(text: str) -> str:
    """Select the best Chinese voice based on text content"""
    import re
    
    if not text:
        return "zh-CN-XiaoxiaoNeural"  # Default female voice
    
    # Check for male context indicators (更准确的男性检测)
    male_patterns = [
        r'(?:先生|男士|爸爸|爷爷|哥哥|弟弟|叔叔|舅舅|大叔|男生|男人)',
        r'(?:我是.*?工程师|我是.*?医生|我是.*?老师|我是.*?经理)',  # Self-introduction with male-dominated professions
        r'(?:本人|在下|鄙人)',  # More formal male self-references
        r'(?:先生.*?说|男士.*?表示|他.*?指出)'  # References to male speakers
    ]
    
    is_male_context = any(re.search(pattern, text) for pattern in male_patterns)
    
    if is_male_context:
        return "zh-CN-YunxiNeural"  # Male Chinese voice
    
    # Check for formal/news context (更精确的正式场合检测)
    formal_patterns = [
        r'(?:新闻报道|最新消息|据悉|据了解|据报道)',
        r'(?:官方.*?公告|政府.*?宣布|部门.*?通知)',
        r'(?:重要.*?通知|紧急.*?公告|正式.*?发布)',
        r'(?:会议.*?决定|领导.*?指示|专家.*?建议)'
    ]
    
    is_formal = any(re.search(pattern, text) for pattern in formal_patterns)
    
    if is_formal:
        return "zh-CN-XiaohanNeural"  # Professional female voice
    
    # Default sweet female voice for general content
    return "zh-CN-XiaoxiaoNeural"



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
        "tts_queue_mode": True,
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
    
    # If text is mostly English (contains mostly Latin characters), treat as English
    import re
    english_chars = len(re.findall(r'[A-Za-z]', text))
    total_chars = len(re.sub(r'\s', '', text))  # Exclude whitespace
    
    if total_chars > 0 and english_chars / total_chars > 0.7:  # If 70%+ is English
        print(f"🌍 Text appears to be mostly English ({english_chars}/{total_chars} chars), treating as English")
        return [(text, "en")]
    
    # Language detection patterns
    patterns = {
        # Lao script
        "lo": r"[\u0E80-\u0EFF]+",
        # Thai script  
        "th": r"[\u0E00-\u0E7F]+",
        # Explicit English (Latin letters, include digits/apostrophes/hyphen inside words)
        "en": r"[A-Za-z][A-Za-z0-9'’-]*",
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

        # Add the matched non-English text normally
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


def _compute_adaptive_speech_rate(text: str, target_duration: float) -> str:
    """คำนวณความเร็วเสียงที่เหมาะสมตามความยาวข้อความและเวลาเป้าหมาย"""
    if not text or target_duration <= 0:
        return "+0%"
    
    # ประมาณจำนวนคำและอักขระ
    text_length = len(text.strip())
    words = text.split()
    word_count = len(words)
    
    # ประมาณเวลาที่ต้องใช้ในการพูดตามภาษา
    if any('\u0E00' <= char <= '\u0E7F' for char in text):  # Thai
        # ภาษาไทย: ประมาณ 3-4 อักขระต่อวินาที
        estimated_duration = text_length / 3.5
    elif any('\u0E80' <= char <= '\u0EFF' for char in text):  # Lao
        # ภาษาลาว: คล้ายกับไทย
        estimated_duration = text_length / 3.5
    else:  # English หรือภาษาอื่น
        # ภาษาอังกฤษ: ประมาณ 150-200 คำต่อนาที = 2.5-3.3 คำต่อวินาที
        estimated_duration = word_count / 3.0
    
    # คำนวณ speed factor
    speed_factor = estimated_duration / target_duration
    
    # จำกัด speed factor ให้เป็นธรรมชาติ
    if speed_factor > 1.4:  # ข้อความยาวเกินไป
        speed_factor = 1.3  # เร่งเล็กน้อย
    elif speed_factor < 0.7:  # ข้อความสั้นเกินไป
        speed_factor = 0.8  # ชะลอเล็กน้อย
    else:
        # ปรับให้อยู่ในช่วงที่เป็นธรรมชาติ
        speed_factor = max(0.85, min(1.25, speed_factor))
    
    # แปลงเป็น rate string
    pct = (speed_factor - 1.0) * 100.0
    pct = max(-25.0, min(25.0, pct))  # จำกัดไว้ที่ ±25%
    sign = '+' if pct >= 0 else ''
    
    print(f"   🧮 Adaptive rate: text_len={text_length}, words={word_count}, estimated={estimated_duration:.2f}s, target={target_duration:.2f}s -> {sign}{pct:.0f}%")
    return f"{sign}{pct:.0f}%"

def _compute_speed_rates_from_words(word_times: list) -> list[str]:
    """คำนวณ speed rates จาก word timing ให้เป็นธรรมชาติมากขึ้น"""
    try:
        if not word_times or len(word_times) < 2:
            return []
        
        durations = []
        for wt in word_times:
            try:
                duration = max(0.03, float(wt.end) - float(wt.start))
                durations.append(duration)
            except Exception:
                continue
                
        if not durations:
            return []
            
        import statistics
        
        # ใช้ average แทน median เพื่อความเสถียร
        avg_dur = statistics.mean(durations)
        std_dur = statistics.stdev(durations) if len(durations) > 1 else 0
        
        # จำนวน bucket ที่เหมาะสม
        num_buckets = max(2, min(4, len(durations) // 4))  # ลดจำนวน bucket
        bucket_size = max(1, len(durations) // num_buckets)
        
        rates = []
        for i in range(0, len(durations), bucket_size):
            bucket = durations[i:i + bucket_size]
            if not bucket:
                continue
                
            bucket_avg = sum(bucket) / len(bucket)
            
            # คำนวณ factor แบบอนุรักษ์นิยมมากขึ้น
            deviation = (bucket_avg - avg_dur) / max(avg_dur, 0.1)
            
            # ปรับ factor ให้นุ่มนวลขึ้น
            if deviation > 0.2:  # ช้ากว่าปกติมาก - เร่งขึ้น
                factor = 1.3
            elif deviation > 0.1:  # ช้ากว่าปกติ - เร่งเล็กน้อย
                factor = 1.15
            elif deviation < -0.2:  # เร็วกว่าปกติมาก - ชะลอลง
                factor = 0.8
            elif deviation < -0.1:  # เร็วกว่าปกติ - ชะลอเล็กน้อย
                factor = 0.9
            else:  # ปกติ
                factor = 1.0
            
            # จำกัด factor ให้อยู่ในช่วงที่ปลอดภัย
            factor = max(0.75, min(1.35, factor))
            
            # แปลงเป็น Edge rate string
            pct = (factor - 1.0) * 100.0
            pct = max(-30.0, min(30.0, pct))  # จำกัดไว้ที่ ±30%
            sign = '+' if pct >= 0 else ''
            rates.append(f"{sign}{pct:.0f}%")
            
        return rates
    except Exception as e:
        print(f"Warning: Failed to compute speed rates: {e}")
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
            "lo": _get_best_lao_voice(text),      # Dynamic Lao voice selection
            "th": _get_best_thai_voice(text),     # Dynamic Thai voice selection
            "zh": _get_best_chinese_voice(text),  # Dynamic Chinese voice selection
            "ja": "ja-JP-NanjoNeural",
            "ko": "ko-KR-SunHiNeural",
            "vi": "vi-VN-HoaiMyNeural",
            "en": _get_best_english_voice(text),  # Dynamic English voice selection
            "es": "es-ES-ElviraNeural",
            "fr": "fr-FR-DeniseNeural",
            "de": "de-DE-KatjaNeural",
        }
    
    # Check if default_voice is already appropriate for the target language
    # If default_voice is already set to target language, use it directly
    if default_voice and any(lang in default_voice.lower() for lang in ["en-us", "th-th", "lo-la"]):
        print(f"🎯 Using provided default voice: {default_voice}")
        voice_mappings["en"] = default_voice  # Override English mapping with user's choice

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
                    # Preprocess chunk for better pronunciation
                    processed_chunk = _preprocess_text_for_tts(chunk, lang_code)
                    enhanced_text = f"[Character: {character_context}] {processed_chunk}" if character_context else processed_chunk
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
            # Preprocess text for better pronunciation
            processed_text = _preprocess_text_for_tts(seg_text, lang_code)
            enhanced_text = f"[Character: {character_context}] {processed_text}" if character_context else processed_text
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
    
    # If no specific language detected, use fallback (which should be user's target language)
    print(f"🎯 No specific language detected, using fallback voice: {fallback}")
    return fallback
    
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
    text = _preprocess_text_for_tts(text, target_language="auto")
    
    # Check for different language characters in both original and cleaned text
    has_lao_original = any('\u0E80' <= char <= '\u0EFF' for char in original_text)
    has_lao_cleaned = any('\u0E80' <= char <= '\u0EFF' for char in text)
    has_thai_original = any('\u0e00' <= char <= '\u0e7f' for char in original_text)
    has_thai_cleaned = any('\u0e00' <= char <= '\u0e7f' for char in text)
    has_english_original = any('A' <= char <= 'Z' or 'a' <= char <= 'z' for char in original_text)
    has_english_cleaned = any('A' <= char <= 'Z' or 'a' <= char <= 'z' for char in text)
    
    if text != original_text:
        print(f"   🧹 Cleaned text: '{original_text[:30]}...' -> '{text[:30]}...'")
        if has_lao_original and not has_lao_cleaned:
            print(f"   ⚠️ WARNING: Lao characters were removed during preprocessing!")
        elif has_lao_original and has_lao_cleaned:
            print(f"   ✅ Lao characters preserved during preprocessing")
        if has_thai_original and not has_thai_cleaned:
            print(f"   ⚠️ WARNING: Thai characters were removed during preprocessing!")
        elif has_thai_original and has_thai_cleaned:
            print(f"   ✅ Thai characters preserved during preprocessing")
        if has_english_original and not has_english_cleaned:
            print(f"   ⚠️ WARNING: English characters were removed during preprocessing!")
        elif has_english_original and has_english_cleaned:
            print(f"   ✅ English characters preserved during preprocessing")
    
    if not text.strip():
        print(f"   ⚠️ Text became empty after preprocessing, creating silent audio")
        import wave
        import array
        with wave.open(out_path, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)  # 16-bit PCM
            wf.setframerate(16000)
            silent = array.array('h', [0] * 16000)  # 1 second silence
            wf.writeframes(silent.tobytes())
        return

    # Check cache first
    print(f"🔍 Checking cache for: '{text[:50]}...' with voice: {voice}")
    
    # Check if text contains different language characters
    has_thai = any('\u0e00' <= char <= '\u0e7f' for char in text)
    has_lao = any('\u0E80' <= char <= '\u0EFF' for char in text)
    has_english = any('A' <= char <= 'Z' or 'a' <= char <= 'z' for char in text)
    
    if has_thai:
        print(f"   🇹🇭 Thai text detected in: '{text[:50]}...'")
    if has_lao:
        print(f"   🇱🇦 Lao text detected in: '{text[:50]}...'")
    if has_english:
        print(f"   🇺🇸 English text detected in: '{text[:50]}...'")
    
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
        """แปลง speed factor เป็น Edge TTS rate string แบบอนุรักษ์นิยม"""
        # จำกัด factor ให้อยู่ในช่วงที่ปลอดภัยก่อน
        clamped_factor = max(0.75, min(1.35, factor))
        
        # แปลงเป็น percentage แบบอนุรักษ์นิยม
        pct = (clamped_factor - 1.0) * 100.0
        pct = max(-30.0, min(30.0, pct))  # จำกัดไว้ที่ ±30%
        
        sign = '+' if pct >= 0 else ''
        
        print(f"   🎛️ Speed adjustment: factor {factor:.2f} -> clamped {clamped_factor:.2f} -> rate {sign}{pct:.0f}%")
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
        # Ensure speed_rates always defined (fix UnboundLocal for code paths without speaker profile)
        speed_rates: list[str] = []
        if speaker_profiles and seg.base.speaker in speaker_profiles:
            profile = speaker_profiles[seg.base.speaker]
            voice_type = getattr(profile, 'voice_type', None)
            gender = getattr(profile, 'gender', 'unknown')
            age_group = getattr(profile, 'age_group', 'unknown')
            if voice_type:
                character_context = f"{voice_type.value}, {gender}, {age_group}"
        
            # Build speed rates from ASR word timings for natural pacing
            try:
                if seg.base.words and len(seg.base.words) >= 2:
                    speed_rates = _compute_speed_rates_from_words(seg.base.words)
            except Exception:
                speed_rates = []

            # Choose synthesis method based on mixed language setting
        try:
            print(f"   🚀 Starting TTS synthesis...")
            
            # ใช้ adaptive speech rate ถ้าไม่มี speed_rates จาก word timing
            initial_rate = None
            if not speed_rates:
                initial_rate = _compute_adaptive_speech_rate(seg.translated_text or "", target_dur)
                print(f"   🎯 Using adaptive rate: {initial_rate}")
            
            if enable_mixed_language:
                print(f"   🌐 Mixed language mode enabled")
                await _synthesize_mixed_language_text(
                    seg.translated_text or "",
                    voice_default,
                    str(raw),
                    character_context=character_context,
                    rate=initial_rate,
                    speed_rates=speed_rates if speed_rates else None,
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
        use_queue_mode = bool(config.get("tts_queue_mode", True))
        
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
        
        if use_queue_mode:
            # Process via explicit queue to stabilize under rate limits
            queue: asyncio.Queue[TranslatedSegment] = asyncio.Queue()
            for s in segments:
                await queue.put(s)
            
            async def worker(worker_id: int):
                while True:
                    try:
                        seg = await asyncio.wait_for(queue.get(), timeout=1.0)
                    except asyncio.TimeoutError:
                        return
                    try:
                        await _guarded(seg)
                    finally:
                        queue.task_done()
                        print(f"   👷 Worker {worker_id} done seg {seg.base.segment_id}")
            
            num_workers = max(1, int(conservative_concurrency))
            workers = [asyncio.create_task(worker(i)) for i in range(num_workers)]
            await queue.join()
            for w in workers:
                w.cancel()
            await asyncio.gather(*workers, return_exceptions=True)
        else:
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
        print(f"   Asset {i+1}: {Path(asset.path).name} [{asset.start_time:.2f}s - {asset.end_time:.2f}s]")

    # 🔧 AUDIO VALIDATION AND FIXING PHASE
    print("\n" + "="*60)
    print("🔧 AUDIO VALIDATION AND FIXING")
    print("="*60)
    
    try:
        # Validate and fix all TTS audio files
        validated_assets, validation_report = validate_tts_batch(segments, assets, work_dir)
        
        print(f"🔍 Validation Results:")
        print(f"   ✅ Valid audio files: {validation_report['valid_audio']}")
        print(f"   🔧 Fixed audio files: {validation_report['fixed_audio']}")
        print(f"   ❌ Failed audio files: {validation_report['failed_audio']}")
        
        if validation_report['issues_found']:
            print(f"   ⚠️ Issues found: {len(set(validation_report['issues_found']))}")
            for issue in set(validation_report['issues_found'][:5]):  # Show first 5 unique issues
                print(f"      • {issue}")
        
        # Use validated assets
        assets = validated_assets
        
        print(f"   📦 Final validated assets: {len(assets)}")
        
    except Exception as e:
        print(f"❌ Audio validation failed: {e}")
        print("   🔄 Continuing with original assets...")
        import traceback
        traceback.print_exc()

    return assets


def synthesize_segments_enhanced(
    segments: list[TranslatedSegment],
    voice_default: str,
    work_dir: Path,
    on_segment: SegmentCallback = None,
    enable_mixed_language: bool = True,
    speaker_profiles: dict = None,
    max_concurrency: int = 4,
    engine: str = "edge_tts",  # "edge_tts", "gemini_tts", หรือ "victor"
    enable_rvc: bool = False,
    rvc_model: str = None,
    rvc_transpose: int = 0,
    rvc_index_ratio: float = 0.75,
    api_key: str = None  # สำหรับ Gemini TTS
) -> list[AudioAsset]:
    """
    สร้างเสียงจาก segments ด้วย TTS engine ที่เลือก
    
    Args:
        segments: รายการ TranslatedSegment
        voice_default: เสียงเริ่มต้น
        work_dir: โฟลเดอร์ทำงาน
        on_segment: callback สำหรับแต่ละ segment
        enable_mixed_language: เปิดใช้งานหลายภาษา
        speaker_profiles: โปรไฟล์ลำโพง
        max_concurrency: จำนวน concurrent requests สูงสุด
        engine: TTS engine ที่ใช้ ("edge_tts", "gemini_tts", หรือ "victor")
        enable_rvc: เปิดใช้ RVC (เฉพาะ victor)
        rvc_model: โมเดล RVC
        rvc_transpose: การขยับ pitch
        rvc_index_ratio: อัตราส่วน index
        api_key: API key สำหรับ Gemini TTS
        
    Returns:
        list[AudioAsset]: รายการไฟล์เสียงที่สร้างแล้ว
    """
    print(f"🎵 TTS Engine: {engine.upper()}")
    
    if engine == "gemini_tts":
        print("🧠 Using Gemini native TTS engine")
        if not api_key:
            print("⚠️ No API key provided for Gemini TTS, falling back to Edge TTS")
            engine = "edge_tts"
        else:
            try:
                from .gemini_tts import GeminiTTS
                
                # สร้าง GeminiTTS instance
                gemini_tts = GeminiTTS(api_key=api_key)
                
                # กำหนดภาษาเป้าหมาย (อนุมานจาก voice_default หรือใช้ default)
                target_language = "th"  # default
                if "en-" in voice_default:
                    target_language = "en"
                elif "zh-" in voice_default:
                    target_language = "zh"
                elif "ja-" in voice_default:
                    target_language = "ja"
                elif "ko-" in voice_default:
                    target_language = "ko"
                
                # ใช้ async function
                async def run_gemini():
                    return await gemini_tts.synthesize_segments(
                        segments=segments,
                        target_language=target_language,
                        work_dir=work_dir,
                        speaker_profiles=speaker_profiles,
                        on_segment=on_segment
                    )
                
                # รัน async function
                try:
                    loop = asyncio.get_event_loop()
                    if loop.is_running():
                        # ถ้า loop กำลังรันอยู่ ใช้ thread pool
                        import concurrent.futures
                        with concurrent.futures.ThreadPoolExecutor() as executor:
                            future = executor.submit(lambda: asyncio.run(run_gemini()))
                            return future.result(timeout=300)
                    else:
                        return loop.run_until_complete(run_gemini())
                except Exception as e:
                    print(f"❌ Gemini TTS failed: {e}")
                    print("🔄 Falling back to Edge TTS...")
                    engine = "edge_tts"  # Fallback to Edge TTS
                    
            except ImportError as e:
                print(f"❌ Gemini TTS not available: {e}")
                print("🔄 Falling back to Edge TTS...")
                engine = "edge_tts"
    
    if engine == "victor":
        print("🚀 Using TTS-VICTOR engine (with anti-rate-limiting)")
        if enable_rvc and rvc_model:
            print(f"🎭 RVC enabled with model: {rvc_model}")
        
        # แปลง voice_default เป็น VoiceType (simplified)
        from ..voice.voice_type import VoiceType
        voice_obj = VoiceType(
            name=voice_default,
            language="thai" if "th-TH" in voice_default else "english",
            gender="female" if "female" in voice_default.lower() or "Neural" in voice_default else "male",
            speed=1.0
        )
        
        # ใช้ TTS-VICTOR
        async def run_victor():
            return await synthesize_segments_victor(
                segments=segments,
                voice=voice_obj,
                output_dir=work_dir,
                progress_callback=on_segment,
                enable_rvc=enable_rvc,
                rvc_model=rvc_model,
                rvc_transpose=rvc_transpose,
                rvc_index_ratio=rvc_index_ratio
            )
        
        # รัน async function
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # ถ้า loop กำลังรันอยู่ ใช้ thread pool
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(lambda: asyncio.run(run_victor()))
                    return future.result(timeout=300)
            else:
                return loop.run_until_complete(run_victor())
        except Exception as e:
            print(f"❌ TTS-VICTOR failed: {e}")
            print("🔄 Falling back to Edge TTS...")
            # Fallback ไปใช้ Edge TTS
            return synthesize_segments_edge(
                segments=segments,
                voice_default=voice_default,
                work_dir=work_dir,
                on_segment=on_segment,
                enable_mixed_language=enable_mixed_language,
                speaker_profiles=speaker_profiles,
                max_concurrency=max_concurrency
            )
    else:
        print("📱 Using Edge TTS engine (with rate limiting)")
        return synthesize_segments_edge(
            segments=segments,
            voice_default=voice_default,
            work_dir=work_dir,
            on_segment=on_segment,
            enable_mixed_language=enable_mixed_language,
            speaker_profiles=speaker_profiles,
            max_concurrency=max_concurrency
        )


def get_tts_engine_status() -> dict:
    """
    ดึงสถานะของ TTS engines ที่มีอยู่
    
    Returns:
        dict: สถานะของแต่ละ engine
    """
    status = {
        "edge_tts": {"available": False, "status": "checking..."},
        "victor": {"available": False, "status": "checking...", "rvc_models": []}
    }
    
    # ตรวจสอบ Edge TTS
    try:
        import edge_tts
        status["edge_tts"]["available"] = True
        status["edge_tts"]["status"] = "ready"
    except ImportError:
        status["edge_tts"]["status"] = "not installed"
    
    # ตรวจสอบ TTS-VICTOR
    try:
        bridge = get_victor_bridge()
        victor_status = bridge.get_system_status()
        status["victor"]["available"] = victor_status["tts_available"]
        status["victor"]["rvc_available"] = victor_status["rvc_available"]
        status["victor"]["device"] = victor_status["device"]
        status["victor"]["rvc_models"] = bridge.get_available_models()
        status["victor"]["status"] = "ready" if victor_status["tts_available"] else "tts not available"
    except Exception as e:
        status["victor"]["status"] = f"error: {str(e)}"
    
    return status
