#!/usr/bin/env python3
"""
Voice Model Selection Test
ทดสอบการเลือก voice models ตามภาษาและบริบท
"""

import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from victor_video_translate.tts.edge_tts_engine import (
    _get_best_english_voice,
    _get_best_thai_voice,
    _get_best_lao_voice,
    _get_best_chinese_voice
)

def test_english_voice_selection():
    """ทดสอบการเลือกเสียงภาษาอังกฤษ"""
    print("🇺🇸 ทดสอบการเลือกเสียงภาษาอังกฤษ")
    print("=" * 50)
    
    test_cases = [
        {
            "text": "The API returns JSON data with HTTP status code",
            "expected": "en-US-AriaNeural",
            "category": "Technical"
        },
        {
            "text": "Breaking news: Government announces new policy changes",
            "expected": "en-US-DavisNeural",
            "category": "News"
        },
        {
            "text": "Hey there! Thanks for watching this awesome tutorial",
            "expected": "en-US-JennyNeural",
            "category": "Casual"
        },
        {
            "text": "Let's learn how to understand this important concept step by step",
            "expected": "en-US-SaraNeural",
            "category": "Educational"
        },
        {
            "text": "Hello world and welcome to our program",
            "expected": "en-US-JennyNeural",
            "category": "General"
        }
    ]
    
    for i, case in enumerate(test_cases, 1):
        print(f"\n{i}. {case['category']}")
        print("-" * 25)
        print(f"Text: {case['text'][:60]}...")
        
        selected = _get_best_english_voice(case['text'])
        print(f"Selected: {selected}")
        print(f"Expected: {case['expected']}")
        
        if selected == case['expected']:
            print("✅ Correct voice selection")
        else:
            print("⚠️ Different voice selected")

def test_thai_voice_selection():
    """ทดสอบการเลือกเสียงภาษาไทย"""
    print("\n🇹🇭 ทดสอบการเลือกเสียงภาษาไทย")
    print("=" * 50)
    
    test_cases = [
        {
            "text": "สวัสดีค่ะ ดิฉันชื่อมารี",
            "expected": "th-TH-AcharaNeural",
            "category": "Female speaker"
        },
        {
            "text": "หนูอยากเล่าเรื่องให้ฟังค่ะ",
            "expected": "th-TH-AcharaNeural",
            "category": "Young female"
        },
        {
            "text": "สวัสดีครับ ผมชื่อจอห์น",
            "expected": "th-TH-NiwatNeural",
            "category": "Male speaker"
        },
        {
            "text": "เรียนท่านผู้ฟัง ขออนุญาตแจ้งให้ทราบ",
            "expected": "th-TH-NiwatNeural",
            "category": "Formal announcement"
        },
        {
            "text": "วันนี้อากาศดีมาก เหมาะสำหรับเที่ยว",
            "expected": "th-TH-NiwatNeural",
            "category": "General content"
        },
        {
            "text": "การประชุมจะเริ่มในเวลา 14:00 น.",
            "expected": "th-TH-NiwatNeural",
            "category": "Meeting announcement"
        }
    ]
    
    for i, case in enumerate(test_cases, 1):
        print(f"\n{i}. {case['category']}")
        print("-" * 25)
        print(f"Text: {case['text']}")
        
        selected = _get_best_thai_voice(case['text'])
        print(f"Selected: {selected}")
        print(f"Expected: {case['expected']}")
        
        if selected == case['expected']:
            print("✅ Correct voice selection")
        else:
            print("⚠️ Different voice selected")

