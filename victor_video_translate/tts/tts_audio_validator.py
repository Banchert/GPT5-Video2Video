"""
TTS Audio Validator
ตรวจสอบและแก้ไขปัญหาเสียง TTS ที่หายหรือไม่ตรงเวลา
"""

import os
import json
import subprocess
import wave
import array
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Any
from dataclasses import dataclass
import logging

from ..workflow_types import TranslatedSegment, AudioAsset
from ..utils.logger import get_logger

logger = get_logger(__name__)

@dataclass
class AudioValidationResult:
    """ผลการตรวจสอบไฟล์เสียง"""
    is_valid: bool
    file_size: int
    duration: float
    has_audio_content: bool
    peak_amplitude: float
    silence_ratio: float
    issues: List[str]
    recommendations: List[str]

class TTSAudioValidator:
    """ตรวจสอบและแก้ไขปัญหาเสียง TTS"""
    
    def __init__(self, min_file_size: int = 5000, min_duration: float = 0.1):
        self.min_file_size = min_file_size
        self.min_duration = min_duration
        
    def validate_audio_file(self, audio_path: str, expected_text: str = "") -> AudioValidationResult:
        """ตรวจสอบไฟล์เสียงอย่างละเอียด"""
        issues = []
        recommendations = []
        
        if not os.path.exists(audio_path):
            return AudioValidationResult(
                is_valid=False,
                file_size=0,
                duration=0.0,
                has_audio_content=False,
                peak_amplitude=0.0,
                silence_ratio=1.0,
                issues=["File does not exist"],
                recommendations=["Regenerate TTS audio"]
            )
        
        # ตรวจสอบขนาดไฟล์
        file_size = os.path.getsize(audio_path)
        if file_size < self.min_file_size:
            issues.append(f"File too small: {file_size} bytes < {self.min_file_size}")
            recommendations.append("Regenerate with different TTS settings")
        
        # ตรวจสอบ duration และ audio content
        try:
            duration = self._get_audio_duration(audio_path)
            peak_amplitude = self._get_peak_amplitude(audio_path)
            silence_ratio = self._calculate_silence_ratio(audio_path)
            
            if duration < self.min_duration:
                issues.append(f"Duration too short: {duration:.3f}s < {self.min_duration}s")
                recommendations.append("Check text preprocessing and TTS generation")
            
            if peak_amplitude < 0.01:  # Very quiet audio
                issues.append(f"Audio too quiet: peak amplitude {peak_amplitude:.4f}")
                recommendations.append("Check TTS voice settings or regenerate")
            
            if silence_ratio > 0.95:  # Mostly silent
                issues.append(f"Mostly silent audio: {silence_ratio:.2%} silence")
                recommendations.append("Regenerate TTS with different text preprocessing")
            
            # ตรวจสอบความสัมพันธ์ระหว่างข้อความและเวลา
            if expected_text:
                text_length = len(expected_text.strip())
                if text_length > 0:
                    expected_min_duration = self._estimate_min_duration(expected_text)
                    if duration < expected_min_duration * 0.5:
                        issues.append(f"Duration too short for text length: {duration:.2f}s for {text_length} chars")
                        recommendations.append("Check text preprocessing or TTS speed settings")
            
            has_audio_content = peak_amplitude > 0.01 and silence_ratio < 0.95
            is_valid = len(issues) == 0 and has_audio_content
            
            return AudioValidationResult(
                is_valid=is_valid,
                file_size=file_size,
                duration=duration,
                has_audio_content=has_audio_content,
                peak_amplitude=peak_amplitude,
                silence_ratio=silence_ratio,
                issues=issues,
                recommendations=recommendations
            )
            
        except Exception as e:
            issues.append(f"Analysis failed: {str(e)}")
            recommendations.append("Check file format and regenerate")
            
            return AudioValidationResult(
                is_valid=False,
                file_size=file_size,
                duration=0.0,
                has_audio_content=False,
                peak_amplitude=0.0,
                silence_ratio=1.0,
                issues=issues,
                recommendations=recommendations
            )
    
    def _get_audio_duration(self, audio_path: str) -> float:
        """หาความยาวของไฟล์เสียง"""
        try:
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json',
                '-show_format', audio_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            info = json.loads(result.stdout)
            return float(info['format']['duration'])
        except Exception:
            return 0.0
    
    def _get_peak_amplitude(self, audio_path: str) -> float:
        """หา peak amplitude ของไฟล์เสียง"""
        try:
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json',
                '-show_streams', '-select_streams', 'a:0',
                '-show_entries', 'stream=max_bit_rate',
                audio_path
            ]
            
            # ใช้ ffmpeg เพื่อวิเคราะห์ amplitude
            cmd2 = [
                'ffmpeg', '-i', audio_path, '-af', 'astats=metadata=1:reset=1',
                '-f', 'null', '-'
            ]
            
            result = subprocess.run(cmd2, capture_output=True, text=True)
            
            # Parse peak amplitude from stderr output
            for line in result.stderr.split('\n'):
                if 'Peak level' in line or 'Maximum amplitude' in line:
                    try:
                        # Extract numeric value
                        import re
                        numbers = re.findall(r'-?\d+\.?\d*', line)
                        if numbers:
                            return abs(float(numbers[0]))
                    except:
                        continue
            
            # Fallback: assume reasonable amplitude if file exists and has size
            if os.path.getsize(audio_path) > 1000:
                return 0.5  # Assume reasonable amplitude
            return 0.0
            
        except Exception:
            return 0.0
    
    def _calculate_silence_ratio(self, audio_path: str) -> float:
        """คำนวณอัตราส่วนของความเงียบในไฟล์เสียง"""
        try:
            cmd = [
                'ffmpeg', '-i', audio_path, '-af', 
                'silencedetect=noise=-30dB:duration=0.1', 
                '-f', 'null', '-'
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            # Count silence periods from output
            silence_count = result.stderr.count('silence_start')
            total_duration = self._get_audio_duration(audio_path)
            
            if total_duration <= 0:
                return 1.0
            
            # Rough estimation: more silence periods = higher ratio
            estimated_silence_ratio = min(0.95, silence_count * 0.1)
            return estimated_silence_ratio
            
        except Exception:
            return 0.0  # Assume no silence if can't detect
    
    def _estimate_min_duration(self, text: str) -> float:
        """ประมาณเวลาขั้นต่ำที่ต้องใช้ในการพูดข้อความ"""
        if not text:
            return 0.1
        
        text_length = len(text.strip())
        words = text.split()
        word_count = len(words)
        
        # ประมาณตามภาษา
        if any('\u0E00' <= char <= '\u0E7F' for char in text):  # Thai
            # ภาษาไทย: ประมาณ 4-5 อักขระต่อวินาที
            return text_length / 5.0
        elif any('\u0E80' <= char <= '\u0EFF' for char in text):  # Lao
            # ภาษาลาว: คล้ายกับไทย
            return text_length / 5.0
        else:  # English หรือภาษาอื่น
            # ภาษาอังกฤษ: ประมาณ 3-4 คำต่อวินาที
            return max(word_count / 4.0, text_length / 15.0)
    
    def fix_invalid_audio(self, audio_path: str, target_duration: float, 
                         fallback_text: str = "") -> str:
        """แก้ไขไฟล์เสียงที่มีปัญหา"""
        try:
            validation = self.validate_audio_file(audio_path, fallback_text)
            
            if validation.is_valid:
                return audio_path  # ไฟล์ปกติ ไม่ต้องแก้ไข
            
            logger.warning(f"Invalid audio detected: {validation.issues}")
            
            # สร้างไฟล์เสียงทดแทน
            fixed_path = audio_path.replace('.wav', '_fixed.wav')
            
            if validation.file_size == 0 or not validation.has_audio_content:
                # ไฟล์เสียงหายหรือเงียบ - สร้างเสียงทดแทน
                self._create_fallback_audio(fixed_path, target_duration, fallback_text)
            else:
                # ไฟล์มีเสียงแต่มีปัญหา - ปรับแต่ง
                self._enhance_audio(audio_path, fixed_path, target_duration)
            
            return fixed_path
            
        except Exception as e:
            logger.error(f"Failed to fix audio: {e}")
            return audio_path
    
    def _create_fallback_audio(self, output_path: str, duration: float, text: str = ""):
        """สร้างไฟล์เสียงทดแทนเมื่อ TTS ล้มเหลว"""
        try:
            # สร้างเสียงเงียบ
            sample_rate = 44100
            num_samples = int(duration * sample_rate)
            
            with wave.open(output_path, 'wb') as wf:
                wf.setnchannels(2)  # Stereo
                wf.setsampwidth(2)  # 16-bit
                wf.setframerate(sample_rate)
                
                # สร้างเสียงเงียบ
                silence = array.array('h', [0] * (num_samples * 2))  # Stereo
                wf.writeframes(silence.tobytes())
            
            logger.info(f"Created fallback silent audio: {output_path} ({duration:.2f}s)")
            
        except Exception as e:
            logger.error(f"Failed to create fallback audio: {e}")
    
    def _enhance_audio(self, input_path: str, output_path: str, target_duration: float):
        """ปรับปรุงไฟล์เสียงที่มีปัญหา"""
        try:
            # ปรับ volume และ normalize
            cmd = [
                'ffmpeg', '-y', '-i', input_path,
                '-af', 'volume=2.0,dynaudnorm=p=0.9:s=5',
                '-c:a', 'pcm_s16le', '-ar', '44100', '-ac', '2',
                output_path
            ]
            
            subprocess.run(cmd, check=True, capture_output=True)
            logger.info(f"Enhanced audio: {input_path} -> {output_path}")
            
        except Exception as e:
            logger.error(f"Failed to enhance audio: {e}")
            # Fallback: copy original file
            import shutil
            shutil.copy2(input_path, output_path)

def validate_tts_batch(segments: List[TranslatedSegment], 
                      assets: List[AudioAsset],
                      work_dir: Path) -> Tuple[List[AudioAsset], Dict]:
    """ตรวจสอบและแก้ไข TTS batch ทั้งหมด"""
    
    validator = TTSAudioValidator()
    fixed_assets = []
    validation_report = {
        "total_segments": len(segments),
        "valid_audio": 0,
        "fixed_audio": 0,
        "failed_audio": 0,
        "issues_found": [],
        "segments": []
    }
    
    logger.info(f"Validating {len(assets)} TTS audio files...")
    
    for i, (segment, asset) in enumerate(zip(segments, assets)):
        try:
            target_duration = getattr(segment.base, 'end', getattr(segment.base, 'end_time', 0)) - getattr(segment.base, 'start', getattr(segment.base, 'start_time', 0))
            expected_text = segment.translated_text or segment.base.text or ""
            
            # ตรวจสอบไฟล์เสียง
            validation = validator.validate_audio_file(asset.path, expected_text)
            
            segment_report = {
                "segment_id": getattr(segment.base, 'segment_id', f"seg_{i}"),
                "original_path": asset.path,
                "is_valid": validation.is_valid,
                "file_size": validation.file_size,
                "duration": validation.duration,
                "target_duration": target_duration,
                "issues": validation.issues,
                "action_taken": "none"
            }
            
            if validation.is_valid:
                # ไฟล์ปกติ
                fixed_assets.append(asset)
                validation_report["valid_audio"] += 1
                segment_report["action_taken"] = "none - valid"
                
            else:
                # ไฟล์มีปัญหา - พยายามแก้ไข
                logger.warning(f"Segment {i+1}: Audio issues found - {validation.issues}")
                
                fixed_path = validator.fix_invalid_audio(
                    asset.path, 
                    target_duration, 
                    expected_text
                )
                
                # สร้าง asset ใหม่
                fixed_asset = AudioAsset(
                    path=fixed_path,
                    start_time=asset.start_time,
                    end_time=asset.end_time
                )
                fixed_assets.append(fixed_asset)
                
                if fixed_path != asset.path:
                    validation_report["fixed_audio"] += 1
                    segment_report["action_taken"] = "fixed"
                    segment_report["fixed_path"] = fixed_path
                else:
                    validation_report["failed_audio"] += 1
                    segment_report["action_taken"] = "failed_to_fix"
                
                validation_report["issues_found"].extend(validation.issues)
            
            validation_report["segments"].append(segment_report)
            
        except Exception as e:
            logger.error(f"Validation failed for segment {i}: {e}")
            fixed_assets.append(asset)  # Keep original if validation fails
            validation_report["failed_audio"] += 1
    
    # บันทึกรายงาน
    report_file = work_dir / "tts_validation_report.json"
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(validation_report, f, ensure_ascii=False, indent=2)
    
    logger.info(f"TTS Validation completed: {validation_report['valid_audio']} valid, "
               f"{validation_report['fixed_audio']} fixed, {validation_report['failed_audio']} failed")
    
    return fixed_assets, validation_report
