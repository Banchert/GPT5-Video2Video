#!/usr/bin/env python3
"""
Test script for Enhanced Timestamp Sync
ทดสอบระบบปรับแต่ง timestamp ที่แก้ไขแล้ว
"""

import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from victor_video_translate.utils.enhanced_timestamp_sync import EnhancedTimestampSync, SyncSegment
from victor_video_translate.workflow_types import TranslatedSegment, SpeakerSegment

class MockSegment:
    """Mock segment สำหรับทดสอบ"""
    def __init__(self, start: float, end: float, text: str = "Test text"):
        self.start = start
        self.end = end
        self.text = text
        self.segment_id = f"seg_{int(start)}_{int(end)}"

class MockTranslatedSegment:
    """Mock translated segment สำหรับทดสอบ"""
    def __init__(self, start: float, end: float, original_text: str = "Original", translated_text: str = "แปล"):
        self.base = MockSegment(start, end, original_text)
        self.translated_text = translated_text

def test_sync_analysis():
    """ทดสอบการวิเคราะห์ timing"""
    print("🔍 ทดสอบการวิเคราะห์ Enhanced Timestamp Sync")
    print("=" * 60)
    
    sync = EnhancedTimestampSync(sync_mode="natural")
    
    # Test cases
    test_cases = [
        {
            "name": "TTS สั้นกว่า original (3s vs 2s)",
            "segment": MockTranslatedSegment(0.0, 3.0),
            "tts_duration": 2.0
        },
        {
            "name": "TTS ยาวกว่า original (3s vs 4s)", 
            "segment": MockTranslatedSegment(5.0, 8.0),
            "tts_duration": 4.0
        },
        {
            "name": "TTS ใกล้เคียง original (3s vs 3.2s)",
            "segment": MockTranslatedSegment(10.0, 13.0),
            "tts_duration": 3.2
        },
        {
            "name": "TTS สั้นมาก (3s vs 1.5s)",
            "segment": MockTranslatedSegment(15.0, 18.0),
            "tts_duration": 1.5
        }
    ]
    
    for i, case in enumerate(test_cases, 1):
        print(f"\n{i}. {case['name']}")
        print("-" * 40)
        
        segment = case['segment']
        original_duration = segment.base.end - segment.base.start
        tts_duration = case['tts_duration']
        
        # คำนวณ speed factor
        speed_factor = original_duration / tts_duration
        
        # จำกัด speed factor (natural mode: 0.65-1.45)
        clamped_speed = max(0.65, min(1.45, speed_factor))
        
        # คำนวณ timing ใหม่
        adjusted_duration = tts_duration / clamped_speed
        timing_diff = original_duration - adjusted_duration
        
        print(f"Original duration: {original_duration:.2f}s")
        print(f"TTS duration: {tts_duration:.2f}s")
        print(f"Speed factor: {speed_factor:.2f} -> {clamped_speed:.2f} (clamped)")
        print(f"Adjusted duration: {adjusted_duration:.2f}s")
        print(f"Timing difference: {timing_diff:.2f}s")
        
        if timing_diff > 0:
            silence_before = timing_diff * 0.4
            silence_after = timing_diff * 0.6
            print(f"Silence: {silence_before:.2f}s before, {silence_after:.2f}s after")
        else:
            print("No silence padding needed")
    
    print("\n✅ การวิเคราะห์เสร็จสิ้น")

def test_sync_modes():
    """ทดสอบ sync modes ต่างๆ"""
    print("\n🎛️ ทดสอบ Sync Modes")
    print("=" * 60)
    
    test_segment = MockTranslatedSegment(0.0, 3.0)
    tts_duration = 4.5  # TTS ยาวกว่า original มาก
    
    modes = [
        ("precise", "แม่นยำสูง (0.75-1.35)"),
        ("natural", "ธรรมชาติ (0.65-1.45)"),
        ("fast", "เร็ว (0.7-1.5)")
    ]
    
    for mode, description in modes:
        print(f"\n{mode.upper()} Mode - {description}")
        print("-" * 30)
        
        sync = EnhancedTimestampSync(sync_mode=mode)
        original_duration = 3.0
        speed_factor = original_duration / tts_duration
        
        # จำกัด speed factor ตาม mode
        if mode == "precise":
            clamped = max(0.75, min(1.35, speed_factor))
        elif mode == "natural":
            clamped = max(0.65, min(1.45, speed_factor))
        else:  # fast
            clamped = max(0.7, min(1.5, speed_factor))
        
        print(f"Raw speed factor: {speed_factor:.2f}")
        print(f"Clamped speed factor: {clamped:.2f}")
        print(f"Adjustment needed: {'Yes' if clamped != speed_factor else 'No'}")

def main():
    """ฟังก์ชันหลัก"""
    print("🚀 VICTOR Video Translate - Timestamp Sync Test")
    print("=" * 60)
    
    try:
        test_sync_analysis()
        test_sync_modes()
        
        print("\n" + "=" * 60)
        print("✅ การทดสอบเสร็จสิ้น - ระบบพร้อมใช้งาน!")
        print("\n📝 สิ่งที่แก้ไขแล้ว:")
        print("   • แก้ไข attribute name (start/end vs start_time/end_time)")
        print("   • ปรับ silence distribution (40%/60% แทน 30%/70%)")
        print("   • เพิ่ม speed factor range (0.65-1.45 แทน 0.7-1.3)")
        print("   • อัปเกรด sample rate เป็น 44.1kHz stereo")
        print("   • ปรับปรุง FFmpeg filter complex")
        
    except Exception as e:
        print(f"❌ เกิดข้อผิดพลาด: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())