"""
🔗 TTS-VICTOR Bridge Adapter
สำหรับเชื่อมต่อ TTS-VICTOR เข้ากับระบบ GPT5 Video Translate เดิม
"""

import asyncio
import logging
from pathlib import Path
from typing import Callable, Optional, List, Tuple, Dict, Any
from ..workflow_types import TranslatedSegment, AudioAsset, SpeakerSegment
from ..voice.voice_type import VoiceType
from .victor_tts.tts_rvc_core import TTSRVCCore, get_supported_voices
from .cooperative_rate_limiter import get_rate_limiter
from .tts_cache import get_tts_cache
import tempfile
import wave

logger = logging.getLogger("TTS_VICTOR_BRIDGE")

class VictorTTSBridge:
    """
    Bridge class สำหรับเชื่อมต่อ TTS-VICTOR เข้ากับระบบเดิม
    """
    
    def __init__(self, models_dir: str = "logs", device: str = None, use_gpu: bool = True):
        """
        เริ่มต้น TTS-VICTOR Bridge
        
        Args:
            models_dir: โฟลเดอร์ที่เก็บโมเดล RVC
            device: อุปกรณ์ที่ใช้ประมวลผล
            use_gpu: เปิดใช้งาน GPU หรือไม่
        """
        self.core = TTSRVCCore(
            models_dir=models_dir,
            device=device,
            use_gpu=use_gpu
        )
        
        # เก็บการตั้งค่าจาก cooperative rate limiter เดิม
        self.rate_limiter = get_rate_limiter()
        self.tts_cache = get_tts_cache()
        
        logger.info("TTS-VICTOR Bridge initialized")
        logger.info(f"System status: {self.core.get_system_status()}")
    
    def get_available_models(self) -> List[str]:
        """ดึงรายชื่อโมเดล RVC ที่มีอยู่"""
        return self.core.get_available_rvc_models()
    
    def get_system_status(self) -> Dict[str, Any]:
        """ดึงสถานะระบบ"""
        return self.core.get_system_status()
    
    async def synthesize_segment(
        self,
        segment: TranslatedSegment,
        voice: VoiceType,
        out_path: Path,
        progress_callback: Optional[Callable] = None,
        enable_rvc: bool = False,
        rvc_model: str = None,
        rvc_transpose: int = 0,
        rvc_index_ratio: float = 0.75
    ) -> None:
        """
        สร้างเสียงจาก TranslatedSegment (เข้ากันได้กับระบบเดิม)
        
        Args:
            segment: ข้อมูลข้อความที่แปลแล้ว
            voice: ประเภทเสียงที่ใช้
            out_path: ที่อยู่ไฟล์เอาต์พุต
            progress_callback: callback สำหรับแสดงความคืบหน้า
            enable_rvc: เปิดใช้ RVC หรือไม่
            rvc_model: โมเดล RVC ที่ใช้
            rvc_transpose: การขยับ pitch
            rvc_index_ratio: อัตราส่วน index
        """
        try:
            # ดึงข้อความจาก segment
            text = segment.text
            if not text or not text.strip():
                logger.warning("Empty text in segment, skipping")
                return
            
            # แปลง voice type เป็น voice string
            voice_str = self._convert_voice_type_to_string(voice)
            
            # แจ้งเริ่มต้น
            if progress_callback:
                progress_callback(f"🎵 TTS-VICTOR: {text[:30]}...")
            
            # ใช้ rate limiter เพื่อความเข้ากันได้กับระบบเดิม
            async with self.rate_limiter.acquire(f"tts_{out_path.stem}"):
                # สร้างเสียงด้วย TTS-VICTOR
                result = await self.core.process_unified(
                    text=text,
                    tts_voice=voice_str,
                    enable_rvc=enable_rvc,
                    rvc_model=rvc_model,
                    tts_speed=voice.speed if hasattr(voice, 'speed') else 1.0,
                    rvc_transpose=rvc_transpose,
                    rvc_index_ratio=rvc_index_ratio
                )
                
                if not result["success"]:
                    raise Exception(f"TTS-VICTOR failed: {result.get('error', 'Unknown error')}")
                
                # บันทึกเสียงลงไฟล์
                audio_data = result["audio_data"]
                if not audio_data:
                    raise Exception("No audio data generated")
                
                # สร้างโฟลเดอร์ถ้ายังไม่มี
                out_path.parent.mkdir(parents=True, exist_ok=True)
                
                # บันทึกเสียงเป็นไฟล์ WAV (แปลงจาก MP3 ถ้าจำเป็น)
                await self._save_audio_as_wav(audio_data, out_path)
                
                # Cache ผลลัพธ์
                cache_key = f"{text}_{voice_str}_{rvc_model if enable_rvc else 'no_rvc'}"
                self.tts_cache.put(cache_key, str(out_path))
                
                logger.info(f"✅ Synthesized: {out_path} ({len(audio_data)} bytes)")
                
                if progress_callback:
                    progress_callback(f"✅ TTS-VICTOR: {out_path.name}")
        
        except Exception as e:
            logger.error(f"❌ Synthesis failed for {out_path}: {e}")
            if progress_callback:
                progress_callback(f"❌ Error: {str(e)[:50]}")
            raise
    
    async def _save_audio_as_wav(self, audio_data: bytes, output_path: Path):
        """
        บันทึกข้อมูลเสียงเป็นไฟล์ WAV
        
        Args:
            audio_data: ข้อมูลเสียง (อาจเป็น MP3 หรือ WAV)
            output_path: ที่อยู่ไฟล์เอาต์พุต
        """
        try:
            # ลองอ่านเป็น MP3 ก่อน (Edge TTS ส่งมาเป็น MP3)
            from pydub import AudioSegment
            import io
            
            # แปลง bytes เป็น AudioSegment
            audio_io = io.BytesIO(audio_data)
            try:
                # ลองอ่านเป็น MP3
                audio_segment = AudioSegment.from_mp3(audio_io)
            except:
                # ถ้าไม่ใช่ MP3 ลองอ่านเป็น WAV
                audio_io.seek(0)
                audio_segment = AudioSegment.from_wav(audio_io)
            
            # บันทึกเป็น WAV
            audio_segment.export(str(output_path), format="wav")
            logger.info(f"Audio saved as WAV: {output_path}")
            
        except Exception as e:
            logger.error(f"Error saving audio as WAV: {e}")
            # Fallback: บันทึกเป็น bytes ดิบ
            with open(output_path, "wb") as f:
                f.write(audio_data)
            logger.warning(f"Saved raw audio data: {output_path}")
    
    def _convert_voice_type_to_string(self, voice: VoiceType) -> str:
        """
        แปลง VoiceType เป็น voice string สำหรับ Edge TTS
        
        Args:
            voice: VoiceType object
            
        Returns:
            str: voice string สำหรับ Edge TTS
        """
        # แมปปิ้งจาก voice name หรือ properties
        voice_mapping = {
            # Thai voices
            "thai_female": "th-TH-PremwadeeNeural",
            "thai_male": "th-TH-NiwatNeural",
            "premwadee": "th-TH-PremwadeeNeural",
            "niwat": "th-TH-NiwatNeural",
            
            # Lao voices  
            "lao_female": "lo-LA-KeomanyNeural",
            "lao_male": "lo-LA-ChanthavongNeural",
            "keomany": "lo-LA-KeomanyNeural",
            "chanthavong": "lo-LA-ChanthavongNeural",
            
            # English voices
            "english_female": "en-US-AriaNeural",
            "english_male": "en-US-GuyNeural",
            "aria": "en-US-AriaNeural",
            "guy": "en-US-GuyNeural",
        }
        
        # ลองใช้ชื่อเสียงโดยตรง
        if hasattr(voice, 'name'):
            voice_name = voice.name.lower()
            if voice_name in voice_mapping:
                return voice_mapping[voice_name]
            
            # ถ้าเป็น Edge TTS voice ที่ถูกต้องแล้ว
            if "Neural" in voice.name:
                return voice.name
        
        # ลองใช้ language และ gender
        if hasattr(voice, 'language') and hasattr(voice, 'gender'):
            key = f"{voice.language.lower()}_{voice.gender.lower()}"
            if key in voice_mapping:
                return voice_mapping[key]
        
        # ค่าเริ่มต้น
        return "th-TH-PremwadeeNeural"

