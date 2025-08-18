"""
Custom Edge TTS Integration Wrapper
เชื่อมต่อกับโปรเจค Edge TTS โดยตรงของผู้ใช้
"""

from __future__ import annotations
import asyncio
from pathlib import Path
from typing import List, Optional, Callable, Any
import importlib.util
import sys

from ..workflow_types import TranslatedSegment, AudioAsset


class CustomEdgeTTSWrapper:
    """Wrapper สำหรับ Edge TTS โดยตรงของผู้ใช้"""
    
    def __init__(self, custom_tts_path: str = None):
        self.custom_tts_path = custom_tts_path
        self.custom_tts_module = None
        self._load_custom_tts()
    
    def _load_custom_tts(self):
        """โหลดโปรเจค Edge TTS ของผู้ใช้"""
        if not self.custom_tts_path:
            print("⚠️ No custom TTS path provided, using default Edge TTS")
            return
        
        try:
            # โหลด module จาก path ที่ผู้ใช้ระบุ
            spec = importlib.util.spec_from_file_location("custom_edge_tts", self.custom_tts_path)
            self.custom_tts_module = importlib.util.module_from_spec(spec)
            sys.modules["custom_edge_tts"] = self.custom_tts_module
            spec.loader.exec_module(self.custom_tts_module)
            
            print(f"✅ Successfully loaded custom Edge TTS from: {self.custom_tts_path}")
            
            # ตรวจสอบว่ามี function ที่จำเป็น
            required_functions = ['synthesize_text', 'get_available_voices']
            for func_name in required_functions:
                if not hasattr(self.custom_tts_module, func_name):
                    print(f"⚠️ Custom TTS missing required function: {func_name}")
                    
        except Exception as e:
            print(f"❌ Failed to load custom Edge TTS: {e}")
            self.custom_tts_module = None
    
    async def synthesize_text_direct(
        self, 
        text: str, 
        voice: str, 
        output_path: str,
        rate: str = "+0%",
        **kwargs
    ) -> bool:
        """เรียกใช้ TTS โดยตรงจากโปรเจคของผู้ใช้"""
        
        if not self.custom_tts_module:
            # ถ้าไม่มี custom module ให้ใช้ Edge TTS ปกติ
            return await self._fallback_edge_tts(text, voice, output_path, rate)
        
        try:
            # เรียกใช้ function จาก custom module
            if hasattr(self.custom_tts_module, 'synthesize_text_async'):
                # ถ้ามี async function
                success = await self.custom_tts_module.synthesize_text_async(
                    text=text,
                    voice=voice,
                    output_file=output_path,
                    rate=rate,
                    **kwargs
                )
            elif hasattr(self.custom_tts_module, 'synthesize_text'):
                # ถ้ามี sync function
                success = self.custom_tts_module.synthesize_text(
                    text=text,
                    voice=voice,
                    output_file=output_path,
                    rate=rate,
                    **kwargs
                )
            else:
                print("⚠️ Custom TTS doesn't have synthesize_text function")
                return await self._fallback_edge_tts(text, voice, output_path, rate)
            
            # ตรวจสอบผลลัพธ์
            if success and Path(output_path).exists():
                file_size = Path(output_path).stat().st_size
                print(f"✅ Custom TTS Success: {file_size} bytes -> {output_path}")
                return True
            else:
                print(f"❌ Custom TTS Failed for: {text[:50]}...")
                return False
                
        except Exception as e:
            print(f"❌ Custom TTS Error: {e}")
            return await self._fallback_edge_tts(text, voice, output_path, rate)
    
    async def _fallback_edge_tts(self, text: str, voice: str, output_path: str, rate: str) -> bool:
        """Fallback ไปใช้ Edge TTS ปกติ"""
        try:
            import edge_tts
            
            communicate = edge_tts.Communicate(text, voice=voice, rate=rate)
            await communicate.save(output_path)
            
            if Path(output_path).exists() and Path(output_path).stat().st_size > 0:
                print(f"✅ Fallback Edge TTS Success: {Path(output_path).stat().st_size} bytes")
                return True
            
        except Exception as e:
            print(f"❌ Fallback Edge TTS also failed: {e}")
        
        return False
    
    def get_available_voices(self) -> List[str]:
        """ดึงรายการเสียงที่ใช้ได้"""
        if self.custom_tts_module and hasattr(self.custom_tts_module, 'get_available_voices'):
            try:
                return self.custom_tts_module.get_available_voices()
            except Exception as e:
                print(f"⚠️ Error getting custom voices: {e}")
        
        # Fallback voices
        return [
            "lo-LA-ChanthavongNeural",
            "th-TH-NiwatNeural", 
            "th-TH-PremwadeeNeural",
            "en-US-JennyNeural",
            "zh-CN-XiaoxiaoNeural"
        ]
    
    async def synthesize_segments_batch(
        self,
        segments: List[TranslatedSegment],
        voice_default: str,
        work_dir: Path,
        on_segment: Optional[Callable] = None,
        max_concurrency: int = 6,  # เพิ่มจาก 4 เป็น 6
        **kwargs
    ) -> List[AudioAsset]:
        """ประมวลผล segments หลายตัวพร้อมกัน"""
        
        work_dir.mkdir(parents=True, exist_ok=True)
        assets: List[AudioAsset] = []
        
        print(f"🎵 Starting Custom Edge TTS with {len(segments)} segments...")
        print(f"🚀 Max concurrency: {max_concurrency}")
        
        # สร้าง semaphore เพื่อจำกัดการทำงานพร้อมกัน
        semaphore = asyncio.Semaphore(max_concurrency)
        
        async def process_segment(seg: TranslatedSegment) -> Optional[AudioAsset]:
            async with semaphore:
                output_file = work_dir / f"custom_tts_{seg.base.segment_id}.wav"
                
                print(f"🎤 Processing segment {seg.base.segment_id}: '{seg.translated_text[:50]}...'")
                
                # คำนวณความเร็วตาม duration
                target_duration = seg.base.end_time - seg.base.start_time
                rate = "+0%"  # ค่าเริ่มต้น
                
                success = await self.synthesize_text_direct(
                    text=seg.translated_text or "",
                    voice=voice_default,
                    output_path=str(output_file),
                    rate=rate,
                    target_duration=target_duration,
                    **kwargs
                )
                
                if success:
                    # ปรับเวลาให้ตรงกับ target duration
                    final_file = await self._adjust_timing(output_file, target_duration)
                    
                    # สร้าง AudioAsset
                    asset = AudioAsset(
                        path=str(final_file),
                        start_time=seg.base.start_time,
                        end_time=seg.base.end_time
                    )
                    
                    # เรียก callback ถ้ามี
                    if on_segment:
                        try:
                            on_segment(seg, str(final_file), target_duration, target_duration, 1.0)
                        except:
                            pass
                    
                    print(f"✅ Segment {seg.base.segment_id} completed")
                    return asset
                else:
                    print(f"❌ Segment {seg.base.segment_id} failed")
                    return None
        
        # ประมวลผล segments แบบ concurrent
        try:
            results = await asyncio.gather(
                *[process_segment(seg) for seg in segments],
                return_exceptions=True
            )
            
            # กรองผลลัพธ์ที่สำเร็จ
            assets = [asset for asset in results if isinstance(asset, AudioAsset)]
            
            print(f"📊 TTS Results: {len(assets)}/{len(segments)} successful")
            
        except Exception as e:
            print(f"❌ Batch processing failed: {e}")
        
        return assets
    
    async def _adjust_timing(self, audio_file: Path, target_duration: float) -> Path:
        """ปรับเวลาของไฟล์เสียงให้ตรงตาม target"""
        try:
            from ..utils.ffmpeg import probe, time_stretch
            
            # ตรวจสอบ duration ปัจจุบัน
            info = probe(str(audio_file))
            current_duration = float(info.get("format", {}).get("duration", 0.0))
            
            if current_duration > 0 and abs(current_duration - target_duration) > 0.1:
                # ต้องปรับเวลา
                factor = target_duration / current_duration
                adjusted_file = audio_file.with_suffix('.adjusted.wav')
                
                time_stretch(str(audio_file), str(adjusted_file), factor)
                
                if adjusted_file.exists():
                    print(f"   ⏰ Adjusted timing: {current_duration:.2f}s -> {target_duration:.2f}s (factor: {factor:.3f})")
                    return adjusted_file
            
            return audio_file
            
        except Exception as e:
            print(f"⚠️ Failed to adjust timing: {e}")
            return audio_file


