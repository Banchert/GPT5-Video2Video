#!/usr/bin/env python3
"""
Test URL Processing Script
ทดสอบการประมวลผล URL วิดีโอ
"""

import asyncio
import sys
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from victor_video_translate.input_handler import get_input_handler, EnhancedInputHandler
from victor_video_translate.config import Config

async def test_url_processing():
    """ทดสอบการประมวลผล URL"""
    print("🧪 ทดสอบการประมวลผล URL วิดีโอ")
    print("=" * 50)
    
    # Test URLs
    test_urls = [
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",  # Rick Roll
        "https://youtu.be/dQw4w9WgXcQ",  # Short YouTube URL
        "https://www.facebook.com/watch?v=123456789",  # Facebook
        "https://drive.google.com/file/d/123456789/view",  # Google Drive
        "https://example.com/video.mp4"  # Direct video file
    ]
    
    # Create temp directory
    temp_dir = Path(".temp/test_url_processing")
    temp_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        # Initialize input handler
        print("🔧 เริ่มต้น Input Handler...")
        input_handler = get_input_handler(temp_dir)
        print(f"✅ Input Handler พร้อมใช้งาน: {type(input_handler).__name__}")
        
        # Test each URL
        for i, url in enumerate(test_urls, 1):
            print(f"\n📝 ทดสอบ URL {i}: {url}")
            print("-" * 40)
            
            try:
                # Process URL
                print("🔄 กำลังประมวลผล URL...")
                input_info = await input_handler.process_input(url, target_format="mp4")
                
                if input_info.error_message:
                    print(f"❌ เกิดข้อผิดพลาด: {input_info.error_message}")
                else:
                    print(f"✅ ประมวลผลสำเร็จ!")
                    print(f"   ประเภท: {input_info.input_type.value}")
                    print(f"   ขนาดไฟล์: {input_info.file_size:,} bytes")
                    print(f"   ความยาว: {input_info.duration:.2f} วินาที")
                    print(f"   คุณภาพเสียง: {input_info.audio_quality.value}")
                    print(f"   ไฟล์ที่ประมวลผล: {input_info.processed_path}")
                    
            except Exception as e:
                print(f"❌ เกิดข้อผิดพลาด: {str(e)}")
                import traceback
                traceback.print_exc()
        
        # Test cleanup
        print("\n🧹 ทดสอบการทำความสะอาด...")
        try:
            input_handler.cleanup_temp_files()
            print("✅ ทำความสะอาดสำเร็จ")
        except Exception as e:
            print(f"❌ การทำความสะอาดล้มเหลว: {str(e)}")
            
    except Exception as e:
        print(f"❌ การเริ่มต้นระบบล้มเหลว: {str(e)}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Cleanup test directory
        try:
            import shutil
            shutil.rmtree(temp_dir)
            print(f"🗑️ ลบโฟลเดอร์ทดสอบ: {temp_dir}")
        except Exception as e:
            print(f"⚠️ ไม่สามารถลบโฟลเดอร์ทดสอบ: {str(e)}")

async def test_input_handler_initialization():
    """ทดสอบการเริ่มต้น Input Handler"""
    print("\n🔧 ทดสอบการเริ่มต้น Input Handler")
    print("=" * 50)
    
    try:
        # Check dependencies
        print("📦 ตรวจสอบ Dependencies...")
        
        # Check yt-dlp
        try:
            import yt_dlp
            print(f"✅ yt-dlp: {yt_dlp.version.__version__}")
        except ImportError:
            print("❌ yt-dlp: ไม่พบ")
        
        # Check gdown
        try:
            import gdown
            print(f"✅ gdown: {gdown.__version__}")
        except ImportError:
            print("❌ gdown: ไม่พบ")
        
        # Check librosa
        try:
            import librosa
            print(f"✅ librosa: {librosa.__version__}")
        except ImportError:
            print("❌ librosa: ไม่พบ")
        
        # Check ffmpeg
        try:
            import ffmpeg
            print(f"✅ ffmpeg-python: พบแล้ว")
        except ImportError:
            print("❌ ffmpeg-python: ไม่พบ")
        except AttributeError:
            print("✅ ffmpeg-python: พบแล้ว (ไม่มี version attribute)")
        
        # Test input handler creation
        print("\n🔧 ทดสอบการสร้าง Input Handler...")
        temp_dir = Path(".temp/test_init")
        temp_dir.mkdir(parents=True, exist_ok=True)
        
        try:
            input_handler = get_input_handler(temp_dir)
            print(f"✅ สร้าง Input Handler สำเร็จ: {type(input_handler).__name__}")
            
            # Check methods
            methods = [method for method in dir(input_handler) if not method.startswith('_')]
            print(f"📋 Methods ที่มี: {', '.join(methods[:10])}...")
            
        except Exception as e:
            print(f"❌ การสร้าง Input Handler ล้มเหลว: {str(e)}")
            import traceback
            traceback.print_exc()
        
        finally:
            # Cleanup
            try:
                import shutil
                shutil.rmtree(temp_dir)
            except:
                pass
                
    except Exception as e:
        print(f"❌ การทดสอบการเริ่มต้นล้มเหลว: {str(e)}")

async def main():
    """Main function"""
    print("🚀 เริ่มต้นการทดสอบการประมวลผล URL")
    print("=" * 60)
    
    # Test initialization first
    await test_input_handler_initialization()
    
    # Test URL processing
    await test_url_processing()
    
    print("\n🎉 การทดสอบเสร็จสิ้น!")

if __name__ == "__main__":
    asyncio.run(main())
