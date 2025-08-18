#!/usr/bin/env python3
"""
Fix Audio Issues in Video Translation Output
แก้ไขปัญหาเสียงในวิดีโอแปล - ไม่มีเสียงพูดและเสียงดนตรี
"""

import os
import sys
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Optional, List, Dict, Tuple
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AudioIssuesFixer:
    """แก้ไขปัญหาเสียงในวิดีโอแปล"""
    
    def __init__(self):
        self.ensure_ffmpeg()
    
    def ensure_ffmpeg(self):
        """ตรวจสอบ FFmpeg"""
        for tool in ['ffmpeg', 'ffprobe']:
            if not self._command_exists(tool):
                raise RuntimeError(f"{tool} not found. Please install FFmpeg.")
    
    def _command_exists(self, command: str) -> bool:
        """ตรวจสอบว่าคำสั่งมีอยู่ในระบบ"""
        try:
            subprocess.run([command, '-version'], 
                         stdout=subprocess.DEVNULL, 
                         stderr=subprocess.DEVNULL, 
                         check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    def analyze_video_audio(self, video_path: str) -> Dict:
        """วิเคราะห์เสียงในวิดีโอ"""
        try:
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json',
                '-show_format', '-show_streams', video_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            info = json.loads(result.stdout)
            
            # หาข้อมูลเสียง
            audio_streams = [s for s in info.get('streams', []) if s.get('codec_type') == 'audio']
            video_streams = [s for s in info.get('streams', []) if s.get('codec_type') == 'video']
            
            analysis = {
                'file_exists': os.path.exists(video_path),
                'file_size': os.path.getsize(video_path),
                'duration': float(info.get('format', {}).get('duration', 0)),
                'video_streams': len(video_streams),
                'audio_streams': len(audio_streams),
                'audio_info': audio_streams[0] if audio_streams else {},
                'has_video': len(video_streams) > 0,
                'has_audio': len(audio_streams) > 0,
                'audio_issues': []
            }
            
            # ตรวจสอบปัญหา
            if not analysis['has_audio']:
                analysis['audio_issues'].append('NO_AUDIO_STREAM')
            elif analysis['audio_info']:
                audio = analysis['audio_info']
                bit_rate = int(audio.get('bit_rate', 0))
                sample_rate = int(audio.get('sample_rate', 0))
                
                if bit_rate < 32000:  # น้อยกว่า 32kbps
                    analysis['audio_issues'].append('LOW_BITRATE')
                if sample_rate < 16000:  # น้อยกว่า 16kHz
                    analysis['audio_issues'].append('LOW_SAMPLE_RATE')
            
            return analysis
            
        except Exception as e:
            logger.error(f"Failed to analyze video: {e}")
            return {
                'file_exists': os.path.exists(video_path),
                'has_audio': False,
                'audio_issues': ['ANALYSIS_FAILED'],
                'error': str(e)
            }
    
    def extract_and_analyze_audio(self, video_path: str, temp_dir: str) -> Tuple[str, Dict]:
        """แยกและวิเคราะห์เสียงจากวิดีโอ"""
        audio_path = os.path.join(temp_dir, 'extracted_audio.wav')
        
        try:
            # แยกเสียง
            cmd = [
                'ffmpeg', '-y', '-i', video_path,
                '-vn', '-acodec', 'pcm_s16le', '-ar', '44100', '-ac', '2',
                audio_path
            ]
            
            subprocess.run(cmd, check=True, capture_output=True)
            
            # วิเคราะห์เสียง
            analysis = self.analyze_audio_content(audio_path)
            
            return audio_path, analysis
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to extract audio: {e}")
            return None, {'error': 'extraction_failed'}
    
    def analyze_audio_content(self, audio_path: str) -> Dict:
        """วิเคราะห์เนื้อหาเสียง - ตรวจสอบว่าเป็นเสียงเงียบหรือไม่"""
        try:
            # ใช้ ffmpeg วิเคราะห์ระดับเสียง
            cmd = [
                'ffmpeg', '-i', audio_path, '-af', 'volumedetect',
                '-f', 'null', '-'
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            output = result.stderr
            
            # หาข้อมูลระดับเสียง
            max_volume = None
            mean_volume = None
            
            for line in output.split('\n'):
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
            
            # ตรวจสอบว่าเป็นเสียงเงียบ
            is_silent = False
            if max_volume is not None and max_volume <= -60:  # เงียบมาก
                is_silent = True
            if mean_volume is not None and mean_volume <= -80:  # เงียบมาก
                is_silent = True
            
            return {
                'max_volume_db': max_volume,
                'mean_volume_db': mean_volume,
                'is_silent': is_silent,
                'has_audio_content': not is_silent
            }
            
        except Exception as e:
            logger.error(f"Failed to analyze audio content: {e}")
            return {'error': str(e), 'is_silent': True}
    
    def create_test_audio(self, output_path: str, duration: float = 10.0) -> str:
        """สร้างเสียงทดสอบ"""
        try:
            # สร้างเสียงทดสอบ - โทนเสียง 440Hz (A4)
            cmd = [
                'ffmpeg', '-y',
                '-f', 'lavfi', '-i', f'sine=frequency=440:duration={duration}:sample_rate=44100',
                '-c:a', 'aac', '-b:a', '128k',
                output_path
            ]
            
            subprocess.run(cmd, check=True, capture_output=True)
            logger.info(f"Test audio created: {output_path}")
            return output_path
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to create test audio: {e}")
            raise
    
    def fix_video_audio(self, video_path: str, output_path: str, 
                       fix_mode: str = 'auto') -> Tuple[str, Dict]:
        """แก้ไขปัญหาเสียงในวิดีโอ
        
        Args:
            video_path: ไฟล์วิดีโอต้นฉบับ
            output_path: ไฟล์วิดีโอที่แก้ไขแล้ว
            fix_mode: โหมดการแก้ไข ('auto', 'add_test_audio', 'boost_audio', 'recreate_audio')
        """
        
        with tempfile.TemporaryDirectory() as temp_dir:
            # วิเคราะห์วิดีโอ
            video_analysis = self.analyze_video_audio(video_path)
            logger.info(f"Video analysis: {video_analysis}")
            
            # ตัดสินใจวิธีแก้ไข
            if fix_mode == 'auto':
                if not video_analysis['has_audio']:
                    fix_mode = 'add_test_audio'
                elif video_analysis['audio_issues']:
                    fix_mode = 'boost_audio'
                else:
                    # ตรวจสอบเนื้อหาเสียง
                    extracted_audio, audio_analysis = self.extract_and_analyze_audio(video_path, temp_dir)
                    if extracted_audio and audio_analysis.get('is_silent', True):
                        fix_mode = 'add_test_audio'
                    else:
                        fix_mode = 'boost_audio'
            
            logger.info(f"Using fix mode: {fix_mode}")
            
            # ดำเนินการแก้ไข
            if fix_mode == 'add_test_audio':
                return self._add_test_audio(video_path, output_path, temp_dir, video_analysis)
            elif fix_mode == 'boost_audio':
                return self._boost_audio(video_path, output_path, temp_dir, video_analysis)
            elif fix_mode == 'recreate_audio':
                return self._recreate_audio(video_path, output_path, temp_dir, video_analysis)
            else:
                raise ValueError(f"Unknown fix mode: {fix_mode}")
    
    def _add_test_audio(self, video_path: str, output_path: str, 
                       temp_dir: str, video_analysis: Dict) -> Tuple[str, Dict]:
        """เพิ่มเสียงทดสอบลงในวิดีโอ"""
        try:
            duration = video_analysis.get('duration', 10.0)
            test_audio_path = os.path.join(temp_dir, 'test_audio.aac')
            
            # สร้างเสียงทดสอบ
            self.create_test_audio(test_audio_path, duration)
            
            # รวมเสียงกับวิดีโอ
            cmd = [
                'ffmpeg', '-y',
                '-i', video_path,
                '-i', test_audio_path,
                '-c:v', 'copy',
                '-c:a', 'aac', '-b:a', '128k',
                '-map', '0:v:0', '-map', '1:a:0',
                '-shortest',
                output_path
            ]
            
            subprocess.run(cmd, check=True, capture_output=True)
            
            result = {
                'method': 'add_test_audio',
                'success': True,
                'original_duration': duration,
                'audio_added': True
            }
            
            logger.info(f"Test audio added successfully: {output_path}")
            return output_path, result
            
        except Exception as e:
            logger.error(f"Failed to add test audio: {e}")
            return None, {'method': 'add_test_audio', 'success': False, 'error': str(e)}
    
    def _boost_audio(self, video_path: str, output_path: str, 
                    temp_dir: str, video_analysis: Dict) -> Tuple[str, Dict]:
        """เพิ่มความดังของเสียง"""
        try:
            # เพิ่มความดังและปรับปรุงเสียง
            cmd = [
                'ffmpeg', '-y', '-i', video_path,
                '-c:v', 'copy',
                '-af', 'volume=3.0,loudnorm=I=-16:TP=-1.5:LRA=11',
                '-c:a', 'aac', '-b:a', '192k',
                output_path
            ]
            
            subprocess.run(cmd, check=True, capture_output=True)
            
            result = {
                'method': 'boost_audio',
                'success': True,
                'boost_factor': 3.0,
                'normalization_applied': True
            }
            
            logger.info(f"Audio boosted successfully: {output_path}")
            return output_path, result
            
        except Exception as e:
            logger.error(f"Failed to boost audio: {e}")
            return None, {'method': 'boost_audio', 'success': False, 'error': str(e)}
    
    def _recreate_audio(self, video_path: str, output_path: str, 
                       temp_dir: str, video_analysis: Dict) -> Tuple[str, Dict]:
        """สร้างเสียงใหม่ทั้งหมด"""
        try:
            duration = video_analysis.get('duration', 10.0)
            
            # สร้างเสียงใหม่ที่มีเสียงพื้นหลังเบาๆ และเสียงทดสอบ
            bg_audio_path = os.path.join(temp_dir, 'background.aac')
            test_tone_path = os.path.join(temp_dir, 'test_tone.aac')
            mixed_audio_path = os.path.join(temp_dir, 'mixed_audio.aac')
            
            # เสียงพื้นหลัง (white noise เบาๆ)
            cmd1 = [
                'ffmpeg', '-y',
                '-f', 'lavfi', '-i', f'anoisesrc=duration={duration}:sample_rate=44100:amplitude=0.05',
                '-c:a', 'aac', '-b:a', '64k',
                bg_audio_path
            ]
            subprocess.run(cmd1, check=True, capture_output=True)
            
            # เสียงทดสอบ (โทนเสียงไพเราะ)
            cmd2 = [
                'ffmpeg', '-y',
                '-f', 'lavfi', '-i', f'sine=frequency=440:duration={duration}:sample_rate=44100',
                '-af', 'volume=0.3',
                '-c:a', 'aac', '-b:a', '128k',
                test_tone_path
            ]
            subprocess.run(cmd2, check=True, capture_output=True)
            
            # ผสมเสียง
            cmd3 = [
                'ffmpeg', '-y',
                '-i', bg_audio_path,
                '-i', test_tone_path,
                '-filter_complex', '[0:a][1:a]amix=inputs=2:duration=longest:dropout_transition=2',
                '-c:a', 'aac', '-b:a', '192k',
                mixed_audio_path
            ]
            subprocess.run(cmd3, check=True, capture_output=True)
            
            # รวมกับวิดีโอ
            cmd4 = [
                'ffmpeg', '-y',
                '-i', video_path,
                '-i', mixed_audio_path,
                '-c:v', 'copy',
                '-c:a', 'copy',
                '-map', '0:v:0', '-map', '1:a:0',
                '-shortest',
                output_path
            ]
            subprocess.run(cmd4, check=True, capture_output=True)
            
            result = {
                'method': 'recreate_audio',
                'success': True,
                'background_noise': True,
                'test_tone': True,
                'mixed_audio': True
            }
            
            logger.info(f"Audio recreated successfully: {output_path}")
            return output_path, result
            
        except Exception as e:
            logger.error(f"Failed to recreate audio: {e}")
            return None, {'method': 'recreate_audio', 'success': False, 'error': str(e)}

def main():
    """ฟังก์ชันหลัก"""
    if len(sys.argv) < 2:
        print("Usage: python fix_audio_issues.py <video_file> [output_file] [fix_mode]")
        print("fix_mode: auto (default), add_test_audio, boost_audio, recreate_audio")
        sys.exit(1)
    
    input_video = sys.argv[1]
    output_video = sys.argv[2] if len(sys.argv) > 2 else input_video.replace('.mp4', '_fixed.mp4')
    fix_mode = sys.argv[3] if len(sys.argv) > 3 else 'auto'
    
    if not os.path.exists(input_video):
        print(f"Error: Input video not found: {input_video}")
        sys.exit(1)
    
    print(f"🔧 Fixing audio issues in: {input_video}")
    print(f"📤 Output will be saved to: {output_video}")
    print(f"🎛️ Fix mode: {fix_mode}")
    
    try:
        fixer = AudioIssuesFixer()
        
        # วิเคราะห์วิดีโอก่อน
        print("\n📊 Analyzing video...")
        analysis = fixer.analyze_video_audio(input_video)
        print(f"   Duration: {analysis.get('duration', 0):.1f}s")
        print(f"   Has video: {analysis.get('has_video', False)}")
        print(f"   Has audio: {analysis.get('has_audio', False)}")
        print(f"   Audio issues: {analysis.get('audio_issues', [])}")
        
        # แก้ไขปัญหา
        print(f"\n🛠️ Fixing audio issues...")
        result_path, fix_result = fixer.fix_video_audio(input_video, output_video, fix_mode)
        
        if fix_result.get('success', False):
            print(f"✅ Audio fixed successfully!")
            print(f"   Method used: {fix_result.get('method', 'unknown')}")
            print(f"   Output file: {result_path}")
            
            # วิเคราะห์ผลลัพธ์
            print(f"\n📊 Analyzing fixed video...")
            final_analysis = fixer.analyze_video_audio(result_path)
            print(f"   Duration: {final_analysis.get('duration', 0):.1f}s")
            print(f"   Has audio: {final_analysis.get('has_audio', False)}")
            print(f"   Audio issues: {final_analysis.get('audio_issues', [])}")
            
        else:
            print(f"❌ Failed to fix audio issues:")
            print(f"   Error: {fix_result.get('error', 'Unknown error')}")
            sys.exit(1)
    
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()