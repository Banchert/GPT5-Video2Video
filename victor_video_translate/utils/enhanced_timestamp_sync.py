"""
Enhanced Timestamp Synchronization System
ระบบปรับแต่งการซิงค์เสียง TTS กับวิดีโอต้นฉบับแบบแม่นยำ
"""

import os
import json
import subprocess
import math
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path
import logging

from ..workflow_types import TranslatedSegment, AudioAsset
from .logger import get_logger

logger = get_logger(__name__)

@dataclass
class SyncSegment:
    """ข้อมูล segment ที่ปรับแต่งแล้ว"""
    segment_id: str
    original_start: float
    original_end: float
    tts_start: float
    tts_end: float
    tts_duration: float
    speed_factor: float
    silence_before: float
    silence_after: float
    audio_path: str
    text_original: str
    text_translated: str

class EnhancedTimestampSync:
    """ระบบปรับแต่ง timestamp แบบแม่นยำ"""
    
    def __init__(self, 
                 sync_mode: str = "precise",  # precise, natural, fast
                 max_speed_factor: float = 1.5,
                 min_speed_factor: float = 0.7,
                 silence_threshold: float = 0.1,
                 crossfade_duration: float = 0.05):
        
        self.sync_mode = sync_mode
        self.max_speed_factor = max_speed_factor
        self.min_speed_factor = min_speed_factor
        self.silence_threshold = silence_threshold
        self.crossfade_duration = crossfade_duration
        
    def get_audio_duration(self, audio_path: str) -> float:
        """หาความยาวของไฟล์เสียง"""
        try:
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json',
                '-show_format', audio_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            info = json.loads(result.stdout)
            return float(info['format']['duration'])
        except Exception as e:
            logger.error(f"Failed to get audio duration: {e}")
            return 0.0
    
    def analyze_segment_timing(self, 
                              segment: TranslatedSegment,
                              tts_audio_path: str) -> SyncSegment:
        """วิเคราะห์และปรับแต่ง timing ของแต่ละ segment"""
        
        # ใช้ end/start แทน end_time/start_time เพื่อให้สอดคล้องกับ workflow_types
        original_duration = getattr(segment.base, 'end', getattr(segment.base, 'end_time', 0)) - getattr(segment.base, 'start', getattr(segment.base, 'start_time', 0))
        tts_duration = self.get_audio_duration(tts_audio_path)
        
        if tts_duration <= 0:
            logger.warning(f"Invalid TTS duration for segment {segment.base.segment_id}")
            tts_duration = original_duration
        
        # คำนวณ speed factor
        speed_factor = original_duration / tts_duration
        
        # จำกัด speed factor ตาม mode แบบยืดหยุ่นมากขึ้น
        if self.sync_mode == "precise":
            # แม่นยำสูง - จำกัด speed factor แคบ แต่ยืดหยุ่นกว่าเดิม
            speed_factor = max(0.75, min(1.35, speed_factor))
        elif self.sync_mode == "natural":
            # ธรรมชาติ - อนุญาต speed factor ปานกลาง
            speed_factor = max(0.65, min(1.45, speed_factor))
        else:  # fast
            # เร็ว - อนุญาต speed factor กว้าง
            speed_factor = max(self.min_speed_factor, min(self.max_speed_factor, speed_factor))
        
        # คำนวณ timing ใหม่
        adjusted_tts_duration = tts_duration / speed_factor
        timing_diff = original_duration - adjusted_tts_duration
        
        # กระจาย silence แบบสมดุลมากขึ้น
        if timing_diff > 0:
            # TTS สั้นกว่า original - เพิ่ม silence แบบสมดุล
            silence_before = timing_diff * 0.4  # 40% ก่อน 
            silence_after = timing_diff * 0.6   # 60% หลัง (เน้นหลังเพื่อให้เสียงเริ่มเร็วขึ้น)
        else:
            # TTS ยาวกว่า original - ลด silence
            silence_before = 0.0
            silence_after = 0.0
        
        # ใช้ attribute ที่ถูกต้อง
        start_time = getattr(segment.base, 'start', getattr(segment.base, 'start_time', 0))
        end_time = getattr(segment.base, 'end', getattr(segment.base, 'end_time', 0))
        
        return SyncSegment(
            segment_id=getattr(segment.base, 'segment_id', f"seg_{id(segment)}"),
            original_start=start_time,
            original_end=end_time,
            tts_start=start_time + silence_before,
            tts_end=start_time + silence_before + adjusted_tts_duration,
            tts_duration=adjusted_tts_duration,
            speed_factor=speed_factor,
            silence_before=silence_before,
            silence_after=silence_after,
            audio_path=tts_audio_path,
            text_original=segment.base.text,
            text_translated=segment.translated_text
        )
    
    def adjust_audio_timing(self, 
                           sync_segment: SyncSegment,
                           output_dir: Path) -> str:
        """ปรับแต่งไฟล์เสียงตาม timing ที่คำนวณ"""
        
        try:
            output_path = output_dir / f"sync_{sync_segment.segment_id}.wav"
            
            # สร้างไฟล์เสียงที่ปรับแต่งแล้ว
            if sync_segment.speed_factor != 1.0:
                # ต้องปรับความเร็ว
                self._apply_speed_adjustment(
                    sync_segment.audio_path,
                    str(output_path),
                    sync_segment.speed_factor
                )
            else:
                # คัดลอกไฟล์เดิม
                import shutil
                shutil.copy2(sync_segment.audio_path, output_path)
            
            # เพิ่ม silence ถ้าจำเป็น
            if sync_segment.silence_before > 0 or sync_segment.silence_after > 0:
                final_path = output_dir / f"final_{sync_segment.segment_id}.wav"
                self._add_silence_padding(
                    str(output_path),
                    str(final_path),
                    sync_segment.silence_before,
                    sync_segment.silence_after
                )
                return str(final_path)
            
            return str(output_path)
            
        except Exception as e:
            logger.error(f"Failed to adjust audio timing: {e}")
            return sync_segment.audio_path
    
    def _apply_speed_adjustment(self, input_path: str, output_path: str, speed_factor: float):
        """ปรับความเร็วของไฟล์เสียง"""
        try:
            # ใช้ atempo filter สำหรับปรับความเร็วแบบคง pitch
            if speed_factor > 2.0:
                # ต้องใช้หลายขั้นตอนสำหรับ speed สูง
                temp_path = output_path.replace('.wav', '_temp.wav')
                cmd1 = [
                    'ffmpeg', '-y', '-i', input_path,
                    '-af', 'atempo=2.0',
                    '-c:a', 'pcm_s16le', '-ar', '44100', '-ac', '2',
                    temp_path
                ]
                subprocess.run(cmd1, check=True)
                
                remaining_factor = speed_factor / 2.0
                cmd2 = [
                    'ffmpeg', '-y', '-i', temp_path,
                    '-af', f'atempo={remaining_factor}',
                    '-c:a', 'pcm_s16le', '-ar', '44100', '-ac', '2',
                    output_path
                ]
                subprocess.run(cmd2, check=True)
                
                # ลบไฟล์ชั่วคราว
                if os.path.exists(temp_path):
                    os.remove(temp_path)
                    
            elif speed_factor < 0.5:
                # ต้องใช้หลายขั้นตอนสำหรับ speed ต่ำ
                temp_path = output_path.replace('.wav', '_temp.wav')
                cmd1 = [
                    'ffmpeg', '-y', '-i', input_path,
                    '-af', 'atempo=0.5',
                    '-c:a', 'pcm_s16le', '-ar', '44100', '-ac', '2',
                    temp_path
                ]
                subprocess.run(cmd1, check=True)
                
                remaining_factor = speed_factor / 0.5
                cmd2 = [
                    'ffmpeg', '-y', '-i', temp_path,
                    '-af', f'atempo={remaining_factor}',
                    '-c:a', 'pcm_s16le', '-ar', '44100', '-ac', '2',
                    output_path
                ]
                subprocess.run(cmd2, check=True)
                
                # ลบไฟล์ชั่วคราว
                if os.path.exists(temp_path):
                    os.remove(temp_path)
            else:
                # ปรับความเร็วปกติ
                cmd = [
                    'ffmpeg', '-y', '-i', input_path,
                    '-af', f'atempo={speed_factor}',
                    '-c:a', 'pcm_s16le', '-ar', '44100', '-ac', '2',
                    output_path
                ]
                subprocess.run(cmd, check=True)
                
        except Exception as e:
            logger.error(f"Speed adjustment failed: {e}")
            # fallback: คัดลอกไฟล์เดิม
            import shutil
            shutil.copy2(input_path, output_path)
    
    def _add_silence_padding(self, input_path: str, output_path: str, 
                            silence_before: float, silence_after: float):
        """เพิ่ม silence ก่อนและหลังไฟล์เสียง"""
        try:
            if silence_before <= 0 and silence_after <= 0:
                # ไม่ต้องเพิ่ม silence
                import shutil
                shutil.copy2(input_path, output_path)
                return
            
            # สร้าง filter complex แบบง่ายสำหรับเพิ่ม silence
            if silence_before > 0 and silence_after > 0:
                # เพิ่ม silence ทั้งก่อนและหลัง
                filter_complex = f"anullsrc=d={silence_before}:r=44100:cl=stereo[pre];anullsrc=d={silence_after}:r=44100:cl=stereo[post];[pre][0:a][post]concat=n=3:v=0:a=1[out]"
                output_label = "[out]"
            elif silence_before > 0:
                # เพิ่ม silence เฉพาะก่อน
                filter_complex = f"anullsrc=d={silence_before}:r=44100:cl=stereo[pre];[pre][0:a]concat=n=2:v=0:a=1[out]"
                output_label = "[out]"
            elif silence_after > 0:
                # เพิ่ม silence เฉพาะหลัง
                filter_complex = f"anullsrc=d={silence_after}:r=44100:cl=stereo[post];[0:a][post]concat=n=2:v=0:a=1[out]"
                output_label = "[out]"
            else:
                # ไม่เพิ่ม silence
                filter_complex = "anull"
                output_label = "[0:a]"
            
            cmd = [
                'ffmpeg', '-y',
                '-i', input_path,
                '-filter_complex', filter_complex,
                '-map', output_label,
                '-c:a', 'pcm_s16le', '-ar', '44100', '-ac', '2',
                output_path
            ]
            
            subprocess.run(cmd, check=True)
            
        except Exception as e:
            logger.error(f"Silence padding failed: {e}")
            # fallback: คัดลอกไฟล์เดิม
            import shutil
            shutil.copy2(input_path, output_path)
    
    def create_synchronized_timeline(self, 
                                   segments: List[TranslatedSegment],
                                   tts_assets: List[AudioAsset],
                                   output_dir: Path) -> Tuple[List[AudioAsset], Dict]:
        """สร้าง timeline ที่ซิงค์แล้ว"""
        
        if len(segments) != len(tts_assets):
            logger.error("Mismatch between segments and TTS assets")
            return tts_assets, {}
        
        sync_dir = output_dir / "sync_audio"
        sync_dir.mkdir(exist_ok=True)
        
        sync_segments = []
        adjusted_assets = []
        timeline_info = {
            "total_segments": len(segments),
            "sync_mode": self.sync_mode,
            "segments": []
        }
        
        for i, (segment, asset) in enumerate(zip(segments, tts_assets)):
            try:
                # วิเคราะห์ timing
                sync_seg = self.analyze_segment_timing(segment, asset.path)
                sync_segments.append(sync_seg)
                
                # ปรับแต่งไฟล์เสียง
                adjusted_path = self.adjust_audio_timing(sync_seg, sync_dir)
                
                # สร้าง asset ใหม่
                adjusted_asset = AudioAsset(
                    path=adjusted_path,
                    start_time=sync_seg.tts_start,
                    end_time=sync_seg.tts_end
                )
                adjusted_assets.append(adjusted_asset)
                
                # บันทึกข้อมูล timeline
                timeline_info["segments"].append({
                    "segment_id": sync_seg.segment_id,
                    "original_timing": {
                        "start": sync_seg.original_start,
                        "end": sync_seg.original_end,
                        "duration": sync_seg.original_end - sync_seg.original_start
                    },
                    "adjusted_timing": {
                        "start": sync_seg.tts_start,
                        "end": sync_seg.tts_end,
                        "duration": sync_seg.tts_duration
                    },
                    "speed_factor": sync_seg.speed_factor,
                    "silence": {
                        "before": sync_seg.silence_before,
                        "after": sync_seg.silence_after
                    }
                })
                
                logger.info(f"Segment {i+1}/{len(segments)} synchronized: "
                          f"speed={sync_seg.speed_factor:.2f}, "
                          f"silence=({sync_seg.silence_before:.2f}s, {sync_seg.silence_after:.2f}s)")
                
            except Exception as e:
                logger.error(f"Failed to sync segment {i}: {e}")
                # ใช้ asset เดิม
                adjusted_assets.append(asset)
        
        # บันทึก timeline info
        timeline_file = output_dir / "sync_timeline.json"
        with open(timeline_file, 'w', encoding='utf-8') as f:
            json.dump(timeline_info, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Synchronization completed: {len(adjusted_assets)} segments")
        return adjusted_assets, timeline_info

def create_enhanced_sync(sync_mode: str = "precise") -> EnhancedTimestampSync:
    """Factory function สำหรับสร้าง EnhancedTimestampSync"""
    return EnhancedTimestampSync(sync_mode=sync_mode)
