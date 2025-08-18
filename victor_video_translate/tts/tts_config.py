"""
🔧 TTS Configuration for GPT5 Video Translate
การกำหนดค่า TTS engines และ RVC models
"""

import json
from pathlib import Path
from typing import Dict, List, Any, Optional

class TTSConfig:
    """การจัดการการตั้งค่า TTS"""
    
    def __init__(self, config_file: Optional[Path] = None):
        """
        Args:
            config_file: ไฟล์การตั้งค่า (ถ้าไม่ระบุจะใช้ค่าเริ่มต้น)
        """
        self.config_file = config_file or Path("gpt5_video_translate/tts/tts_config.json")
        self.load_config()
    
    def load_config(self):
        """โหลดการตั้งค่าจากไฟล์"""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    self.config = json.load(f)
            else:
                # ค่าเริ่มต้น
                self.config = self.get_default_config()
                self.save_config()
        except Exception as e:
            print(f"⚠️ Error loading TTS config: {e}, using defaults")
            self.config = self.get_default_config()
    
    def save_config(self):
        """บันทึกการตั้งค่าลงไฟล์"""
        try:
            # สร้างโฟลเดอร์ถ้ายังไม่มี
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"⚠️ Error saving TTS config: {e}")
    
    def get_default_config(self) -> Dict[str, Any]:
        """ได้รับการตั้งค่าเริ่มต้น"""
        return {
            "default_engine": "edge_tts",  # "edge_tts", "gemini_tts", หรือ "victor"
            "fallback_engine": "edge_tts",
            
            # การตั้งค่า Edge TTS
            "edge_tts": {
                "max_concurrent": 2,
                "max_retries": 3,
                "default_voice": "th-TH-PremwadeeNeural",
                "rate_limit_delay": 1.0,
                "enable_cache": True
            },
            
            # การตั้งค่า Gemini TTS (Native)
            "gemini_tts": {
                "model": "gemini-2.5-flash-preview-tts",
                "max_concurrent": 1,
                "max_retries": 2,
                "default_voice": "Kore",  # Gemini native voice
                "enable_cache": True,
                "fallback_to_edge": True,
                "supported_languages": ["th", "en", "zh", "ja", "ko", "es", "fr", "de"]
            },
            
            # การตั้งค่า TTS-VICTOR
            "victor": {
                "models_dir": "logs",
                "device": "auto",  # "auto", "cpu", "cuda:0", etc.
                "use_gpu": True,
                "gpu_id": 0,
                "enable_cache": True,
                "max_concurrent": 1,
                
                # การตั้งค่า RVC
                "rvc": {
                    "enabled": False,
                    "default_model": None,
                    "transpose": 0,
                    "index_ratio": 0.75,
                    "f0_method": "rmvpe"
                },
                
                # การตั้งค่าประสิทธิภาพ
                "performance": {
                    "tts_batch_size": 1,
                    "tts_chunk_size": 5000,
                    "rvc_batch_size": 1,
                    "memory_limit_gb": 4,
                    "gpu_memory_fraction": 0.8
                }
            },
            
            # Voice mapping สำหรับ compatibility
            "voice_mapping": {
                "thai_female": "th-TH-PremwadeeNeural",
                "thai_male": "th-TH-NiwatNeural", 
                "lao_female": "lo-LA-KeomanyNeural",
                "lao_male": "lo-LA-ChanthavongNeural",
                "english_female": "en-US-AriaNeural",
                "english_male": "en-US-GuyNeural"
            },
            
            # Auto-switching rules
            "auto_switch": {
                "enabled": True,
                "edge_tts_failure_threshold": 3,  # หลังจากเกิด error กี่ครั้งให้เปลี่ยน
                "gemini_tts_failure_threshold": 2,
                "victor_fallback_enabled": True,
                "prefer_victor_for_rvc": True
            }
        }
    
    def get_engine_config(self, engine: str) -> Dict[str, Any]:
        """ได้รับการตั้งค่าของ engine"""
        return self.config.get(engine, {})
    
    def set_engine_config(self, engine: str, config: Dict[str, Any]):
        """ตั้งค่า engine"""
        self.config[engine] = config
        self.save_config()
    
    def get_default_engine(self) -> str:
        """ได้รับ engine เริ่มต้น"""
        return self.config.get("default_engine", "edge_tts")
    
    def set_default_engine(self, engine: str):
        """ตั้งค่า engine เริ่มต้น"""
        self.config["default_engine"] = engine
        self.save_config()
    
    def get_rvc_config(self) -> Dict[str, Any]:
        """ได้รับการตั้งค่า RVC"""
        return self.config.get("victor", {}).get("rvc", {})
    
    def set_rvc_config(self, rvc_config: Dict[str, Any]):
        """ตั้งค่า RVC"""
        if "victor" not in self.config:
            self.config["victor"] = {}
        self.config["victor"]["rvc"] = rvc_config
        self.save_config()
    
    def is_rvc_enabled(self) -> bool:
        """ตรวจสอบว่า RVC เปิดอยู่หรือไม่"""
        return self.get_rvc_config().get("enabled", False)
    
    def get_rvc_model(self) -> Optional[str]:
        """ได้รับโมเดล RVC ที่เลือก"""
        return self.get_rvc_config().get("default_model")
    
    def should_auto_switch(self) -> bool:
        """ตรวจสอบว่าควร auto-switch หรือไม่"""
        return self.config.get("auto_switch", {}).get("enabled", True)
    
    def map_voice(self, voice_key: str) -> str:
        """แมป voice key เป็น actual voice name"""
        mapping = self.config.get("voice_mapping", {})
        return mapping.get(voice_key, voice_key)

# Global config instance
_tts_config = None

def get_tts_config(config_file: Optional[Path] = None) -> TTSConfig:
    """ได้รับ TTS config instance"""
    global _tts_config
    if _tts_config is None:
        _tts_config = TTSConfig(config_file)
    return _tts_config

# Convenience functions
def get_default_tts_engine() -> str:
    """ได้รับ TTS engine เริ่มต้น"""
    return get_tts_config().get_default_engine()

def set_default_tts_engine(engine: str):
    """ตั้งค่า TTS engine เริ่มต้น"""
    get_tts_config().set_default_engine(engine)

def is_victor_available() -> bool:
    """ตรวจสอบว่า TTS-VICTOR พร้อมใช้งานหรือไม่"""
    try:
        from .victor_bridge import get_victor_bridge
        bridge = get_victor_bridge()
        status = bridge.get_system_status()
        return status["tts_available"]
    except:
        return False

def is_gemini_tts_available(api_key: str = None) -> bool:
    """ตรวจสอบว่า Gemini TTS พร้อมใช้งานหรือไม่"""
    try:
        # Check if required libraries are available
        from google import genai
        if api_key:
            # Try to create client to verify API key
            client = genai.Client(api_key=api_key)
            return True
        return True  # Libraries are available, but need API key for actual usage
    except ImportError:
        return False
    except Exception as e:
        print(f"Gemini TTS availability check failed: {e}")
        return False

def get_available_tts_engines() -> List[str]:
    """ได้รับรายการ TTS engines ที่พร้อมใช้งาน"""
    engines = ["edge_tts"]  # Edge TTS is always available
    
    if is_gemini_tts_available():
        engines.append("gemini_tts")
    
    if is_victor_available():
        engines.append("victor")
        
    return engines

def get_available_rvc_models() -> List[str]:
    """ได้รับรายการโมเดล RVC ที่มีอยู่"""
    try:
        from .victor_bridge import get_victor_bridge
        bridge = get_victor_bridge()
        return bridge.get_available_models()
    except:
        return []
