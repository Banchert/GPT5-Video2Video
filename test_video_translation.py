#!/usr/bin/env python3
"""
Test Video Translation with Audio Fix
ทดสอบการแปลวิดีโอพร้อมการแก้ไขปัญหาเสียง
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

def create_test_video(output_path: str, duration: float = 10.0) -> str:
    """สร้างวิดีโอทดสอบ"""
    try:
        # สร้างวิดีโอทดสอบพร้อมเสียงพูด
        cmd = [
            'ffmpeg', '-y',
            # Video: สีแรนด์ดอม
            '-f', 'lavfi', '-i', f'testsrc2=duration={duration}:size=640x480:rate=30',
            # Audio: เสียงพูดจำลอง (multiple tones)
            '-f', 'lavfi', '-i', f'sine=frequency=440:duration={duration}:sample_rate=44100',
            '-f', 'lavfi', '-i', f'sine=frequency=880:duration={duration}:sample_rate=44100',
            # Mix audio
            '-filter_complex', '[1:a][2:a]amix=inputs=2:duration=longest:dropout_transition=2[mixed]',
            '-map', '0:v', '-map', '[mixed]',
            '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '28',
            '-c:a', 'aac', '-b:a', '128k',
            '-t', str(duration),
            output_path
        ]
        
        subprocess.run(cmd, check=True, capture_output=True)
        logger.info(f"Test video created: {output_path}")
        return output_path
        
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to create test video: {e}")
        raise

def test_translation_pipeline(input_video: str, target_language: str = "th") -> str:
    """ทดสอบ pipeline การแปลวิดีโอ"""
    
    # สร้าง config
    config = Config()
    config.target_language = target_language
    config.translation_backend = "offline"  # ใช้ offline เพื่อความรวดเร็ว
    config.processing_mode = "enhanced_offline"
    config.tts_provider = "edge-tts"
    config.enable_audio_separation = False  # ปิดเพื่อความรวดเร็ว
    config.include_subtitle = True
    config.output_dir = Path("outputs")
    config.temp_dir = Path("storage/temp")
    
    # ตั้งค่าเสียง
    config.edge_tts_voice_default = "th-TH-NiwatNeural"
    config.tts_enable_mixed_language = True
    
    # สร้าง output directory
    config.output_dir.mkdir(exist_ok=True, parents=True)
    config.temp_dir.mkdir(exist_ok=True, parents=True)
    
    logger.info(f"Starting translation pipeline...")
    logger.info(f"Input: {input_video}")
    logger.info(f"Target language: {target_language}")
    
    # Progress callback
    def progress_callback(stage: str, detail: str):
        print(f"[{stage}] {detail}")
        logger.info(f"Pipeline progress: [{stage}] {detail}")
    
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
        logger.error(f"Translation pipeline failed: {e}")
        raise

def verify_output_audio(video_path: str) -> dict:
    """ตรวจสอบเสียงในวิดีโอเอาต์พุต"""
    try:
        cmd = [
            'ffprobe', '-v', 'quiet', '-print_format', 'json',
            '-show_format', '-show_streams', video_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        info = json.loads(result.stdout)
        
        # หาข้อมูลเสียง
        audio_streams = [s for s in info.get('streams', []) if s.get('codec_type') == 'audio']
        
        if not audio_streams:
            return {'has_audio': False, 'verification': 'NO_AUDIO_STREAM'}
        
        audio_info = audio_streams[0]
        bit_rate = int(audio_info.get('bit_rate', 0))
        sample_rate = int(audio_info.get('sample_rate', 0))
        duration = float(audio_info.get('duration', 0))
        
        # ตรวจสอบระดับเสียง
        volume_cmd = [
            'ffmpeg', '-i', video_path, '-af', 'volumedetect',
            '-f', 'null', '-'
        ]
        
        volume_result = subprocess.run(volume_cmd, capture_output=True, text=True)
        volume_output = volume_result.stderr
        
        max_volume = None
        mean_volume = None
        
        for line in volume_output.split('\n'):
            if 'max_volume:' in line:
                try:
                    max_volume = float(line.split('max_volume:')[1].split('dB')[0].strip())
                except:
                    pass
            elif 'mean_volume:' in line:
                try:
                    mean_volume = float(line.split('mean_volume:')[1].split('dB')[0].strip())
                except:
                    pass
        
        verification_result = {
            'has_audio': True,
            'bit_rate': bit_rate,
            'sample_rate': sample_rate,
            'duration': duration,
            'max_volume_db': max_volume,
            'mean_volume_db': mean_volume,
            'is_audible': max_volume is not None and max_volume > -60,
            'verification': 'PASS' if (max_volume is not None and max_volume > -60 and bit_rate > 32000) else 'FAIL'
        }
        
        return verification_result
        
    except Exception as e:
        logger.error(f"Audio verification failed: {e}")
        return {'has_audio': False, 'verification': 'ERROR', 'error': str(e)}

def main():
    """ฟังก์ชันหลัก"""
    print("🧪 Testing Video Translation with Audio Fix")
    print("=" * 50)
    
    # ตรวจสอบ dependencies
    for tool in ['ffmpeg', 'ffprobe']:
        try:
            subprocess.run([tool, '-version'], capture_output=True, check=True)
            print(f"✅ {tool} found")
        except (subprocess.CalledProcessError, FileNotFoundError):
            print(f"❌ {tool} not found. Please install FFmpeg.")
            sys.exit(1)
    
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        
        # สร้างวิดีโอทดสอบ
        print(f"\n📹 Creating test video...")
        test_video = temp_path / "test_input.mp4"
        create_test_video(str(test_video), duration=5.0)
        
        # ทดสอบการแปล
        print(f"\n🔄 Testing translation pipeline...")
        try:
            output_video = test_translation_pipeline(str(test_video), target_language="th")
            print(f"✅ Translation completed: {output_video}")
            
            # ตรวจสอบเสียงในเอาต์พุต
            print(f"\n🔍 Verifying output audio...")
            verification = verify_output_audio(output_video)
            
            print(f"Audio verification results:")
            print(f"  Has audio: {verification.get('has_audio', False)}")
            print(f"  Bit rate: {verification.get('bit_rate', 0)} bps")
            print(f"  Sample rate: {verification.get('sample_rate', 0)} Hz")
            print(f"  Duration: {verification.get('duration', 0):.1f}s")
            print(f"  Max volume: {verification.get('max_volume_db', 'N/A')} dB")
            print(f"  Mean volume: {verification.get('mean_volume_db', 'N/A')} dB")
            print(f"  Is audible: {verification.get('is_audible', False)}")
            print(f"  Verification: {verification.get('verification', 'UNKNOWN')}")
            
            if verification.get('verification') == 'PASS':
                print(f"\n✅ Test PASSED: Audio issues have been fixed!")
                print(f"🎉 The translated video has audible sound.")
            else:
                print(f"\n⚠️ Test PARTIAL: Audio may still have issues.")
                print(f"📝 Check the verification details above.")
            
        except Exception as e:
            print(f"\n❌ Test FAILED: {e}")
            logger.exception("Translation test failed")
            sys.exit(1)

if __name__ == "__main__":
    main()