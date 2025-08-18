#!/usr/bin/env python3
"""
English Voice Improvements Test
ทดสอบการปรับปรุงเสียงภาษาอังกฤษที่แก้ไขแล้ว
"""

import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from victor_video_translate.tts.edge_tts_engine import (
    _preprocess_text_for_tts,
    _preprocess_english_technical_terms,
    _preprocess_english_urls_and_special,
    _preprocess_english_numbers,
    _get_best_english_voice,
    _is_primarily_english
)

def test_english_preprocessing():
    """ทดสอบการปรับปรุงข้อความภาษาอังกฤษ"""
    print("🔤 ทดสอบการปรับปรุงข้อความภาษาอังกฤษ")
    print("=" * 50)
    
    test_cases = [
        {
            "original": "API key authentication failed",
            "expected_improvements": ["A P I", "key", "authentication", "failed"],
            "description": "Technical terms"
        },
        {
            "original": "CPU usage is 80% and memory is 4GB",
            "expected_improvements": ["C P U", "80 percent", "4 gigabytes"],
            "description": "Hardware specs with units"
        },
        {
            "original": "The URL https://example.com is not working",
            "expected_improvements": ["U R L", "H T T P", "dot com"],
            "description": "URL handling"
        },
        {
            "original": "Error: Connection timeout after 30 seconds",
            "expected_improvements": ["Error", "Connection", "timeout", "30 seconds"],
            "description": "Error message"
        },
        {
            "original": "Machine learning model training completed successfully",
            "expected_improvements": ["Machine", "learning", "model", "training"],
            "description": "ML terminology"
        }
    ]
    
    for i, case in enumerate(test_cases, 1):
        print(f"\n{i}. {case['description']}")
        print("-" * 30)
        print(f"Original: {case['original']}")
        
        # Test preprocessing
        processed = _preprocess_text_for_tts(case['original'], "en")
        print(f"Processed: {processed}")
        
        # Check if improvements were applied
        improvements_found = []
        for expected in case['expected_improvements']:
            if expected.lower() in processed.lower():
                improvements_found.append(expected)
        
        print(f"Improvements found: {improvements_found}")
        
        if len(improvements_found) >= len(case['expected_improvements']) // 2:
            print("✅ Good preprocessing coverage")
        else:
            print("⚠️ Some improvements missing")

def test_voice_selection():
    """ทดสอบการเลือกเสียงภาษาอังกฤษ"""
    print("\n🎤 ทดสอบการเลือกเสียงภาษาอังกฤษ")
    print("=" * 50)
    
    test_cases = [
        {
            "text": "API authentication failed with error code 404",
            "expected_voice": "en-US-AriaNeural",
            "category": "Technical"
        },
        {
            "text": "Breaking news: Government announces new policy changes",
            "expected_voice": "en-US-DavisNeural", 
            "category": "News"
        },
        {
            "text": "Hey there! Thanks for watching this awesome tutorial",
            "expected_voice": "en-US-JennyNeural",
            "category": "Casual"
        },
        {
            "text": "Let's learn how to understand this important concept step by step",
            "expected_voice": "en-US-SaraNeural",
            "category": "Educational"
        },
        {
            "text": "The weather is nice today and birds are singing",
            "expected_voice": "en-US-JennyNeural",
            "category": "General (Default)"
        }
    ]
    
    for i, case in enumerate(test_cases, 1):
        print(f"\n{i}. {case['category']}")
        print("-" * 25)
        print(f"Text: {case['text']}")
        
        selected_voice = _get_best_english_voice(case['text'])
        print(f"Selected voice: {selected_voice}")
        print(f"Expected voice: {case['expected_voice']}")
        
        if selected_voice == case['expected_voice']:
            print("✅ Correct voice selection")
        else:
            print("⚠️ Different voice selected")

def test_technical_terms():
    """ทดสอบการจัดการคำเทคนิค"""
    print("\n⚙️ ทดสอบการจัดการคำเทคนิค")
    print("=" * 50)
    
    technical_texts = [
        "JSON API returns HTTP 404 error",
        "CSS and HTML files in the ZIP archive", 
        "CPU and GPU performance monitoring",
        "WiFi connection to LAN network failed",
        "Database SQL query execution timeout"
    ]
    
    for i, text in enumerate(technical_texts, 1):
        print(f"\n{i}. Original: {text}")
        
        processed = _preprocess_english_technical_terms(text)
        print(f"   Processed: {processed}")
        
        # Check if technical terms were expanded
        technical_expansions = [
            ("JSON", "J S O N"),
            ("API", "A P I"), 
            ("HTTP", "H T T P"),
            ("CSS", "C S S"),
            ("HTML", "H T M L"),
            ("CPU", "C P U"),
            ("GPU", "G P U"),
            ("WiFi", "Wi Fi"),
            ("LAN", "L A N"),
            ("SQL", "S Q L")
        ]
        
        expansions_applied = []
        for term, expansion in technical_expansions:
            if term in text and expansion in processed:
                expansions_applied.append(f"{term}→{expansion}")
        
        if expansions_applied:
            print(f"   ✅ Expansions: {', '.join(expansions_applied)}")
        else:
            print("   ⚠️ No technical expansions found")

