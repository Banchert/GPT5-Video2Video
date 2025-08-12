from __future__ import annotations
import os
from pathlib import Path
import random

from gpt5_video_translate.workflow_types import SpeakerSegment, TranslatedSegment
from gpt5_video_translate.tts.edge_tts_engine import synthesize_segments_edge, pick_edge_voice_for_language
from gpt5_video_translate.voice.voice_type import VoiceType
from gpt5_video_translate.utils.timestamp_manager import SpeakerProfile


def create_speaker_profiles() -> dict:
    """สร้าง speaker profiles สำหรับทดสอบประเภทเสียงต่างๆ"""
    profiles = {}
    
    # ตัวละครหลัก - ใช้เสียงปกติ
    profiles["spk_male"] = SpeakerProfile(
        speaker_id="spk_male",
        voice_type=VoiceType.MALE_ADULT,
        edge_tts_voice="th-TH-NiwatNeural",
        gender="male",
        age_group="adult",
        confidence=0.9
    )
    
    profiles["spk_female"] = SpeakerProfile(
        speaker_id="spk_female", 
        voice_type=VoiceType.FEMALE_ADULT,
        edge_tts_voice="th-TH-PremwadeeNeural",
        gender="female",
        age_group="adult",
        confidence=0.9
    )
    
    # ตัวละครพิเศษ - ใช้เสียงเอฟเฟกต์
    profiles["spk_robot"] = SpeakerProfile(
        speaker_id="spk_robot",
        voice_type=VoiceType.ROBOT,
        edge_tts_voice="th-TH-NiwatNeural",  # ใช้เสียงชายเป็นฐาน แล้วใส่เอฟเฟกต์หุ่นยนต์
        gender="male",
        age_group="robot",
        confidence=0.8
    )
    
    profiles["spk_ghost"] = SpeakerProfile(
        speaker_id="spk_ghost",
        voice_type=VoiceType.GHOST,
        edge_tts_voice="th-TH-PremwadeeNeural",  # ใช้เสียงหญิงเป็นฐาน แล้วใส่เอฟเฟกต์ผี
        gender="female", 
        age_group="ghost",
        confidence=0.8
    )
    
    profiles["spk_elder"] = SpeakerProfile(
        speaker_id="spk_elder",
        voice_type=VoiceType.MALE_ELDER,
        edge_tts_voice="th-TH-NiwatNeural",
        gender="male",
        age_group="elder",
        confidence=0.9
    )
    
    profiles["spk_child"] = SpeakerProfile(
        speaker_id="spk_child",
        voice_type=VoiceType.FEMALE_CHILD,
        edge_tts_voice="th-TH-PremwadeeNeural",
        gender="female",
        age_group="child",
        confidence=0.9
    )
    
    return profiles


def create_test_segments() -> list:
    """สร้าง test segments จำลองการสนทนา"""
    segments = [
        # ตัวละครหลัก
        SpeakerSegment(segment_id=0, speaker="spk_male", start_time=0.0, end_time=3.0, 
                      language="th", text="สวัสดีครับ ผมกำลังทดสอบระบบเสียงใหม่ครับ", words=[]),
        
        SpeakerSegment(segment_id=1, speaker="spk_female", start_time=3.5, end_time=6.5, 
                      language="th", text="สวัสดีค่ะ ระบบนี้รองรับหลายประเภทเสียงนะคะ", words=[]),
        
        # ตัวละครพิเศษ
        SpeakerSegment(segment_id=2, speaker="spk_robot", start_time=7.0, end_time=10.0, 
                      language="th", text="สวัสดีครับ ผมเป็นหุ่นยนต์ครับ ระบบเสียงทำงานได้ดีครับ", words=[]),
        
        SpeakerSegment(segment_id=3, speaker="spk_ghost", start_time=10.5, end_time=13.5, 
                      language="th", text="สวัสดีค่ะ ฉันเป็นวิญญาณค่ะ ระบบเสียงน่าทึ่งมากค่ะ", words=[]),
        
        SpeakerSegment(segment_id=4, speaker="spk_elder", start_time=14.0, end_time=17.0, 
                      language="th", text="สวัสดีครับ ผมเป็นผู้สูงอายุครับ ระบบนี้ใช้งานง่ายครับ", words=[]),
        
        SpeakerSegment(segment_id=5, speaker="spk_child", start_time=17.5, end_time=20.0, 
                      language="th", text="สวัสดีค่ะ หนูเป็นเด็กค่ะ ระบบเสียงสนุกมากค่ะ", words=[]),
        
        # กลับมาที่ตัวละครหลัก
        SpeakerSegment(segment_id=6, speaker="spk_male", start_time=20.5, end_time=23.5, 
                      language="th", text="ขอบคุณที่ทดสอบครับ ระบบเสียงทำงานได้ดีครับ", words=[]),
        
        SpeakerSegment(segment_id=7, speaker="spk_female", start_time=24.0, end_time=27.0, 
                      language="th", text="ใช่ค่ะ ระบบนี้สามารถแยกประเภทเสียงได้หลายแบบค่ะ", words=[]),
    ]
    
    return segments


