#!/usr/bin/env python3
"""
YouTube Translation Test & Demo Script
สคริปต์สำหรับทดสอบการแปล YouTube วิดีโอ
"""
import asyncio
import os
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from victor_video_translate.pipeline import run_pipeline
from victor_video_translate.config import Config
from victor_video_translate.input_handler import get_input_handler, InputType
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def demo_youtube_urls():
    """Show supported YouTube URL formats"""
    print("🎬 รองรับ YouTube URL รูปแบบต่างๆ:")
    print()
    
    urls = [
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "https://youtube.com/watch?v=dQw4w9WgXcQ", 
        "https://youtu.be/dQw4w9WgXcQ",
        "https://m.youtube.com/watch?v=dQw4w9WgXcQ",
        "https://www.youtube.com/embed/dQw4w9WgXcQ",
        "https://www.youtube.com/shorts/dQw4w9WgXcQ",
        "https://www.youtube.com/live/dQw4w9WgXcQ",
        "youtube.com/watch?v=dQw4w9WgXcQ",  # Without protocol
        "www.youtube.com/watch?v=dQw4w9WgXcQ",  # Without protocol
    ]
    
    cfg = Config.load()
    work_dir = cfg.temp_dir / "demo"
    input_handler = get_input_handler(work_dir)
    
    for i, url in enumerate(urls, 1):
        input_type = input_handler.detect_input_type(url)
        status = "✅" if input_type == InputType.YOUTUBE_URL else "❌"
        print(f"{i:2d}. {status} {url}")
    
    print()


async def quick_test():
    """Quick YouTube processing test"""
    print("🚀 YouTube Translation Test")
    print("=" * 50)
    
    # Use a very short public YouTube video
    test_url = "https://www.youtube.com/watch?v=jNQXAC9IVRw"  # "Me at the zoo" - 19 seconds
    
    print(f"📺 Testing with: {test_url}")
    print(f"📝 Video: 'Me at the zoo' (First YouTube video ever, 19 seconds)")
    print()
    
    cfg = Config.load()
    cfg.target_language = "th"
    cfg.processing_mode = "enhanced_offline"
    cfg.translation_backend = "offline"
    cfg.tts_engine = "edge"
    cfg.chunk_seconds = 30
    cfg.enable_audio_separation = True
    
    print("⚙️ Configuration:")
    print(f"   🎯 Target language: {cfg.target_language}")
    print(f"   🔧 Processing mode: {cfg.processing_mode}")
    print(f"   🌍 Translation: {cfg.translation_backend}")
    print(f"   🎤 TTS Engine: {cfg.tts_engine}")
    print()
    
    def progress_callback(stage: str, detail: str):
        # Clean up stage names for display
        stage_names = {
            "device_info": "🖥️  Device Setup",
            "start": "🚀 Starting",
            "prepare": "📥 Downloading",
            "validate": "✅ Validating", 
            "audio_extract": "🎵 Audio Extract",
            "separation": "🎛️  Audio Separation",
            "diarization": "👥 Speaker Analysis",
            "asr": "🗣️  Speech Recognition",
            "lang": "🌍 Language Detection",
            "transcript": "📝 Transcript",
            "rebalance": "⚖️  Rebalancing",
            "translate": "🔄 Translating",
            "workflow_init": "⚙️  Workflow Init", 
            "offline_mode": "💻 Offline Mode",
            "translation_preview": "👀 Translation Preview",
            "artifacts": "📄 Creating Subtitles",
            "timestamp_setup": "⏰ Timestamp Setup",
            "timeline": "📊 Timeline",
            "tts": "🎤 TTS Synthesis",
            "tts_setup": "🎛️  TTS Setup",
            "tts_start": "🎵 TTS Start",
            "tts_check": "✅ TTS Check",
            "tts_sample": "🎼 TTS Sample",
            "tts_offline": "💻 Offline TTS",
            "tts_smart_timing": "⏱️  Smart Timing",
            "tts_voice": "🗣️  Voice Selection",
            "tts_edge_start": "🎤 Edge TTS",
            "tts_fallback": "🔄 TTS Fallback",
            "tts_success": "✅ TTS Complete",
            "timestamp_sync": "⏰ Timestamp Sync",
            "timestamp_sync_complete": "✅ Sync Complete",
            "tts_verify": "✅ TTS Verify",
            "enhanced_mixing": "🎛️  Enhanced Mixing",
            "enhanced_mixing_bg": "🎵 Background Mix",
            "enhanced_mixing_process": "🔄 Processing Mix",
            "enhanced_mixing_success": "✅ Mix Complete",
            "mixing": "🎵 Final Mixing",
            "mux": "📦 Video Export",
            "done": "🎉 Complete",
            "error": "❌ Error"
        }
        
        display_stage = stage_names.get(stage, stage)
        
        # Truncate long details
        if len(detail) > 80:
            detail = detail[:77] + "..."
        
        print(f"   {display_stage}: {detail}")
    
    try:
        print("🎬 Starting YouTube translation pipeline...")
        output_path = run_pipeline(test_url, cfg, progress_cb=progress_callback)
        
        print()
        print("🎉 SUCCESS!")
        print(f"✅ Output file: {output_path}")
        
        if output_path and Path(output_path).exists():
            size_mb = Path(output_path).stat().st_size / 1024 / 1024
            print(f"📊 File size: {size_mb:.1f} MB")
            
            # Check for subtitle files
            work_dir = Path(output_path).parent
            srt_files = list(work_dir.glob("*.srt"))
            if srt_files:
                print(f"📄 Subtitle files: {len(srt_files)}")
                for srt in srt_files[:3]:  # Show first 3
                    print(f"   • {srt.name}")
        else:
            print("⚠️  Output file not found")
            
    except Exception as e:
        print(f"❌ Translation failed: {e}")
        logger.error(f"Pipeline error: {e}", exc_info=True)


