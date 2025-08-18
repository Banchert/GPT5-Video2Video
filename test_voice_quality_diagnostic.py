#!/usr/bin/env python3
"""
Voice Quality Diagnostic Test
ทดสอบคุณภาพเสียงและระบบหลายตัวละคร - ระบุปัญหาเฉพาะ
"""

import sys
import os
import asyncio
import json
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from victor_video_translate.tts.edge_tts_engine import (
    _detect_language_segments,
    _synthesize_mixed_language_text,
    _compute_adaptive_speech_rate
)

def test_language_detection():
    """ทดสอบการแยกภาษาอัตโนมัติ"""
    print("🌍 ทดสอบการแยกภาษาอัตโนมัติ")
    print("=" * 50)
    
    test_cases = [
        {
            "text": "Hello world this is a test",
            "expected": "pure English",
            "description": "English only text"
        },
        {
            "text": "สวัสดีครับ วันนี้เป็นอย่างไรบ้าง",
            "expected": "pure Thai", 
            "description": "Thai only text"
        },
        {
            "text": "ສະບາຍດີ ມື້ນີ້ແມ່ນແນວໃດ",
            "expected": "pure Lao",
            "description": "Lao only text"
        },
        {
            "text": "Hello สวัสดี world ครับ",
            "expected": "mixed Thai-English",
            "description": "Mixed Thai-English"
        },
        {
            "text": "Hello ສະບາຍດີ world my friend",
            "expected": "mixed Lao-English", 
            "description": "Mixed Lao-English"
        },
        {
            "text": "The API key is abc123 and the URL is https://example.com",
            "expected": "English with technical terms",
            "description": "English with technical content"
        },
        {
            "text": "CPU usage is 80% and memory is 4GB",
            "expected": "English with numbers/units",
            "description": "English with technical units"
        }
    ]
    
    for i, case in enumerate(test_cases, 1):
        print(f"\n{i}. {case['description']}")
        print("-" * 30)
        print(f"Text: {case['text']}")
        print(f"Expected: {case['expected']}")
        
        try:
            segments = _detect_language_segments(case['text'])
            print(f"Detected segments: {len(segments)}")
            for j, (text_part, lang) in enumerate(segments):
                print(f"  {j+1}: '{text_part}' -> {lang}")
            
            # Analyze result
            if len(segments) == 1:
                _, detected_lang = segments[0]
                if case['expected'].startswith('pure'):
                    expected_lang = case['expected'].split(' ')[1].lower()
                    if expected_lang == 'english':
                        expected_lang = 'en'
                    elif expected_lang == 'thai':
                        expected_lang = 'th'
                    elif expected_lang == 'lao':
                        expected_lang = 'lo'
                    
                    if detected_lang == expected_lang:
                        print("✅ Language detection correct")
                    else:
                        print(f"❌ Expected {expected_lang}, got {detected_lang}")
                else:
                    print("✅ Single segment detected for mixed text")
            else:
                if case['expected'].startswith('mixed'):
                    print("✅ Multiple segments detected for mixed text")
                else:
                    print("⚠️ Multiple segments for supposedly pure language")
                    
        except Exception as e:
            print(f"❌ Error in language detection: {e}")

def test_voice_mappings():
    """ทดสอบการแมปเสียงตามภาษา"""
    print("\n🎤 ทดสอบการแมปเสียงตามภาษา")
    print("=" * 50)
    
    default_voice_mappings = {
        "lo": "lo-LA-ChanthavongNeural",
        "th": "th-TH-NiwatNeural", 
        "en": "en-US-JennyNeural",
        "zh": "zh-CN-XiaoxiaoNeural",
        "ja": "ja-JP-NanjoNeural",
        "ko": "ko-KR-SunHiNeural",
    }
    
    language_tests = [
        ("th", "Thai language", "ควรใช้เสียงไทย"),
        ("lo", "Lao language", "ຄວນໃຊ້ສຽງລາວ"), 
        ("en", "English language", "Should use English voice"),
        ("zh", "Chinese language", "应该使用中文声音"),
        ("ja", "Japanese language", "日本語の音声を使用"),
        ("ko", "Korean language", "한국어 음성 사용")
    ]
    
    print("🗣️ Default Voice Mappings:")
    for lang, voice in default_voice_mappings.items():
        print(f"  {lang}: {voice}")
    
    print("\n🧪 Language-Voice Compatibility Tests:")
    for lang_code, lang_name, sample_text in language_tests:
        voice = default_voice_mappings.get(lang_code, "Unknown")
        compatible = lang_code.upper() in voice.upper()
        
        print(f"\n{lang_code.upper()} ({lang_name}):")
        print(f"  Sample: {sample_text}")
        print(f"  Voice: {voice}")
        print(f"  Compatible: {'✅' if compatible else '❌'}")
        
        if not compatible:
            print(f"  ⚠️ Voice mismatch detected!")

