#!/usr/bin/env python3
"""
Test Storytelling Mode
ทดสอบการทำงานของ Storytelling Mode
"""

import os
import sys
import tempfile
from pathlib import Path
import logging

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent / "victor_video_translate"))

from victor_video_translate.config import Config
from victor_video_translate.pipeline import run_pipeline
from victor_video_translate.storytelling import NarrativeGenerator, StorytellingConfig

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_narrative_generator():
    """ทดสอบ NarrativeGenerator โดยตรง"""
    
    print("🧪 Testing Narrative Generator...")
    
    try:
        # สร้าง mock translated segments
        from victor_video_translate.workflow_types import SpeakerSegment, TranslatedSegment
        
        mock_segments = [
            SpeakerSegment(
                segment_id="seg_001",
                speaker="speaker_1",
                start_time=0.0,
                end_time=3.0,
                language="th",
                text="สวัสดีครับ วันนี้เป็นวันที่สวยงาม"
            ),
            SpeakerSegment(
                segment_id="seg_002", 
                speaker="speaker_2",
                start_time=3.5,
                end_time=7.0,
                language="th", 
                text="ใช่ครับ อากาศดีมาก เราไปเดินเล่นกันไหม"
            ),
            SpeakerSegment(
                segment_id="seg_003",
                speaker="speaker_1", 
                start_time=7.5,
                end_time=11.0,
                language="th",
                text="ดีเลยครับ ไปกันเลย"
            )
        ]
        
        translated_segments = [
            TranslatedSegment(
                base=seg,
                translated_text=seg.text,  # ใช้ภาษาไทยเป็น mock translation
                target_language="th"
            ) for seg in mock_segments
        ]
        
        # ทดสอบหลายสไตล์
        styles_to_test = ["dramatic", "casual", "documentary", "adventure", "romance", "comedy"]
        
        for style in styles_to_test:
            print(f"\n📖 Testing {style} style...")
            
            # สร้าง storytelling config
            story_config = StorytellingConfig(
                style=style,
                perspective="third_person",
                length="medium",
                combine_segments=True,
                add_emotions=True,
                context_awareness=True,
                target_language="th"
            )
            
            # สร้าง mock API config
            api_config = Config()
            api_config.processing_mode = "enhanced_offline"
            api_config.gemini_api_key = None  # Test without API
            
            # สร้าง generator
            generator = NarrativeGenerator(story_config, api_config)
            
            # ทดสอบการสร้าง narrative
            try:
                import asyncio
                narrative_segments = asyncio.run(generator.generate_narrative(translated_segments))
                
                print(f"   ✅ {style}: Generated {len(narrative_segments)} narrative segments")
                
                # แสดงตัวอย่าง
                if narrative_segments:
                    example = narrative_segments[0].translated_text
                    print(f"   📝 Example: {example[:100]}...")
                    
            except Exception as e:
                print(f"   ❌ {style}: Failed - {e}")
        
        print("\n✅ Narrative Generator test completed!")
        
    except Exception as e:
        print(f"❌ Narrative Generator test failed: {e}")
        logger.exception("Full traceback:")