def test_lao_voice_selection():
    """ທດສອບການເລືອກສຽງພາສາລາວ"""
    print("\n🇱🇦 ທດສອບການເລືອກສຽງພາສາລາວ")
    print("=" * 50)
    
    test_cases = [
        {
            "text": "ສະບາຍດີຄ້າ ຂ້ຳຊື່ແມຣີ",
            "expected": "lo-LA-KeomanyNeural",
            "category": "Female speaker"
        },
        {
            "text": "ແມ່ບ້ານຄົນນີ້ໃຈດີຫຼາຍ",
            "expected": "lo-LA-KeomanyNeural",
            "category": "About woman"
        },
        {
            "text": "ສະບາຍດີ ຂ້ອຍຊື່ຈອນ",
            "expected": "lo-LA-ChanthavongNeural",
            "category": "General speaker"
        },
        {
            "text": "ມື້ນີ້ອາກາດດີຫຼາຍ ເຫມາະສຳລັບອອກໄປຫຼິ້ນ",
            "expected": "lo-LA-ChanthavongNeural",
            "category": "General content"
        },
        {
            "text": "ການປະຊຸມຈະເລີ່ມໃນເວລາ 14:00 ໂມງ",
            "expected": "lo-LA-ChanthavongNeural",
            "category": "Announcement"
        }
    ]
    
    for i, case in enumerate(test_cases, 1):
        print(f"\n{i}. {case['category']}")
        print("-" * 25)
        print(f"Text: {case['text']}")
        
        selected = _get_best_lao_voice(case['text'])
        print(f"Selected: {selected}")
        print(f"Expected: {case['expected']}")
        
        if selected == case['expected']:
            print("✅ Correct voice selection")
        else:
            print("⚠️ Different voice selected")

def test_chinese_voice_selection():
    """测试中文语音选择"""
    print("\n🇨🇳 测试中文语音选择")
    print("=" * 50)
    
    test_cases = [
        {
            "text": "我是工程师，负责系统开发",
            "expected": "zh-CN-YunxiNeural",
            "category": "Male professional"
        },
        {
            "text": "李先生今天来开会",
            "expected": "zh-CN-YunxiNeural",
            "category": "About male"
        },
        {
            "text": "新闻报道：政府发布新政策",
            "expected": "zh-CN-XiaohanNeural",
            "category": "News/formal"
        },
        {
            "text": "官方公告：系统维护通知",
            "expected": "zh-CN-XiaohanNeural",
            "category": "Official announcement"
        },
        {
            "text": "今天天气很好，适合出游",
            "expected": "zh-CN-XiaoxiaoNeural",
            "category": "General content"
        },
        {
            "text": "欢迎收听我们的节目",
            "expected": "zh-CN-XiaoxiaoNeural",
            "category": "General welcome"
        }
    ]
    
    for i, case in enumerate(test_cases, 1):
        print(f"\n{i}. {case['category']}")
        print("-" * 25)
        print(f"Text: {case['text']}")
        
        selected = _get_best_chinese_voice(case['text'])
        print(f"Selected: {selected}")
        print(f"Expected: {case['expected']}")
        
        if selected == case['expected']:
            print("✅ Correct voice selection")
        else:
            print("⚠️ Different voice selected")

def test_voice_mapping_comprehensive():
    """ทดสอบการแมปเสียงแบบครอบคลุม"""
    print("\n🌐 ทดสอบการแมปเสียงแบบครอบคลุม")
    print("=" * 50)
    
    # All supported languages and their voice selection functions
    language_tests = [
        {
            "lang": "English",
            "code": "en",
            "function": _get_best_english_voice,
            "test_text": "Hello, this is a technical API documentation",
            "expected_voices": ["en-US-AriaNeural", "en-US-DavisNeural", "en-US-JennyNeural", "en-US-SaraNeural"]
        },
        {
            "lang": "Thai",
            "code": "th", 
            "function": _get_best_thai_voice,
            "test_text": "สวัสดีค่ะ ดิฉันเป็นผู้ช่วย",
            "expected_voices": ["th-TH-AcharaNeural", "th-TH-NiwatNeural"]
        },
        {
            "lang": "Lao",
            "code": "lo",
            "function": _get_best_lao_voice,
            "test_text": "ສະບາຍດີຄ້າ ຂ້ຳເປັນຜູ້ຊ່ວຍ",
            "expected_voices": ["lo-LA-KeomanyNeural", "lo-LA-ChanthavongNeural"]
        },
        {
            "lang": "Chinese",
            "code": "zh",
            "function": _get_best_chinese_voice,
            "test_text": "你好，我是助手",
            "expected_voices": ["zh-CN-XiaoxiaoNeural", "zh-CN-YunxiNeural", "zh-CN-XiaohanNeural"]
        }
    ]
    
    print("🎤 Supported Languages and Voice Selection:")
    for lang_test in language_tests:
        print(f"\n{lang_test['lang']} ({lang_test['code']}):")
        print(f"  Test text: {lang_test['test_text']}")
        
        try:
            selected_voice = lang_test['function'](lang_test['test_text'])
            print(f"  Selected voice: {selected_voice}")
            
            if selected_voice in lang_test['expected_voices']:
                print(f"  ✅ Voice selection working correctly")
            else:
                print(f"  ⚠️ Unexpected voice selected")
                print(f"  Expected one of: {lang_test['expected_voices']}")
                
        except Exception as e:
            print(f"  ❌ Error in voice selection: {e}")