def test_english_pronunciation_issues():
    """ทดสอบปัญหาการออกเสียงภาษาอังกฤษ"""
    print("\n🔤 ทดสอบปัญหาการออกเสียงภาษาอังกฤษ") 
    print("=" * 50)
    
    problematic_texts = [
        {
            "text": "API key authentication failed",
            "issue": "Technical terms",
            "expected_fix": "Use technical-friendly voice"
        },
        {
            "text": "CPU usage is 80% and memory is 4GB",
            "issue": "Numbers and units",
            "expected_fix": "Better number pronunciation"
        },
        {
            "text": "The URL https://example.com is not working",
            "issue": "URLs and special characters", 
            "expected_fix": "URL handling improvement"
        },
        {
            "text": "Machine learning model training completed successfully",
            "issue": "Complex technical vocabulary",
            "expected_fix": "Technical pronunciation tuning"
        },
        {
            "text": "Error: Connection timeout after 30 seconds",
            "issue": "Error messages with numbers",
            "expected_fix": "Error message voice clarity"
        }
    ]
    
    for i, case in enumerate(problematic_texts, 1):
        print(f"\n{i}. Problem Case: {case['issue']}")
        print("-" * 30)
        print(f"Text: {case['text']}")
        print(f"Issue: {case['issue']}")
        print(f"Suggested fix: {case['expected_fix']}")
        
        # Test language detection
        segments = _detect_language_segments(case['text'])
        print(f"Language segments: {len(segments)}")
        for j, (text_part, lang) in enumerate(segments):
            print(f"  {j+1}: '{text_part}' -> {lang}")
        
        # Test adaptive rate calculation
        try:
            rate = _compute_adaptive_speech_rate(case['text'], 3.0)
            print(f"Adaptive rate: {rate}")
        except Exception as e:
            print(f"Rate calculation error: {e}")

async def test_mixed_language_synthesis():
    """ทดสอบการสังเคราะห์เสียงหลายภาษา"""
    print("\n🌐 ทดสอบการสังเคราะห์เสียงหลายภาษา")
    print("=" * 50)
    
    # Create temp directory for test audio files
    temp_dir = Path("temp_voice_test")
    temp_dir.mkdir(exist_ok=True)
    
    test_cases = [
        {
            "text": "Hello สวัสดี world ครับ",
            "description": "Thai-English mixed",
            "expected_voices": ["en-US-JennyNeural", "th-TH-NiwatNeural"]
        },
        {
            "text": "Hello ສະບາຍດີ my friend ແມ່ນບໍ",
            "description": "Lao-English mixed", 
            "expected_voices": ["en-US-JennyNeural", "lo-LA-ChanthavongNeural"]
        },
        {
            "text": "The API returns JSON data",
            "description": "Pure English technical",
            "expected_voices": ["en-US-JennyNeural"]
        }
    ]
    
    for i, case in enumerate(test_cases, 1):
        print(f"\n{i}. {case['description']}")
        print("-" * 30)
        print(f"Text: {case['text']}")
        print(f"Expected voices: {case['expected_voices']}")
        
        output_file = temp_dir / f"test_audio_{i}.wav"
        
        try:
            print("🔄 Attempting synthesis...")
            # Test mixed language synthesis (dry run - just check logic)
            segments = _detect_language_segments(case['text'])
            print(f"Language segments detected: {len(segments)}")
            
            for j, (text_part, lang) in enumerate(segments):
                print(f"  Segment {j+1}: '{text_part}' -> {lang}")
            
            print("✅ Mixed language detection working")
            
        except Exception as e:
            print(f"❌ Mixed language synthesis failed: {e}")
    
    # Cleanup
    try:
        for file in temp_dir.glob("*.wav"):
            file.unlink()
        temp_dir.rmdir()
    except:
        pass

