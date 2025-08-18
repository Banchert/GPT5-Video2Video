"""
Thai ASR Initializer
Auto initializes Thonburian Whisper model for Thai language
"""

import os
from ..config import Config
from .thai_whisper import enable_thonburian_whisper, setup_thai_asr_environment

def init_thai_asr(config: Config) -> Config:
    """
    Initialize Thai ASR with Thonburian Whisper if target language is Thai
    
    Args:
        config: The configuration object
        
    Returns:
        Updated configuration object
    """
    # Check if Thai is the target language
    if config.target_language and config.target_language.lower().startswith('th'):
        # If Thonburian is explicitly enabled in config or not explicitly disabled
        if config.use_thonburian_whisper or (os.getenv("USE_THONBURIAN_WHISPER", "false").lower() in ("1", "true", "yes")):
            # Set up Thai ASR environment
            setup_thai_asr_environment()
            
            # Enable Thonburian Whisper
            config = enable_thonburian_whisper(config)
            
            print("🇹🇭 เปิดใช้งาน Thonburian Whisper สำหรับการถอดเสียงภาษาไทย")
            print("🇹🇭 Thai ASR enabled with Thonburian Whisper model")
            
    return config