# สร้าง instance หลักสำหรับใช้งาน
_victor_bridge = None

def get_victor_bridge(models_dir: str = "logs", device: str = None, use_gpu: bool = True) -> VictorTTSBridge:
    """
    ดึง instance ของ TTS-VICTOR Bridge
    
    Args:
        models_dir: โฟลเดอร์ที่เก็บโมเดล RVC
        device: อุปกรณ์ที่ใช้ประมวลผล
        use_gpu: เปิดใช้งาน GPU หรือไม่
        
    Returns:
        VictorTTSBridge: instance ของ bridge
    """
    global _victor_bridge
    if _victor_bridge is None:
        _victor_bridge = VictorTTSBridge(
            models_dir=models_dir,
            device=device,
            use_gpu=use_gpu
        )
    return _victor_bridge

# ฟังก์ชันสำหรับใช้แทนฟังก์ชันเดิม
async def synthesize_segments_victor(
    segments: List[TranslatedSegment],
    voice: VoiceType,
    output_dir: Path,
    progress_callback: Optional[Callable] = None,
    enable_rvc: bool = False,
    rvc_model: str = None,
    rvc_transpose: int = 0,
    rvc_index_ratio: float = 0.75
) -> List[AudioAsset]:
    """
    สร้างเสียงจากหลาย segments ด้วย TTS-VICTOR
    (ใช้แทนฟังก์ชัน synthesize_segments_edge เดิม)
    
    Args:
        segments: รายการ TranslatedSegment
        voice: ประเภทเสียงที่ใช้
        output_dir: โฟลเดอร์เอาต์พุต
        progress_callback: callback สำหรับแสดงความคืบหน้า
        enable_rvc: เปิดใช้ RVC หรือไม่
        rvc_model: โมเดล RVC ที่ใช้
        rvc_transpose: การขยับ pitch
        rvc_index_ratio: อัตราส่วน index
        
    Returns:
        List[AudioAsset]: รายการไฟล์เสียงที่สร้างแล้ว
    """
    bridge = get_victor_bridge()
    audio_assets = []
    
    for i, segment in enumerate(segments):
        try:
            # สร้างชื่อไฟล์เอาต์พุต
            filename = f"segment_{i:04d}.wav"
            out_path = output_dir / filename
            
            # สร้างเสียง
            await bridge.synthesize_segment(
                segment=segment,
                voice=voice,
                out_path=out_path,
                progress_callback=progress_callback,
                enable_rvc=enable_rvc,
                rvc_model=rvc_model,
                rvc_transpose=rvc_transpose,
                rvc_index_ratio=rvc_index_ratio
            )
            
            # สร้าง AudioAsset
            audio_asset = AudioAsset(
                path=str(out_path),
                start_time=segment.base.start_time,
                end_time=segment.base.end_time
            )
            audio_assets.append(audio_asset)
            
        except Exception as e:
            logger.error(f"Failed to synthesize segment {i}: {e}")
            # ข้ามไปยัง segment ถัดไป
            continue
    
    logger.info(f"✅ TTS-VICTOR completed: {len(audio_assets)}/{len(segments)} segments")
    return audio_assets