def main() -> None:
    print("🎵 ทดสอบระบบ TTS แบบออฟไลน์ - รองรับประเภทเสียงพิเศษ")
    print("=" * 60)
    
    out_dir = Path(".temp/tts_offline_test")
    out_dir.mkdir(parents=True, exist_ok=True)
    
    # สร้าง speaker profiles และ test segments
    speaker_profiles = create_speaker_profiles()
    segments = create_test_segments()
    
    # แปลงเป็น TranslatedSegment (ใช้ข้อความเดิมเป็นข้อความแปล)
    translated = [
        TranslatedSegment(base=seg, translated_text=seg.text, target_language="th")
        for seg in segments
    ]
    
    print(f"📝 สร้าง {len(segments)} segments สำหรับทดสอบ")
    print(f"🎭 มีตัวละคร {len(speaker_profiles)} ประเภท:")
    for spk_id, profile in speaker_profiles.items():
        print(f"  - {spk_id}: {profile.voice_type.value} ({profile.gender}, {profile.age_group})")
    
    print("\n🔊 เริ่มสร้างเสียง TTS...")
    
    # เลือกเสียง default และสร้าง TTS
    default_voice = pick_edge_voice_for_language("th", "th-TH-NiwatNeural")
    print(f"🎤 ใช้เสียง default: {default_voice}")
    
    # สร้าง TTS พร้อม speaker profiles เพื่อใช้เอฟเฟกต์เสียง
    assets = synthesize_segments_edge(
        translated, 
        default_voice, 
        out_dir, 
        enable_mixed_language=True,
        speaker_profiles=speaker_profiles
    )
    
    print(f"\n✅ สร้างเสียง TTS เรียบร้อย {len(assets)} ไฟล์")
    print("\n📁 ไฟล์ที่สร้าง:")
    for i, asset in enumerate(assets):
        segment = segments[i]
        profile = speaker_profiles[segment.speaker]
        print(f"  {i+1:2d}. {asset.path}")
        print(f"      เวลา: {asset.start_time:.2f}s - {asset.end_time:.2f}s")
        print(f"      ตัวละคร: {segment.speaker} ({profile.voice_type.value})")
        print(f"      ข้อความ: {segment.text[:50]}...")
        print()
    
    print("🎉 ทดสอบเสร็จสิ้น!")
    print(f"📂 ตรวจสอบผลลัพธ์ได้ที่: {out_dir}")
    print("\n💡 คำแนะนำ:")
    print("  - ฟังไฟล์ .wav เพื่อเปรียบเทียบคุณภาพเสียงแต่ละประเภท")
    print("  - ตรวจสอบว่าเอฟเฟกต์เสียง (หุ่นยนต์/ผี/ผู้สูงอายุ/เด็ก) ทำงานได้")
    print("  - ตรวจสอบว่าเสียงของตัวละครเดียวกันคงที่ตลอดทั้งเรื่อง")


if __name__ == "__main__":
    main()


