"""
Audio Mixing Enhancer
ปรับปรุงการผสมเสียง TTS กับเสียงพื้นหลัง
"""

import os
import json
import subprocess
import tempfile
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import logging

from ..workflow_types import AudioAsset
from .logger import get_logger

logger = get_logger(__name__)

@dataclass
class AudioMixConfig:
    """การตั้งค่าการผสมเสียง"""
    tts_volume: float = 1.0  # ระดับเสียง TTS (1.0 = ปกติ)
    background_volume: float = 0.3  # ระดับเสียงพื้นหลัง (0.3 = 30%)
    tts_boost: float = 2.0  # เพิ่มความดังของ TTS
    background_boost: float = 1.5  # เพิ่มความดังของเสียงพื้นหลัง
    normalize_audio: bool = True  # ปรับระดับเสียงให้เหมาะสม
    compress_dynamic_range: bool = True  # บีบอัดช่วงไดนามิก
    enhance_speech: bool = True  # เพิ่มคุณภาพเสียงพูด

class AudioMixingEnhancer:
    """ปรับปรุงการผสมเสียง"""
    
    def __init__(self, config: AudioMixConfig = None):
        self.config = config or AudioMixConfig()
        
    def enhance_tts_audio(self, tts_path: str, output_path: str) -> str:
        """ปรับปรุงคุณภาพเสียง TTS"""
        try:
            # สร้าง filter chain สำหรับปรับปรุงเสียง TTS
            filters = []
            
            # 1. เพิ่มความดัง
            if self.config.tts_boost != 1.0:
                filters.append(f"volume={self.config.tts_boost}")
            
            # 2. ปรับปรุงเสียงพูด
            if self.config.enhance_speech:
                # High-pass filter เพื่อลดเสียงรบกวนความถี่ต่ำ
                filters.append("highpass=f=80")
                # Compressor เพื่อทำให้เสียงพูดชัดขึ้น
                filters.append("acompressor=threshold=0.1:ratio=3:attack=5:release=50")
                # EQ เพื่อเพิ่มความชัดของเสียงพูด
                filters.append("equalizer=f=2000:width_type=h:width=1000:g=3")
                filters.append("equalizer=f=4000:width_type=h:width=1000:g=2")
            
            # 3. Normalize
            if self.config.normalize_audio:
                filters.append("loudnorm=I=-16:TP=-1.5:LRA=11")
            
            # 4. Dynamic range compression
            if self.config.compress_dynamic_range:
                filters.append("acompressor=threshold=0.2:ratio=2:attack=10:release=100")
            
            filter_chain = ",".join(filters) if filters else "anull"
            
            cmd = [
                'ffmpeg', '-y', '-i', tts_path,
                '-af', filter_chain,
                '-c:a', 'pcm_s16le', '-ar', '44100', '-ac', '2',
                output_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            logger.info(f"Enhanced TTS audio: {tts_path} -> {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Failed to enhance TTS audio: {e}")
            # Fallback: copy original file
            import shutil
            shutil.copy2(tts_path, output_path)
            return output_path
    
    def enhance_background_audio(self, bg_path: str, output_path: str, target_duration: float) -> str:
        """ปรับปรุงเสียงพื้นหลัง"""
        try:
            filters = []
            
            # 1. เพิ่มความดัง
            if self.config.background_boost != 1.0:
                filters.append(f"volume={self.config.background_boost}")
            
            # 2. ลดเสียงความถี่ที่ขัดแย้งกับเสียงพูด
            filters.append("equalizer=f=2000:width_type=h:width=2000:g=-6")  # ลดความถี่เสียงพูด
            filters.append("equalizer=f=4000:width_type=h:width=2000:g=-4")  # ลดความถี่เสียงพูด
            
            # 3. เพิ่มเสียงเบส
            filters.append("equalizer=f=100:width_type=h:width=200:g=3")
            
            # 4. Compressor เบาๆ
            filters.append("acompressor=threshold=0.3:ratio=1.5:attack=20:release=200")
            
            filter_chain = ",".join(filters)
            
            cmd = [
                'ffmpeg', '-y', '-i', bg_path,
                '-af', filter_chain,
                '-t', str(target_duration),  # ตัดให้ตรงกับความยาวที่ต้องการ
                '-c:a', 'pcm_s16le', '-ar', '44100', '-ac', '2',
                output_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            logger.info(f"Enhanced background audio: {bg_path} -> {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Failed to enhance background audio: {e}")
            # Fallback: copy original file
            import shutil
            shutil.copy2(bg_path, output_path)
            return output_path
    
    def create_advanced_audio_mix(self, 
                                 tts_assets: List[AudioAsset],
                                 background_audio_path: Optional[str],
                                 output_path: str,
                                 total_duration: float) -> str:
        """สร้างการผสมเสียงแบบขั้นสูง"""
        
        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_path = Path(temp_dir)
                
                # 1. ปรับปรุงเสียง TTS แต่ละไฟล์
                enhanced_tts_files = []
                for i, asset in enumerate(tts_assets):
                    if not os.path.exists(asset.path):
                        logger.warning(f"TTS file not found: {asset.path}")
                        continue
                        
                    enhanced_path = temp_path / f"enhanced_tts_{i}.wav"
                    self.enhance_tts_audio(asset.path, str(enhanced_path))
                    enhanced_tts_files.append((str(enhanced_path), asset.start_time, asset.end_time))
                
                # 2. ปรับปรุงเสียงพื้นหลัง
                enhanced_bg_path = None
                if background_audio_path and os.path.exists(background_audio_path):
                    enhanced_bg_path = temp_path / "enhanced_background.wav"
                    self.enhance_background_audio(
                        background_audio_path, 
                        str(enhanced_bg_path), 
                        total_duration
                    )
                
                # 3. สร้าง ffmpeg command สำหรับผสมเสียง
                return self._create_complex_mix(
                    enhanced_tts_files, 
                    str(enhanced_bg_path) if enhanced_bg_path else None,
                    output_path,
                    total_duration
                )
                
        except Exception as e:
            logger.error(f"Advanced audio mixing failed: {e}")
            raise
    
    def _create_complex_mix(self, 
                           tts_files: List[Tuple[str, float, float]],
                           background_path: Optional[str],
                           output_path: str,
                           total_duration: float) -> str:
        """สร้างการผสมเสียงแบบซับซ้อน"""
        
        try:
            # สร้าง input files
            input_args = []
            filter_parts = []
            
            # เพิ่มเสียงพื้นหลัง
            bg_index = 0
            if background_path:
                input_args.extend(['-i', background_path])
                # ปรับระดับเสียงพื้นหลัง
                filter_parts.append(f"[0]volume={self.config.background_volume}[bg]")
                bg_index = 1
            
            # เพิ่มไฟล์ TTS
            tts_streams = []
            for i, (tts_path, start_time, end_time) in enumerate(tts_files):
                input_args.extend(['-i', tts_path])
                
                # คำนวณ delay และปรับระดับเสียง
                delay_ms = int(start_time * 1000)
                stream_index = bg_index + i
                
                # สร้าง filter สำหรับแต่ละ TTS stream
                tts_filter = f"[{stream_index}]volume={self.config.tts_volume},adelay={delay_ms}|{delay_ms}[tts{i}]"
                filter_parts.append(tts_filter)
                tts_streams.append(f"[tts{i}]")
            
            # สร้าง mix command
            if background_path and tts_streams:
                # ผสมเสียงพื้นหลังกับ TTS
                all_streams = "[bg]" + "".join(tts_streams)
                mix_filter = f"{all_streams}amix=inputs={len(tts_streams)+1}:duration=longest:dropout_transition=2[mixed]"
                filter_parts.append(mix_filter)
                output_map = "[mixed]"
            elif tts_streams:
                # มีแต่เสียง TTS
                all_streams = "".join(tts_streams)
                mix_filter = f"{all_streams}amix=inputs={len(tts_streams)}:duration=longest:dropout_transition=2[mixed]"
                filter_parts.append(mix_filter)
                output_map = "[mixed]"
            elif background_path:
                # มีแต่เสียงพื้นหลัง
                output_map = "[bg]"
            else:
                # ไม่มีเสียงเลย - สร้างเสียงเงียบ
                filter_parts = [f"anullsrc=duration={total_duration}:sample_rate=44100:channel_layout=stereo[mixed]"]
                output_map = "[mixed]"
            
            # เพิ่ม final processing
            if output_map != "[mixed]":
                final_filter = f"{output_map}loudnorm=I=-16:TP=-1.5:LRA=11[final]"
                filter_parts.append(final_filter)
                output_map = "[final]"
            
            # สร้าง ffmpeg command
            cmd = ['ffmpeg', '-y'] + input_args + [
                '-filter_complex', ';'.join(filter_parts),
                '-map', output_map,
                '-c:a', 'aac', '-b:a', '192k',
                '-t', str(total_duration),
                output_path
            ]
            
            logger.info(f"Creating advanced audio mix with {len(tts_files)} TTS files")
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            
            # ตรวจสอบผลลัพธ์
            if os.path.exists(output_path):
                file_size = os.path.getsize(output_path)
                logger.info(f"Advanced audio mix created: {output_path} ({file_size} bytes)")
                return output_path
            else:
                raise Exception("Output file was not created")
                
        except Exception as e:
            logger.error(f"Complex audio mixing failed: {e}")
            logger.error(f"Command: {' '.join(cmd) if 'cmd' in locals() else 'N/A'}")
            raise
    
    def validate_mixed_audio(self, audio_path: str) -> Dict[str, any]:
        """ตรวจสอบคุณภาพของเสียงที่ผสมแล้ว"""
        try:
            # ใช้ ffprobe เพื่อวิเคราะห์เสียง
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json',
                '-show_format', '-show_streams', audio_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            info = json.loads(result.stdout)
            
            # วิเคราะห์ข้อมูล
            format_info = info.get('format', {})
            stream_info = info.get('streams', [{}])[0]
            
            validation_result = {
                'file_exists': os.path.exists(audio_path),
                'file_size': os.path.getsize(audio_path) if os.path.exists(audio_path) else 0,
                'duration': float(format_info.get('duration', 0)),
                'bit_rate': int(format_info.get('bit_rate', 0)),
                'sample_rate': int(stream_info.get('sample_rate', 0)),
                'channels': int(stream_info.get('channels', 0)),
                'codec': stream_info.get('codec_name', 'unknown'),
                'is_valid': False
            }
            
            # ตรวจสอบความถูกต้อง
            validation_result['is_valid'] = (
                validation_result['file_exists'] and
                validation_result['file_size'] > 10000 and  # อย่างน้อย 10KB
                validation_result['duration'] > 0.1 and     # อย่างน้อย 0.1 วินาที
                validation_result['sample_rate'] > 0 and
                validation_result['channels'] > 0
            )
            
            return validation_result
            
        except Exception as e:
            logger.error(f"Audio validation failed: {e}")
            return {
                'file_exists': os.path.exists(audio_path),
                'file_size': os.path.getsize(audio_path) if os.path.exists(audio_path) else 0,
                'is_valid': False,
                'error': str(e)
            }

def create_enhanced_audio_mix(tts_assets: List[AudioAsset],
                            background_audio_path: Optional[str],
                            output_path: str,
                            total_duration: float,
                            config: AudioMixConfig = None) -> Tuple[str, Dict]:
    """
    สร้างการผสมเสียงแบบขั้นสูง
    
    Args:
        tts_assets: รายการไฟล์เสียง TTS
        background_audio_path: ไฟล์เสียงพื้นหลัง
        output_path: ไฟล์เอาต์พุต
        total_duration: ความยาวรวม
        config: การตั้งค่าการผสมเสียง
    
    Returns:
        Tuple ของ (output_path, validation_result)
    """
    
    enhancer = AudioMixingEnhancer(config)
    
    try:
        # สร้างการผสมเสียง
        result_path = enhancer.create_advanced_audio_mix(
            tts_assets, background_audio_path, output_path, total_duration
        )
        
        # ตรวจสอบผลลัพธ์
        validation = enhancer.validate_mixed_audio(result_path)
        
        logger.info(f"Enhanced audio mixing completed: {validation}")
        
        return result_path, validation
        
    except Exception as e:
        logger.error(f"Enhanced audio mixing failed: {e}")
        raise

# Convenience function สำหรับการใช้งานง่าย
def fix_audio_mixing_issues(tts_assets: List[AudioAsset],
                           background_audio_path: Optional[str],
                           output_path: str,
                           total_duration: float) -> Tuple[str, Dict]:
    """
    แก้ไขปัญหาการผสมเสียง - เสียง TTS เบา และเสียงดนตรีเบา
    
    Returns:
        Tuple ของ (output_path, validation_result)
    """
    
    # การตั้งค่าที่ปรับแต่งเพื่อแก้ปัญหา
    config = AudioMixConfig(
        tts_volume=1.2,           # เพิ่มเสียง TTS 20%
        background_volume=0.4,    # เพิ่มเสียงพื้นหลัง 40%
        tts_boost=2.5,           # เพิ่มความดัง TTS 250%
        background_boost=2.0,     # เพิ่มความดังพื้นหลัง 200%
        normalize_audio=True,     # ปรับระดับเสียงให้เหมาะสม
        compress_dynamic_range=True,  # บีบอัดช่วงไดนามิก
        enhance_speech=True       # เพิ่มคุณภาพเสียงพูด
    )
    
    return create_enhanced_audio_mix(
        tts_assets, background_audio_path, output_path, total_duration, config
    )
