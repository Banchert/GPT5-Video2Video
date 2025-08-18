#!/usr/bin/env python3
"""
Test script for YouTube URL translation functionality
"""
import asyncio
import os
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from victor_video_translate.input_handler import get_input_handler, InputType
from victor_video_translate.config import Config
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


async def test_youtube_url_detection():
    """Test YouTube URL detection patterns"""
    print("🔍 Testing YouTube URL Detection...")
    
    # Test URLs
    test_urls = [
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "https://youtube.com/watch?v=dQw4w9WgXcQ", 
        "https://youtu.be/dQw4w9WgXcQ",
        "https://m.youtube.com/watch?v=dQw4w9WgXcQ",
        "https://www.youtube.com/embed/dQw4w9WgXcQ",
        "https://www.youtube.com/shorts/dQw4w9WgXcQ",
        "https://www.youtube.com/live/dQw4w9WgXcQ",
        "https://music.youtube.com/watch?v=dQw4w9WgXcQ",
        "youtube.com/watch?v=dQw4w9WgXcQ",  # Without protocol
        "www.youtube.com/watch?v=dQw4w9WgXcQ",  # Without protocol
    ]
    
    cfg = Config.load()
    work_dir = cfg.temp_dir / "test_youtube"
    input_handler = get_input_handler(work_dir)
    
    for url in test_urls:
        input_type = input_handler.detect_input_type(url)
        status = "✅" if input_type == InputType.YOUTUBE_URL else "❌"
        print(f"{status} {url} -> {input_type.value}")
    
    print()


async def test_youtube_processing():
    """Test YouTube URL processing (without actual download)"""
    print("🎥 Testing YouTube Processing...")
    
    # Use a short, public YouTube video for testing
    test_url = "https://www.youtube.com/watch?v=jNQXAC9IVRw"  # "Me at the zoo" - first YouTube video
    
    try:
        cfg = Config.load() 
        work_dir = cfg.temp_dir / "test_youtube_processing"
        work_dir.mkdir(parents=True, exist_ok=True)
        
        input_handler = get_input_handler(work_dir)
        
        print(f"📥 Processing: {test_url}")
        input_info = await input_handler.process_input(test_url, target_format="mp4")
        
        if input_info.error_message:
            print(f"❌ Error: {input_info.error_message}")
        else:
            print(f"✅ Success!")
            print(f"   📁 File: {input_info.processed_path}")
            print(f"   📊 Size: {input_info.file_size / 1024 / 1024:.1f} MB")
            print(f"   ⏱️ Duration: {input_info.duration}s")
            print(f"   🎵 Audio Quality: {input_info.audio_quality.value}")
            print(f"   📝 Title: {input_info.metadata.get('title', 'N/A')}")
            print(f"   👤 Uploader: {input_info.metadata.get('uploader', 'N/A')}")
            
            # Check if file actually exists
            if Path(input_info.processed_path).exists():
                print(f"   ✅ File exists on disk")
            else:
                print(f"   ❌ File missing on disk!")
                
    except Exception as e:
        print(f"❌ Processing failed: {e}")
        logger.error(f"YouTube processing error: {e}", exc_info=True)


async def test_youtube_translation_workflow():
    """Test full YouTube translation workflow"""
    print("\n🔄 Testing Full YouTube Translation Workflow...")
    
    try:
        from victor_video_translate.pipeline import run_pipeline
        
        # Use a very short public video for testing
        test_url = "https://www.youtube.com/watch?v=jNQXAC9IVRw"  # 19-second video
        
        cfg = Config.load()
        # Set up for quick test
        cfg.target_language = "th"
        cfg.translation_backend = "offline"  # Use offline mode for testing
        cfg.tts_engine = "edge"
        cfg.chunk_seconds = 30  # Small chunks for testing
        
        print(f"🚀 Starting translation pipeline for: {test_url}")
        print(f"   🎯 Target language: {cfg.target_language}")
        print(f"   🔧 Backend: {cfg.translation_backend}")
        print(f"   🔊 TTS: {cfg.tts_engine}")
        
        def progress_callback(stage: str, detail: str):
            print(f"   📍 {stage}: {detail}")
        
        output_path = run_pipeline(test_url, cfg, progress_cb=progress_callback)
        
        if output_path and Path(output_path).exists():
            print(f"✅ Translation completed successfully!")
            print(f"   📁 Output: {output_path}")
            print(f"   📊 Size: {Path(output_path).stat().st_size / 1024 / 1024:.1f} MB")
        else:
            print(f"❌ Translation failed - no output file")
            
    except Exception as e:
        print(f"❌ Translation workflow failed: {e}")
        logger.error(f"Translation workflow error: {e}", exc_info=True)


async def test_error_handling():
    """Test error handling for various scenarios"""
    print("\n🛠️ Testing Error Handling...")
    
    cfg = Config.load()
    work_dir = cfg.temp_dir / "test_errors"
    input_handler = get_input_handler(work_dir)
    
    # Test invalid URLs
    test_cases = [
        ("Invalid URL", "not-a-url"),
        ("Private video", "https://www.youtube.com/watch?v=invalid123"),
        ("Empty string", ""),
        ("Non-YouTube URL", "https://example.com/video.mp4"),
    ]
    
    for test_name, test_url in test_cases:
        try:
            print(f"🧪 {test_name}: {test_url}")
            input_info = await input_handler.process_input(test_url, target_format="mp4")
            
            if input_info.error_message:
                print(f"   ⚠️ Expected error: {input_info.error_message}")
            else:
                print(f"   ✅ Unexpected success")
                
        except Exception as e:
            print(f"   ⚠️ Exception (expected): {e}")


async def main():
    """Run all tests"""
    print("🎬 YouTube Translation System Test")
    print("=" * 50)
    
    try:
        # Test URL detection
        await test_youtube_url_detection()
        
        # Test basic processing (download only)
        await test_youtube_processing()
        
        # Test error handling
        await test_error_handling()
        
        # Full workflow test (optional - takes longer)
        run_full_test = input("\n🤔 Run full translation test? (y/N): ").lower() == 'y'
        if run_full_test:
            await test_youtube_translation_workflow()
        
        print("\n🎉 All tests completed!")
        
    except KeyboardInterrupt:
        print("\n⏹️ Tests interrupted by user")
    except Exception as e:
        print(f"\n💥 Test suite failed: {e}")
        logger.error(f"Test suite error: {e}", exc_info=True)


if __name__ == "__main__":
    asyncio.run(main())