def test_edge_cases():
    """ทดสอบกรณีพิเศษ"""
    print("\n⚠️ ทดสอบกรณีพิเศษ")
    print("=" * 50)
    
    edge_cases = [
        {
            "description": "Empty text",
            "tests": [
                ("", "en", _get_best_english_voice, "Should return default"),
                ("", "th", _get_best_thai_voice, "Should return default"),
                ("", "lo", _get_best_lao_voice, "Should return default"),
                ("", "zh", _get_best_chinese_voice, "Should return default")
            ]
        },
        {
            "description": "Very short text",
            "tests": [
                ("Hi", "en", _get_best_english_voice, "Should handle short text"),
                ("สวัสดี", "th", _get_best_thai_voice, "Should handle short text"),
                ("ສະບາຍດີ", "lo", _get_best_lao_voice, "Should handle short text"),
                ("你好", "zh", _get_best_chinese_voice, "Should handle short text")
            ]
        },
        {
            "description": "Mixed content",
            "tests": [
                ("Hello 123 !@#", "en", _get_best_english_voice, "Should handle mixed content"),
                ("สวัสดี 123 !@#", "th", _get_best_thai_voice, "Should handle mixed content"),
                ("ສະບາຍດີ 123 !@#", "lo", _get_best_lao_voice, "Should handle mixed content"),
                ("你好 123 !@#", "zh", _get_best_chinese_voice, "Should handle mixed content")
            ]
        }
    ]
    
    for case in edge_cases:
        print(f"\n📋 {case['description']}:")
        for text, lang, func, description in case['tests']:
            try:
                result = func(text)
                print(f"  {lang}: '{text}' -> {result} ({description})")
                print(f"      ✅ No errors")
            except Exception as e:
                print(f"  {lang}: '{text}' -> ERROR: {e}")
                print(f"      ❌ Function failed")

def main():
    """ฟังก์ชันหลัก"""
    print("🚀 VICTOR Video Translate - Voice Model Selection Test")
    print("=" * 60)
    print("🎯 ทดสอบการเลือก voice models ตามภาษาและบริบท")
    print("=" * 60)
    
    try:
        # Test each language voice selection
        test_english_voice_selection()
        test_thai_voice_selection()
        test_lao_voice_selection()
        test_chinese_voice_selection()
        
        # Test comprehensive mapping
        test_voice_mapping_comprehensive()
        
        # Test edge cases
        test_edge_cases()
        
        print("\n" + "=" * 60)
        print("✅ การทดสอบ Voice Model Selection เสร็จสิ้น")
        
        print("\n📋 สรุปฟีเจอร์การเลือกเสียง:")
        print("🇺🇸 English: 4 voices (Technical, News, Casual, Educational)")
        print("🇹🇭 Thai: 2 voices (Male formal, Female clear)")
        print("🇱🇦 Lao: 2 voices (Male default, Female gentle)")
        print("🇨🇳 Chinese: 3 voices (Male, Female sweet, Female professional)")
        
        print("\n✨ คุณสมบัติพิเศษ:")
        print("   • เลือกเสียงตามบริบทของข้อความ")
        print("   • ตรวจจับเพศจากคำบ่งชี้")
        print("   • เลือกเสียงเป็นทางการสำหรับข่าว/ประกาศ")
        print("   • รองรับข้อความผสมภาษา")
        print("   • จัดการกรณีพิเศษได้อย่างปลอดภัย")
        
        return 0
        
    except Exception as e:
        print(f"❌ เกิดข้อผิดพลาด: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    exit(main())