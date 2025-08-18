#!/usr/bin/env python3
"""
🎯 TTS-RVC Core System - ระบบหลักรวม TTS และ RVC
รวมฟังก์ชันหลักทั้งหมดในไฟล์เดียว
"""
import os
import sys
import asyncio
import re
from pathlib import Path
import logging
from typing import Optional, Dict, Any, List, Union, Tuple
from .model_utils import safe_model_processing, normalize_model_name

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("TTS_RVC_CORE")

class TTSRVCCore:
    """ระบบหลักสำหรับ TTS และ RVC"""
    
    def __init__(self, models_dir: str = "gpt5_video_translate/tts/victor_tts/models", temp_dir: str = "storage/temp", 
                 device: str = None, use_gpu: bool = True, gpu_id: int = 0,
                 performance_config: Dict[str, Any] = None):
        """
        เริ่มต้นระบบ TTS-RVC
        
        Args:
            models_dir: โฟลเดอร์ที่เก็บโมเดล RVC (default: integrated models folder)
            temp_dir: โฟลเดอร์สำหรับไฟล์ชั่วคราว
            device: อุปกรณ์ที่ใช้ประมวลผล (cpu, cuda:0, cuda:1, ...) - ถ้าเป็น None จะใช้ค่าตามการกำหนด use_gpu และ gpu_id
            use_gpu: เปิดใช้งาน GPU หรือไม่
            gpu_id: ID ของ GPU ที่ใช้ (0, 1, 2, ...)
            performance_config: การตั้งค่าประสิทธิภาพ
        """
        self.models_dir = Path(models_dir)
        self.temp_dir = Path(temp_dir)
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        
        # โหลดการตั้งค่าประสิทธิภาพ
        self.performance_config = self._load_performance_config(performance_config)
        
        # ตั้งค่า GPU
        self.setup_device(device, use_gpu, gpu_id)
        
        # สถานะของระบบ
        self.tts_available = False
        self.rvc_available = False
        self.rvc_instance = None
        
        # โหลดระบบ
        self._initialize_systems()
        
        logger.info(f"TTS-RVC Core initialized - TTS: {self.tts_available}, RVC: {self.rvc_available}, Device: {self.device}")
        logger.info(f"Performance config: TTS concurrent={self.performance_config.get('tts_max_concurrent', 1)}, RVC batch={self.performance_config.get('rvc_batch_size', 1)}")
    
    def _load_performance_config(self, config: Dict[str, Any] = None) -> Dict[str, Any]:
        """โหลดการตั้งค่าประสิทธิภาพ"""
        if config:
            return config
        
        # ลองโหลดจากไฟล์
        config_file = Path("config/performance_config.json")
        if config_file.exists():
            try:
                import json
                with open(config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Failed to load performance config: {e}")
        
        # ใช้ค่าเริ่มต้น
        return {
            "tts_batch_size": 1,
            "tts_chunk_size": 5000,
            "tts_max_concurrent": 1,
            "rvc_batch_size": 1,
            "rvc_use_half_precision": True,
            "rvc_cache_models": True,
            "audio_sample_rate": 44100,
            "audio_chunk_duration": 10,
            "audio_use_soxr": True,
            "use_multiprocessing": True,
            "max_workers": 1,
            "memory_limit_gb": 2,
            "gpu_memory_fraction": 0.8,
            "gpu_allow_growth": True,
            "gpu_mixed_precision": True
        }
    
    def setup_device(self, device: str = None, use_gpu: bool = True, gpu_id: int = 0):
        """
        ตั้งค่าอุปกรณ์ที่ใช้ประมวลผล
        
        Args:
            device: อุปกรณ์ที่ใช้ประมวลผล (cpu, cuda:0, cuda:1, ...) - ถ้าเป็น None จะใช้ค่าตามการกำหนด use_gpu และ gpu_id
            use_gpu: เปิดใช้งาน GPU หรือไม่
            gpu_id: ID ของ GPU ที่ใช้ (0, 1, 2, ...)
        """
        # ตรวจสอบ GPU
        self.gpu_available = False
        self.gpu_info = None
        
        try:
            import torch
            self.gpu_available = torch.cuda.is_available()
            
            if self.gpu_available:
                gpu_count = torch.cuda.device_count()
                
                # เก็บข้อมูล GPU
                self.gpu_info = []
                for i in range(gpu_count):
                    name = torch.cuda.get_device_name(i)
                    memory = torch.cuda.get_device_properties(i).total_memory / (1024**3)
                    self.gpu_info.append({
                        "id": i,
                        "name": name,
                        "memory": memory
                    })
                logger.info(f"Found {gpu_count} GPUs: {', '.join(g['name'] for g in self.gpu_info)}")
        except ImportError:
            logger.warning("PyTorch not available, using CPU only")
        except Exception as e:
            logger.warning(f"Error detecting GPU: {e}")
        
        # กำหนด device
        if device is not None:
            # ใช้ device ที่ระบุโดยตรง
            self.device = device
        elif not use_gpu or not self.gpu_available:
            # ใช้ CPU
            self.device = "cpu"
        else:
            # ใช้ GPU ตาม ID
            try:
                if gpu_id < len(self.gpu_info):
                    self.device = f"cuda:{gpu_id}"
                else:
                    logger.warning(f"GPU ID {gpu_id} not found, using GPU 0 instead")
                    self.device = "cuda:0"
            except:
                self.device = "cuda:0"
        
        # ตั้งค่าสิ่งแวดล้อม
        if "cuda" in self.device and self.gpu_available:
            gpu_id_num = int(self.device.split(":")[-1])
            os.environ["CUDA_VISIBLE_DEVICES"] = str(gpu_id_num)
            logger.info(f"Using GPU {gpu_id_num}: {self.get_gpu_name(gpu_id_num)}")
        else:
            os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
            self.device = "cpu"
            logger.info("Using CPU")
    
    def get_gpu_name(self, gpu_id: int = 0) -> str:
        """ดึงชื่อของ GPU ตาม ID"""
        if self.gpu_info and gpu_id < len(self.gpu_info):
            return self.gpu_info[gpu_id]["name"]
        return "Unknown"
    
    def _initialize_systems(self):
        """เริ่มต้นระบบ TTS และ RVC"""
        # เริ่มต้น TTS
        try:
            import edge_tts
            self.tts_available = True
            logger.info("✅ Edge TTS system loaded")
        except ImportError:
            logger.warning("⚠️ Edge TTS not available")
        
        # เริ่มต้น RVC
        try:
            from .rvc_api import RVCConverter
            self.rvc_instance = RVCConverter(
                device=self.device, 
                models_dir=str(self.models_dir),
                performance_config=self.performance_config
            )
            self.rvc_available = True
            logger.info(f"✅ RVC system loaded on {self.device}")
        except ImportError as e:
            logger.warning(f"⚠️ RVC system not available: {e}")
        except Exception as e:
            logger.warning(f"⚠️ RVC system initialization failed: {e}")
    
    def get_system_status(self) -> Dict[str, Any]:
        """ดึงสถานะระบบ"""
        return {
            "tts_available": self.tts_available,
            "rvc_available": self.rvc_available,
            "device": self.device,
            "gpu_name": self.get_gpu_name(int(self.device.split(':')[-1])) if "cuda" in self.device and self.gpu_available else "CPU",
            "rvc_models_count": len(self.get_available_rvc_models()) if self.rvc_available else 0
        }
    
    async def test_edge_tts_connection(self, voice: str = "th-TH-PremwadeeNeural") -> bool:
        """ทดสอบการเชื่อมต่อ Edge TTS"""
        try:
            import edge_tts
            
            # ทดสอบด้วยข้อความสั้นๆ
            test_text = "สวัสดี"
            communicate = edge_tts.Communicate(text=test_text, voice=voice)
            
            audio_data = b""
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_data += chunk["data"]
            
            if audio_data:
                logger.info(f"Edge TTS connection test successful with voice: {voice}")
                return True
            else:
                logger.error(f"Edge TTS connection test failed - no audio received for voice: {voice}")
                return False
                
        except Exception as e:
            logger.error(f"Edge TTS connection test failed: {e}")
            return False
    
    async def get_available_edge_voices(self) -> List[str]:
        """ดึงรายชื่อ voice ที่มีใน Edge TTS"""
        try:
            import edge_tts
            voices = await edge_tts.list_voices()
            return [voice["ShortName"] for voice in voices]
        except Exception as e:
            logger.error(f"Error getting Edge TTS voices: {e}")
            return []
    
    def get_available_rvc_models(self) -> List[str]:
        """ดึงรายชื่อโมเดล RVC ที่มีอยู่"""
        if not self.rvc_available:
            return []
        
        try:
            return self.rvc_instance.get_available_models()
        except Exception as e:
            logger.error(f"Error getting RVC models: {e}")
            return []
    
    async def generate_tts(self, text: str, voice: str, speed: float = 1.0, 
                          pitch: str = "+0Hz") -> bytes:
        """
        สร้างเสียงจากข้อความด้วย Edge TTS (เวอร์ชันง่าย)
        
        Args:
            text: ข้อความที่ต้องการแปลง
            voice: เสียงที่ใช้ (เช่น th-TH-PremwadeeNeural)
            speed: ความเร็วในการพูด (0.5-2.0)
            pitch: ระดับเสียง (เช่น +0Hz, +10Hz)
            
        Returns:
            bytes: ข้อมูลเสียงในรูปแบบ bytes
        """
        if not self.tts_available:
            raise Exception("TTS system not available")
        
        try:
            import edge_tts
            
            # ตรวจสอบและทำความสะอาดข้อความ
            if not text or not text.strip():
                raise Exception("Text is empty")
            
            cleaned_text = text.strip()
            
            # ปรับ rate สำหรับ speed
            if speed != 1.0:
                rate = f"{speed:+.0%}"
            else:
                rate = "+0%"
            
            logger.info(f"Generating TTS: '{cleaned_text[:50]}...' with voice '{voice}'")
            
            # สร้าง Communicate object
            communicate = edge_tts.Communicate(
                text=cleaned_text,
                voice=voice,
                rate=rate,
                pitch=pitch
            )
            
            # สร้างเสียง
            audio_data = b""
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_data += chunk["data"]
            
            if not audio_data:
                raise Exception("No audio was generated")
            
            logger.info(f"TTS generated: {len(audio_data)} bytes")
            return audio_data
            
        except Exception as e:
            logger.error(f"TTS generation failed: {e}")
            raise Exception(f"TTS generation failed: {str(e)}")
    
    def convert_voice(self, audio_data: bytes, model_name: str, 
                     transpose: int = 0, index_ratio: float = 0.75,
                     f0_method: str = "rmvpe") -> bytes:
        """
        แปลงเสียงด้วย RVC
        
        Args:
            audio_data: ข้อมูลเสียงที่ต้องการแปลง
            model_name: ชื่อโมเดล RVC
            transpose: การขยับ pitch (-12 ถึง 12)
            index_ratio: อัตราส่วน index (0.0-1.0)
            f0_method: วิธีการคำนวณ f0
            
        Returns:
            bytes: ข้อมูลเสียงที่แปลงแล้ว
        """
        if not self.rvc_available:
            raise Exception("RVC system not available")
        
        try:
            # สร้างชื่อไฟล์ที่ไม่ซ้ำกัน
            import time
            timestamp = int(time.time() * 1000)
            temp_input = self.temp_dir / f"rvc_input_{timestamp}.wav"
            temp_output = self.temp_dir / f"rvc_output_{timestamp}.wav"
            
            # บันทึกไฟล์เสียงชั่วคราว
            with open(temp_input, "wb") as f:
                f.write(audio_data)
            
            # แปลงเสียง
            result_path = self.rvc_instance.convert_voice(
                input_path=str(temp_input),
                output_path=str(temp_output),
                model_name=model_name,
                transpose=transpose,
                index_ratio=index_ratio,
                f0_method=f0_method
            )
            
            # อ่านผลลัพธ์
            with open(result_path, "rb") as f:
                converted_audio = f.read()
            
            # ลบไฟล์ชั่วคราว
            temp_input.unlink(missing_ok=True)
            Path(result_path).unlink(missing_ok=True)
            
            logger.info(f"Voice conversion completed: {len(converted_audio)} bytes")
            return converted_audio
            
        except Exception as e:
            logger.error(f"Voice conversion failed: {e}")
            raise Exception(f"Voice conversion failed: {str(e)}")
    
    async def process_unified(self, text: str, tts_voice: str, 
                            enable_rvc: bool = False, rvc_model: str = None,
                            tts_speed: float = 1.0, tts_pitch: str = "+0Hz",
                            rvc_transpose: int = 0, rvc_index_ratio: float = 0.75,
                            rvc_f0_method: str = "rmvpe") -> Dict[str, Any]:
        """
        ประมวลผลรวม TTS + RVC ในคำสั่งเดียว
        
        Args:
            text: ข้อความที่ต้องการแปลง
            tts_voice: เสียง TTS
            enable_rvc: เปิดใช้ RVC หรือไม่
            rvc_model: โมเดล RVC (ถ้าเปิดใช้)
            tts_speed: ความเร็ว TTS
            tts_pitch: ระดับเสียง TTS
            rvc_transpose: การขยับ pitch RVC
            rvc_index_ratio: อัตราส่วน index RVC
            rvc_f0_method: วิธีการ f0 RVC
            
        Returns:
            Dict: ผลลัพธ์รวมทั้งข้อมูลเสียงและสถิติ
        """
        result = {
            "success": False,
            "audio_data": None,
            "processing_steps": [],
            "error": None,
            "stats": {}
        }
        
        try:
            # ขั้นตอนที่ 1: สร้าง TTS
            logger.info("Step 1: Generating TTS...")
            tts_audio = await self.generate_tts(text, tts_voice, tts_speed, tts_pitch)
            result["processing_steps"].append("tts_generation")
            result["stats"]["tts_audio_size"] = len(tts_audio)
            
            final_audio = tts_audio
            
            # ขั้นตอนที่ 2: แปลงเสียงด้วย RVC (ถ้าเปิดใช้)
            if enable_rvc and rvc_model:
                logger.info(f"Step 2: Applying voice conversion with model '{rvc_model}'...")
                try:
                    converted_audio = self.convert_voice(
                        tts_audio, rvc_model, rvc_transpose, 
                        rvc_index_ratio, rvc_f0_method
                    )
                    final_audio = converted_audio
                    result["processing_steps"].append("voice_conversion")
                    result["stats"]["rvc_audio_size"] = len(converted_audio)
                    logger.info(f"Voice conversion successful: {len(converted_audio)} bytes")
                except Exception as rvc_error:
                    logger.error(f"Voice conversion failed: {rvc_error}")
                    result["processing_steps"].append("rvc_failed")
                    # ใช้เสียง TTS เดิม
            
            # ผลลัพธ์
            result.update({
                "success": True,
                "audio_data": final_audio,
                "stats": {
                    **result["stats"],
                    "text_length": len(text),
                    "final_audio_size": len(final_audio),
                    "voice_conversion_applied": "voice_conversion" in result["processing_steps"],
                    "device": self.device
                }
            })
            
            logger.info(f"Unified processing completed: {result['processing_steps']}")
            return result
            
        except Exception as e:
            logger.error(f"Unified processing failed: {e}")
            result.update({
                "success": False,
                "error": str(e)
            })
            return result

# เสียงที่รองรับ
SUPPORTED_VOICES = {
    "th-TH-PremwadeeNeural": {"name": "Premwadee (Thai Female)", "gender": "Female", "language": "Thai"},
    "th-TH-NiranNeural": {"name": "Niran (Thai Male)", "gender": "Male", "language": "Thai"},
    "th-TH-NiwatNeural": {"name": "Niwat (Thai Male)", "gender": "Male", "language": "Thai"},
    "lo-LA-ChanthavongNeural": {"name": "Chanthavong (Lao Male)", "gender": "Male", "language": "Lao"},
    "lo-LA-KeomanyNeural": {"name": "Keomany (Lao Female)", "gender": "Female", "language": "Lao"},
    "en-US-AriaNeural": {"name": "Aria (US Female)", "gender": "Female", "language": "English"},
    "en-US-GuyNeural": {"name": "Guy (US Male)", "gender": "Male", "language": "English"},
    "en-US-JennyNeural": {"name": "Jenny (US Female)", "gender": "Female", "language": "English"},
    "ja-JP-NanamiNeural": {"name": "Nanami (Japanese Female)", "gender": "Female", "language": "Japanese"},
    "zh-CN-XiaoxiaoNeural": {"name": "Xiaoxiao (Chinese Female)", "gender": "Female", "language": "Chinese"}
}

# Helper functions
def create_core_instance(**kwargs) -> TTSRVCCore:
    """สร้าง instance ของ TTS-RVC Core"""
    return TTSRVCCore(**kwargs)

def get_supported_voices() -> Dict[str, Dict[str, str]]:
    """ดึงรายการเสียงที่รองรับ"""
    return SUPPORTED_VOICES