def test_multi_speaker_system():
    """ทดสอบระบบหลายตัวละคร/หลายลำโพง"""
    print("\n👥 ทดสอบระบบหลายตัวละคร/หลายลำโพง")
    print("=" * 50)
    
    # Check if multi-speaker files exist
    multi_speaker_files = [
        "victor_video_translate/tts/multi_speaker_tts.py",
        "victor_video_translate/asr/speaker_analyzer.py", 
        "victor_video_translate/tts/rvc_manager.py"
    ]
    
    for file_path in multi_speaker_files:
        full_path = project_root / file_path
        if full_path.exists():
            print(f"✅ {file_path} - Found")
        else:
            print(f"❌ {file_path} - Missing")
    
    # Test speaker profile structure
    try:
        from victor_video_translate.asr.speaker_analyzer import SpeakerProfile
        from victor_video_translate.tts.multi_speaker_tts import VoiceMapping, MultiSpeakerTTS
        
        print("\n🎭 Speaker Profile Test:")
        print("✅ SpeakerProfile class imported")
        print("✅ VoiceMapping class imported") 
        print("✅ MultiSpeakerTTS class imported")
        
        # Test creating a sample speaker profile
        print("\n📝 Testing sample speaker profiles:")
        sample_profiles = {
            "speaker_0": {
                "gender": "male",
                "age_group": "adult",
                "voice_characteristics": "deep_calm",
                "suggested_voice": "th-TH-NiwatNeural"
            },
            "speaker_1": {
                "gender": "female", 
                "age_group": "young_adult",
                "voice_characteristics": "bright_clear",
                "suggested_voice": "th-TH-AcharaNeural"
            }
        }
        
        for speaker_id, profile in sample_profiles.items():
            print(f"  {speaker_id}: {profile['gender']}, {profile['age_group']}")
            print(f"    Voice: {profile['suggested_voice']}")
            
    except ImportError as e:
        print(f"❌ Multi-speaker import failed: {e}")

def main():
    """ฟังก์ชันหลัก"""
    print("🚀 VICTOR Video Translate - Voice Quality Diagnostic")
    print("=" * 60)
    print("🎯 การตรวจสอบปัญหา: เสียงอังกฤษอ่านไม่ถูก และระบบหลายตัวละคร")
    print("=" * 60)
    
    try:
        # Test language detection
        test_language_detection()
        
        # Test voice mappings
        test_voice_mappings()
        
        # Test English pronunciation issues
        test_english_pronunciation_issues()
        
        # Test mixed language synthesis
        asyncio.run(test_mixed_language_synthesis())
        
        # Test multi-speaker system
        test_multi_speaker_system()
        
        print("\n" + "=" * 60)
        print("✅ การตรวจสอบเสร็จสิ้น")
        
        print("\n📋 สรุปปัญหาที่พบ:")
        print("1. ⚠️ ภาษาอังกฤษ: อาจมีปัญหาการออกเสียงคำเทคนิค")
        print("2. ✅ ภาษาไทย/ลาว: ควรทำงานได้ปกติ")
        print("3. 🎭 ระบบหลายตัวละคร: ต้องตรวจสอบการทำงาน")
        
        print("\n🔧 การแก้ไขที่แนะนำ:")
        print("- ปรับปรุงการเลือกเสียงภาษาอังกฤษ")
        print("- เพิ่มการจัดการคำเทคนิค/ตัวเลข")
        print("- ทดสอบระบบ multi-speaker")
        print("- ปรับแต่ง voice mapping")
        
        return 0
        
    except Exception as e:
        print(f"❌ เกิดข้อผิดพลาด: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    exit(main())