# Factory function สำหรับใช้ใน pipeline
def create_custom_edge_tts(custom_tts_path: str = None) -> CustomEdgeTTSWrapper:
    """สร้าง Custom Edge TTS wrapper"""
    return CustomEdgeTTSWrapper(custom_tts_path)


# Integration function for existing pipeline  
async def synthesize_segments_custom_edge(
    segments: List[TranslatedSegment],
    voice_default: str,
    work_dir: Path,
    on_segment: Optional[Callable] = None,
    custom_tts_path: str = None,
    max_concurrency: int = 6,
    **kwargs
) -> List[AudioAsset]:
    """
    ฟังก์ชันหลักสำหรับ integration กับ pipeline เดิม
    
    Args:
        segments: รายการ segments ที่ต้องสังเคราะห์เสียง
        voice_default: เสียงเริ่มต้น
        work_dir: ไดเรกทอรีทำงาน
        on_segment: callback function
        custom_tts_path: path ไปยังโปรเจค Edge TTS ของผู้ใช้
        max_concurrency: จำนวน concurrent requests สูงสุด
        **kwargs: arguments เพิ่มเติม
    
    Returns:
        List[AudioAsset]: รายการไฟล์เสียงที่สร้างแล้ว
    """
    
    # สร้าง wrapper
    wrapper = create_custom_edge_tts(custom_tts_path)
    
    # เรียกใช้ batch synthesis
    return await wrapper.synthesize_segments_batch(
        segments=segments,
        voice_default=voice_default,
        work_dir=work_dir,
        on_segment=on_segment,
        max_concurrency=max_concurrency,
        **kwargs
    )
