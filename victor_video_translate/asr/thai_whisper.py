"""
Thai ASR Support with Thonburian Whisper
Enhanced whisper model fine-tuned specifically for Thai language

Model: airesearch/thonburian-whisper-medium-ts
Source: https://github.com/airesearch-in-th/thonburian-whisper
"""

from pathlib import Path
import os

def enable_thonburian_whisper(config=None):
    """
    Enable Thonburian Whisper model for enhanced Thai ASR
    
    Args:
        config: Optional config object to update
    
    Returns:
        Updated config object with Thonburian Whisper enabled
    """
    if config is None:
        from types import SimpleNamespace
        config = SimpleNamespace()
    
    # Set Thonburian Whisper flag
    config.use_thonburian_whisper = True
    
    # Thonburian works best with these settings
    config.asr_model_size = "medium"  # Fixed to medium (Thonburian is based on medium model)
    
    # Recommended settings for Thai ASR
    if not hasattr(config, 'asr_beam_size') or config.asr_beam_size < 5:
        config.asr_beam_size = 5  # Better accuracy for Thai tones
    
    print("🇹🇭 เปิดใช้งาน Thonburian Whisper สำหรับการถอดเสียงภาษาไทยที่แม่นยำมากขึ้น")
    print("🇹🇭 Enabled Thonburian Whisper for enhanced Thai ASR")
    
    return config

def setup_thai_asr_environment():
    """
    Set up environment for Thai ASR
    """
    # First-time download notification
    if not os.environ.get("THAI_ASR_NOTICE_SHOWN"):
        print("\n" + "=" * 80)
        print("📢 สำหรับการใช้งานครั้งแรก ระบบจะดาวน์โหลดโมเดล Thonburian Whisper (ประมาณ 1.4GB)")
        print("📢 First-time use will download Thonburian Whisper model (approx. 1.4GB)")
        print("=" * 80 + "\n")
        os.environ["THAI_ASR_NOTICE_SHOWN"] = "1"
    
    return True

def update_env_with_thai_support(env_file=".env"):
    """
    Update .env file with Thai ASR support settings
    
    Args:
        env_file: Path to .env file
    """
    path = Path(env_file)
    if not path.exists():
        print(f"⚠️ {env_file} not found, skipping environment update")
        return False
    
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check if Thai ASR support is already configured
        if "USE_THONBURIAN_WHISPER" in content:
            print("✅ Thai ASR support already configured in .env")
            return True
        
        # Add Thai ASR support settings
        thai_settings = """
# Thai ASR support with Thonburian Whisper
USE_THONBURIAN_WHISPER=true
"""
        
        with open(path, 'a', encoding='utf-8') as f:
            f.write(thai_settings)
        
        print("✅ Added Thai ASR support to .env file")
        return True
        
    except Exception as e:
        print(f"❌ Failed to update .env with Thai ASR support: {e}")
        return False
