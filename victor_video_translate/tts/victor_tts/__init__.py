"""
TTS-VICTOR Integration Module
เอาเฉพาะ TTS และ RVC จาก TTS-VICTOR มาใช้ในระบบหลัก
"""

from .tts_rvc_core import TTSRVCCore
from .rvc_api import RVCConverter
from .model_utils import normalize_model_name, validate_model_exists

__all__ = ['TTSRVCCore', 'RVCConverter', 'normalize_model_name', 'validate_model_exists']
