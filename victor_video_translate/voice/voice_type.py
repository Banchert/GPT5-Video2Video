"""
Voice Type definitions for the video translation system
"""

from enum import Enum
import json


class VoiceType(Enum):
    """ประเภทเสียงสำหรับ TTS"""
    MALE_ADULT = "male_adult"
    FEMALE_ADULT = "female_adult"
    MALE_CHILD = "male_child"
    FEMALE_CHILD = "female_child"
    MALE_ELDER = "male_elder"
    FEMALE_ELDER = "female_elder"
    ROBOT = "robot"
    GHOST = "ghost"
    
    def __str__(self):
        return self.value
    
    def __repr__(self):
        return f"VoiceType.{self.name}"
    
    def to_dict(self):
        """แปลงเป็น dictionary สำหรับ JSON serialization"""
        return {
            "value": self.value,
            "name": self.name,
            "display_name": self.get_display_name()
        }
    
    @classmethod
    def from_string(cls, value: str) -> 'VoiceType':
        """สร้าง VoiceType จาก string"""
        try:
            return cls(value)
        except ValueError:
            return cls.MALE_ADULT  # default fallback
    
    def get_display_name(self) -> str:
        """ชื่อที่แสดงบน UI"""
        names = {
            VoiceType.MALE_ADULT: "ชายวัยผู้ใหญ่",
            VoiceType.FEMALE_ADULT: "หญิงวัยผู้ใหญ่",
            VoiceType.MALE_CHILD: "ชายวัยเด็ก",
            VoiceType.FEMALE_CHILD: "หญิงวัยเด็ก",
            VoiceType.MALE_ELDER: "ชายวัยสูงอายุ",
            VoiceType.FEMALE_ELDER: "หญิงวัยสูงอายุ",
            VoiceType.ROBOT: "หุ่นยนต์",
            VoiceType.GHOST: "ผี/วิญญาณ",
        }
        return names.get(self, "ไม่ทราบ")
    
    def get_edge_tts_voice(self, language: str = "th") -> str:
        """เลือกเสียง Edge TTS ที่เหมาะสม"""
        voice_mappings = {
            VoiceType.MALE_ADULT: {
                "th": "th-TH-NiwatNeural",
                "en": "en-US-DavisNeural",
                "ja": "ja-JP-NanjoNeural"
            },
            VoiceType.FEMALE_ADULT: {
                "th": "th-TH-PremwadeeNeural",
                "en": "en-US-JennyNeural",
                "ja": "ja-JP-NanamiNeural"
            },
            VoiceType.MALE_CHILD: {
                "th": "th-TH-NiwatNeural",
                "en": "en-US-DavisNeural",
                "ja": "ja-JP-NanjoNeural"
            },
            VoiceType.FEMALE_CHILD: {
                "th": "th-TH-PremwadeeNeural",
                "en": "en-US-JennyNeural",
                "ja": "ja-JP-NanamiNeural"
            },
            VoiceType.MALE_ELDER: {
                "th": "th-TH-NiwatNeural",
                "en": "en-US-DavisNeural",
                "ja": "ja-JP-NanjoNeural"
            },
            VoiceType.FEMALE_ELDER: {
                "th": "th-TH-PremwadeeNeural",
                "en": "en-US-JennyNeural",
                "ja": "ja-JP-NanamiNeural"
            },
            # For special effects, pick base voice; effect filter will transform timbre later
            VoiceType.ROBOT: {
                "th": "th-TH-NiwatNeural",
                "en": "en-US-DavisNeural",
                "ja": "ja-JP-NanjoNeural"
            },
            VoiceType.GHOST: {
                "th": "th-TH-PremwadeeNeural",
                "en": "en-US-JennyNeural",
                "ja": "ja-JP-NanamiNeural"
            },
        }
        
        language_code = language.split('-')[0] if '-' in language else language
        
        if self in voice_mappings:
            return voice_mappings[self].get(language_code, "en-US-JennyNeural")
        
        return "en-US-JennyNeural"  # fallback


# Custom JSON encoder สำหรับ VoiceType
class VoiceTypeEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, VoiceType):
            return obj.to_dict()
        return super().default(obj)