def test_storytelling_pipeline():
    """ทดสอบ pipeline ที่มี storytelling mode"""
    
    print("\n🧪 Testing Storytelling Pipeline...")
    
    try:
        # สร้างวิดีโอทดสอบ
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            test_video = temp_path / "test_input.mp4"
            
            # สร้างวิดีโอทดสอบแบบง่าย
            import subprocess
            
            cmd = [
                'ffmpeg', '-y',
                '-f', 'lavfi', '-i', 'testsrc2=duration=5:size=640x480:rate=30',
                '-f', 'lavfi', '-i', 'sine=frequency=440:duration=5:sample_rate=44100',
                '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '28',
                '-c:a', 'aac', '-b:a', '128k',
                '-t', '5',
                str(test_video)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                print(f"❌ Failed to create test video: {result.stderr}")
                return
            
            print(f"✅ Test video created: {test_video}")
            
            # สร้าง config สำหรับ storytelling mode
            config = Config()
            config.output_mode = "storytelling"  # เปิด storytelling mode
            config.storytelling_style = "dramatic"
            config.storytelling_perspective = "third_person"
            config.storytelling_length = "medium"
            config.storytelling_combine_segments = True
            config.storytelling_add_emotions = True
            config.storytelling_context_awareness = True
            
            config.target_language = "th"
            config.translation_backend = "offline"
            config.processing_mode = "enhanced_offline"
            config.tts_provider = "edge-tts"
            config.enable_audio_separation = False
            config.include_subtitle = True
            config.output_dir = Path("outputs")
            config.temp_dir = Path("storage/temp")
            
            # สร้าง directories
            config.output_dir.mkdir(exist_ok=True, parents=True)
            config.temp_dir.mkdir(exist_ok=True, parents=True)
            
            # Progress callback
            def progress_callback(stage: str, detail: str):
                print(f"   [{stage}] {detail}")
            
            # รัน pipeline
            print(f"🎬 Running storytelling pipeline...")
            output_path = run_pipeline(
                input_path_or_url=str(test_video),
                cfg=config,
                progress_cb=progress_callback
            )
            
            if output_path and Path(output_path).exists():
                print(f"✅ Storytelling pipeline completed: {output_path}")
                
                # ตรวจสอบ subtitle files
                subtitle_files = list(Path(output_path).parent.glob("*.srt"))
                if subtitle_files:
                    print(f"📝 Subtitle files found: {len(subtitle_files)}")
                    
                    # อ่านและแสดงตัวอย่าง subtitle
                    for srt_file in subtitle_files:
                        if "storytelling" in srt_file.name.lower() or config.target_language in srt_file.name:
                            print(f"📖 Sample from {srt_file.name}:")
                            try:
                                content = srt_file.read_text(encoding='utf-8')
                                lines = content.split('\n')[:20]  # แสดง 20 บรรทัดแรก
                                print("   " + "\n   ".join(lines))
                            except Exception as e:
                                print(f"   Could not read subtitle: {e}")
                            break
                
            else:
                print(f"❌ Storytelling pipeline failed or no output generated")
                
    except Exception as e:
        print(f"❌ Storytelling pipeline test failed: {e}")
        logger.exception("Full traceback:")

def test_different_storytelling_styles():
    """ทดสอบสไตล์การเล่าเรื่องต่างๆ"""
    
    print("\n🧪 Testing Different Storytelling Styles...")
    
    styles = ["dramatic", "casual", "documentary", "adventure", "romance", "comedy"]
    
    # สร้าง mock data
    from victor_video_translate.workflow_types import SpeakerSegment, TranslatedSegment
    
    mock_segment = SpeakerSegment(
        segment_id="test_001",
        speaker="narrator",
        start_time=0.0,
        end_time=5.0,
        language="th",
        text="เขาเดินออกจากบ้าน มองท้องฟ้าที่เต็มไปด้วยเมฆเข้ม"
    )
    
    translated_segment = TranslatedSegment(
        base=mock_segment,
        translated_text="เขาเดินออกจากบ้าน มองท้องฟ้าที่เต็มไปด้วยเมฆเข้ม",
        target_language="th"
    )
    
    for style in styles:
        print(f"\n📖 Testing style: {style}")
        
        try:
            # สร้าง config
            story_config = StorytellingConfig(
                style=style,
                perspective="third_person",
                length="medium",
                combine_segments=False,
                add_emotions=True,
                context_awareness=False,
                target_language="th"
            )
            
            api_config = Config()
            api_config.processing_mode = "enhanced_offline"
            
            # สร้าง generator
            generator = NarrativeGenerator(story_config, api_config)
            
            # สร้าง narrative
            import asyncio
            result = asyncio.run(generator.generate_narrative([translated_segment]))
            
            if result and result[0].translated_text:
                print(f"   ✅ Result: {result[0].translated_text}")
            else:
                print(f"   ⚠️ No narrative generated")
                
        except Exception as e:
            print(f"   ❌ Failed: {e}")

def main():
    """ฟังก์ชันหลัก"""
    
    print("🧪 Testing Storytelling Mode Features")
    print("=" * 50)
    
    # ตรวจสอบ dependencies
    try:
        import asyncio
        print("✅ asyncio available")
    except ImportError:
        print("❌ asyncio not available")
        return
    
    # ทดสอบ Narrative Generator
    test_narrative_generator()
    
    # ทดสอบสไตล์ต่างๆ
    test_different_storytelling_styles()
    
    # ทดสอบ pipeline (ต้องมี FFmpeg)
    try:
        import subprocess
        result = subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
        print("✅ FFmpeg available")
        test_storytelling_pipeline()
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("⚠️ FFmpeg not available, skipping pipeline test")
    
    print("\n🎉 All storytelling tests completed!")

if __name__ == "__main__":
    main()