def show_usage():
    """Show usage instructions"""
    print("📖 การใช้งาน YouTube Translation")
    print("=" * 50)
    print()
    print("🌐 Web Interface:")
    print("   1. เปิด browser ไป http://localhost:5960")
    print("   2. วาง YouTube URL ในช่อง input")
    print("   3. เลือกภาษาเป้าหมาย (ไทย)")
    print("   4. กด 'เริ่มแปล' และรอผลลัพธ์")
    print()
    print("💻 Command Line:")
    print("   python -m victor_video_translate.cli <youtube_url>")
    print()
    print("🔧 API Endpoint:")
    print("   POST http://localhost:8181/submit")
    print("   Body: url=<youtube_url>&target_language=th")
    print()
    print("📝 ตัวอย่าง YouTube URL ที่รองรับ:")
    print("   • https://www.youtube.com/watch?v=VIDEO_ID")
    print("   • https://youtu.be/VIDEO_ID") 
    print("   • https://www.youtube.com/shorts/VIDEO_ID")
    print("   • https://www.youtube.com/live/VIDEO_ID")
    print("   • youtube.com/watch?v=VIDEO_ID (ไม่ต้องมี https://)")
    print()
    print("⚡ คุณสมบัติ:")
    print("   ✅ ดาวน์โหลดจาก YouTube อัตโนมัติ")
    print("   ✅ แปลงเสียงเป็นข้อความ (ASR)")
    print("   ✅ แปลภาษาด้วย AI (NLLB-200)")
    print("   ✅ สร้างเสียงพากย์ไทย (Edge TTS)")
    print("   ✅ รักษา timestamp และ sync")
    print("   ✅ แยกเสียงพูดและเพลงพื้นหลัง")
    print("   ✅ สร้างไฟล์ subtitle (.srt)")
    print()


async def main():
    """Main function"""
    print("🎬 GPT5 Video Translate - YouTube Support")
    print("=" * 60)
    print()
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "demo":
            demo_youtube_urls()
        elif command == "test":
            await quick_test()
        elif command == "help":
            show_usage()
        else:
            print(f"❌ Unknown command: {command}")
            print("Available commands: demo, test, help")
    else:
        # Interactive menu
        print("เลือกโหมดการทำงาน:")
        print("1. 🎯 Demo - แสดงรูปแบบ URL ที่รองรับ")
        print("2. 🚀 Test - ทดสอบการแปล YouTube")
        print("3. 📖 Help - คู่มือการใช้งาน")
        print("4. 🚪 Exit")
        print()
        
        try:
            choice = input("เลือก (1-4): ").strip()
            
            if choice == "1":
                demo_youtube_urls()
            elif choice == "2":
                await quick_test()
            elif choice == "3":
                show_usage()
            elif choice == "4":
                print("👋 ขอบคุณที่ใช้งาน!")
            else:
                print("❌ กรุณาเลือก 1-4")
                
        except KeyboardInterrupt:
            print("\n👋 ขอบคุณที่ใช้งาน!")


if __name__ == "__main__":
    asyncio.run(main())
