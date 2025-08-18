#!/usr/bin/env python3
"""
Simple Translation Test
ทดสอบการแปลภาษาอย่างง่าย
"""

import os
import sys
import json
import tempfile
from pathlib import Path
import subprocess
import logging

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent / "victor_video_translate"))

from victor_video_translate.config import Config
from victor_video_translate.pipeline import run_pipeline

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def create_simple_test_video(output_path: str, duration: float = 5.0) -> str:
    """สร้างวิดีโอทดสอบง่ายๆ พร้อมเสียงพูด"""
    try:
        # สร้างวิดีโอง่ายๆ พร้อมเสียงที่ชัดเจน
        cmd = [
            'ffmpeg', '-y',
            # Video: สีสันเรียบๆ
            '-f', 'lavfi', '-i', f'color=c=blue:size=640x480:duration={duration}:rate=30',
            # Audio: เสียงพูดจำลองที่ชัดเจน
            '-f', 'lavfi', '-i', f'sine=frequency=300:duration={duration}:sample_rate=16000',
            '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '23',
            '-c:a', 'pcm_s16le', '-ar', '16000', '-ac', '1',
            '-t', str(duration),
            output_path
        ]
        
        subprocess.run(cmd, check=True, capture_output=True)
        logger.info(f"Simple test video created: {output_path}")
        return output_path
        
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to create test video: {e}")
        raise

def test_simple_translation(input_video: str) -> str:
    """ทดสอบการแปลแบบง่าย"""
    
    # สร้าง config แบบง่าย
    config = Config()
    config.target_language = "th"
    config.translation_backend = "googletrans"  # ใช้ Google Translator
    config.processing_mode = "standard"
    config.tts_provider = "edge-tts"
    config.enable_audio_separation = False
    config.include_subtitle = True
    config.output_dir = Path("outputs")
    config.temp_dir = Path("storage/temp")
    
    # ตั้งค่าเสียงไทย
    config.edge_tts_voice_default = "th-TH-PremwadeeNeural"
    
    # สร้าง output directory
    config.output_dir.mkdir(exist_ok=True, parents=True)
    config.temp_dir.mkdir(exist_ok=True, parents=True)
    
    logger.info(f"Starting simple translation test...")
    logger.info(f"Input: {input_video}")
    
    # Progress callback
    def progress_callback(stage: str, detail: str):
        print(f"[{stage}] {detail}")
        logger.info(f"Progress: [{stage}] {detail}")
    
    try:
        # Run pipeline
        output_path = run_pipeline(
            input_path_or_url=input_video,
            cfg=config,
            progress_cb=progress_callback
        )
        
        logger.info(f"Translation completed: {output_path}")
        return str(output_path)
        
    except Exception as e:
        logger.error(f"Translation failed: {e}")
        raise

def main():
    """ฟังก์ชันหลัก"""
    print("🔬 Simple Translation Test")
    print("=" * 40)
    
    # ตรวจสอบ FFmpeg
    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
        print(f"✅ FFmpeg found")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print(f"❌ FFmpeg not found")
        sys.exit(1)
    
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        
        # สร้างวิดีโอทดสอบ
        print(f"\n📹 Creating simple test video...")
        test_video = temp_path / "simple_test.mp4"
        create_simple_test_video(str(test_video), duration=3.0)  # วิดีโอสั้นๆ 3 วินาที
        
        # ทดสอบการแปล
        print(f"\n🔄 Testing simple translation...")
        try:
            output_video = test_simple_translation(str(test_video))
            print(f"✅ Simple translation completed!")
            print(f"📁 Output: {output_video}")
            
            # ตรวจสอบไฟล์เอาต์พุต
            if Path(output_video).exists():
                file_size = Path(output_video).stat().st_size
                print(f"📊 Output file size: {file_size:,} bytes")
                print(f"🎉 Test PASSED: Translation system is working!")
            else:
                print(f"⚠️ Output file not found")
            
        except Exception as e:
            print(f"\n❌ Test FAILED: {e}")
            logger.exception("Simple translation test failed")
            
            # แสดงข้อมูล debug
            print(f"\n🔍 Debug info:")
            print(f"  - Try using different translation backend")
            print(f"  - Check internet connection for online translation")
            print(f"  - Verify configuration settings")

if __name__ == "__main__":
    main()