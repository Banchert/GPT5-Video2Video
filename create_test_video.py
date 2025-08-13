#!/usr/bin/env python3
"""
Create a small test video file for testing upload functionality
"""
import os
import subprocess
import tempfile

def create_test_video():
    """Create a small test video file"""
    
    # Check if ffmpeg is available
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ FFmpeg not found. Please install FFmpeg first.")
        return None
    
    # Create a simple test video
    output_file = "test_video.mp4"
    
    # FFmpeg command to create a 5-second test video
    cmd = [
        "ffmpeg", "-y",  # Overwrite output file
        "-f", "lavfi",   # Use lavfi input format
        "-i", "testsrc=duration=5:size=320x240:rate=1",  # Test source
        "-f", "lavfi",   # Use lavfi input format for audio
        "-i", "sine=frequency=440:duration=5",  # 440Hz sine wave
        "-c:v", "libx264",  # Video codec
        "-c:a", "aac",      # Audio codec
        "-shortest",        # End when shortest input ends
        output_file
    ]
    
    try:
        print("🎬 Creating test video...")
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        
        if os.path.exists(output_file):
            file_size = os.path.getsize(output_file)
            print(f"✅ Test video created successfully: {output_file}")
            print(f"📁 File size: {file_size} bytes ({file_size/1024:.1f} KB)")
            return output_file
        else:
            print("❌ Test video file not created")
            return None
            
    except subprocess.CalledProcessError as e:
        print(f"❌ Error creating test video: {e}")
        print(f"FFmpeg stderr: {e.stderr}")
        return None

def create_test_audio():
    """Create a small test audio file"""
    
    # Check if ffmpeg is available
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ FFmpeg not found. Please install FFmpeg first.")
        return None
    
    # Create a simple test audio
    output_file = "test_audio.mp3"
    
    # FFmpeg command to create a 3-second test audio
    cmd = [
        "ffmpeg", "-y",  # Overwrite output file
        "-f", "lavfi",   # Use lavfi input format
        "-i", "sine=frequency=440:duration=3",  # 440Hz sine wave
        "-c:a", "mp3",   # Audio codec
        output_file
    ]
    
    try:
        print("🎵 Creating test audio...")
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        
        if os.path.exists(output_file):
            file_size = os.path.getsize(output_file)
            print(f"✅ Test audio created successfully: {output_file}")
            print(f"📁 File size: {file_size} bytes ({file_size/1024:.1f} KB)")
            return output_file
        else:
            print("❌ Test audio file not created")
            return None
            
    except subprocess.CalledProcessError as e:
        print(f"❌ Error creating test audio: {e}")
        print(f"FFmpeg stderr: {e.stderr}")
        return None

if __name__ == "__main__":
    print("🚀 Creating test files for upload testing...")
    
    # Create test video
    video_file = create_test_video()
    
    # Create test audio
    audio_file = create_test_audio()
    
    if video_file or audio_file:
        print("\n📋 Test files ready for upload testing:")
        if video_file:
            print(f"   🎬 Video: {video_file}")
        if audio_file:
            print(f"   🎵 Audio: {audio_file}")
        print("\n💡 Use these files to test the upload functionality")
    else:
        print("\n❌ Failed to create test files")