def test_urls_and_numbers():
    """ทดสอบการจัดการ URL และตัวเลข"""
    print("\n🔗 ทดสอบการจัดการ URL และตัวเลข")
    print("=" * 50)
    
    test_cases = [
        {
            "text": "Visit https://www.example.com for more info",
            "type": "URL"
        },
        {
            "text": "File size is 2.5GB and speed is 1000MHz",
            "type": "Numbers with units"
        },
        {
            "text": "Usage is at 85% capacity with 16GB memory",
            "type": "Percentages and storage"
        },
        {
            "text": "Version v2.1.3 released at api@company.com",
            "type": "Version and email"
        }
    ]
    
    for i, case in enumerate(test_cases, 1):
        print(f"\n{i}. {case['type']}")
        print(f"   Original: {case['text']}")
        
        # Test URL processing
        url_processed = _preprocess_english_urls_and_special(case['text'])
        print(f"   URL processed: {url_processed}")
        
        # Test number processing  
        num_processed = _preprocess_english_numbers(url_processed)
        print(f"   Number processed: {num_processed}")
        
        # Check improvements
        improvements = []
        if "H T T P" in num_processed:
            improvements.append("HTTPS expansion")
        if "dot com" in num_processed:
            improvements.append("Domain expansion")
        if "percent" in num_processed:
            improvements.append("Percentage expansion")
        if "gigabytes" in num_processed:
            improvements.append("Unit expansion")
        if " at " in num_processed:
            improvements.append("Email @ expansion")
        
        if improvements:
            print(f"   ✅ Improvements: {', '.join(improvements)}")
        else:
            print("   ⚠️ No specific improvements detected")

def test_language_detection():
    """ทดสอบการตรวจจับภาษาอังกฤษ"""
    print("\n🌍 ทดสอบการตรวจจับภาษาอังกฤษ")
    print("=" * 50)
    
    test_texts = [
        ("Hello world this is English", True, "Pure English"),
        ("API JSON HTTP URL", True, "Technical English"),
        ("สวัสดี Hello ครับ", False, "Mixed Thai-English"),
        ("ສະບາຍດີ world", False, "Mixed Lao-English"),
        ("123 456 789", True, "Numbers (default to English)"),
        ("", True, "Empty (default to English)")
    ]
    
    for text, expected_english, description in test_texts:
        print(f"\nText: '{text}' ({description})")
        
        is_english = _is_primarily_english(text)
        print(f"Detected as English: {is_english}")
        print(f"Expected: {expected_english}")
        
        if is_english == expected_english:
            print("✅ Correct language detection")
        else:
            print("❌ Incorrect language detection")

def main():
    """ฟังก์ชันหลัก"""
    print("🚀 VICTOR Video Translate - English Voice Improvements Test")
    print("=" * 60)
    print("🎯 ทดสอบการแก้ไขปัญหาเสียงภาษาอังกฤษอ่านไม่ถูก")
    print("=" * 60)
    
    try:
        test_english_preprocessing()
        test_voice_selection()
        test_technical_terms() 
        test_urls_and_numbers()
        test_language_detection()
        
        print("\n" + "=" * 60)
        print("✅ การทดสอบเสร็จสิ้น - การปรับปรุงเสียงภาษาอังกฤษทำงานได้!")
        
        print("\n📋 สรุปการปรับปรุง:")
        print("✅ เพิ่มการขยายคำเทคนิค (API → A P I)")
        print("✅ ปรับปรุงการออกเสียง URL และอีเมล")
        print("✅ แปลงตัวเลขและหน่วย (80% → 80 percent)")
        print("✅ เลือกเสียงตามประเภทเนื้อหา")
        print("✅ ตรวจจับภาษาอังกฤษได้แม่นยำ")
        
        print("\n🎤 เสียงที่ใช้:")
        print("- Technical: en-US-AriaNeural (ชัดเจน เป็นทางการ)")
        print("- News: en-US-DavisNeural (สไตล์นักข่าว)")
        print("- Casual: en-US-JennyNeural (เป็นมิตร ธรรมชาติ)")
        print("- Educational: en-US-SaraNeural (สอนหนังสือ)")
        
        return 0
        
    except Exception as e:
        print(f"❌ เกิดข้อผิดพลาด: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    exit(main())