from __future__ import annotations
import asyncio
import json
import base64
from pathlib import Path
import uuid
from typing import Optional, Dict, Any, Callable
import google.generativeai as genai
from ..workflow_types import TranslatedSegment, AudioAsset
from ..utils.ffmpeg import time_stretch
from ..voice.voice_type import VoiceType

SegmentCallback = Optional[Callable[[TranslatedSegment, str, float, float, float], None]]


class GeminiTTS:
    """Gemini TTS Engine with voice selection for different character types"""
    
    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-1.5-pro')
        
        # Voice mappings for different character types and languages
        self.voice_mappings = {
            VoiceType.MALE_ADULT: {
                "th": "th-TH-NiwatNeural",
                "lo": "lo-LA-Standard-A",
                "en": "en-US-DavisNeural",
                "zh": "zh-CN-YunxiNeural",
                "ja": "ja-JP-NanjoNeural",
                "ko": "ko-KR-InJoonNeural",
            },
            VoiceType.FEMALE_ADULT: {
                "th": "th-TH-PremwadeeNeural",
                "lo": "lo-LA-Standard-A",
                "en": "en-US-JennyNeural",
                "zh": "zh-CN-XiaoxiaoNeural",
                "ja": "ja-JP-NanamiNeural",
                "ko": "ko-KR-SunHiNeural",
            },
            VoiceType.MALE_CHILD: {
                "th": "th-TH-NiwatNeural",  # Use adult voice with higher pitch
                "lo": "lo-LA-Standard-A",
                "en": "en-US-DavisNeural",
                "zh": "zh-CN-YunxiNeural",
                "ja": "ja-JP-NanjoNeural",
                "ko": "ko-KR-InJoonNeural",
            },
            VoiceType.FEMALE_CHILD: {
                "th": "th-TH-PremwadeeNeural",
                "lo": "lo-LA-Standard-A",
                "en": "en-US-JennyNeural",
                "zh": "zh-CN-XiaoxiaoNeural",
                "ja": "ja-JP-NanamiNeural",
                "ko": "ko-KR-SunHiNeural",
            },
            VoiceType.MALE_ELDER: {
                "th": "th-TH-NiwatNeural",
                "lo": "lo-LA-Standard-A",
                "en": "en-US-DavisNeural",
                "zh": "zh-CN-YunxiNeural",
                "ja": "ja-JP-NanjoNeural",
                "ko": "ko-KR-InJoonNeural",
            },
            VoiceType.FEMALE_ELDER: {
                "th": "th-TH-PremwadeeNeural",
                "lo": "lo-LA-Standard-A",
                "en": "en-US-JennyNeural",
                "zh": "zh-CN-XiaoxiaoNeural",
                "ja": "ja-JP-NanamiNeural",
                "ko": "ko-KR-SunHiNeural",
            }
        }
    
    def _get_voice_for_character(self, voice_type: VoiceType, language: str) -> str:
        """Get appropriate voice for character type and language"""
        lang_code = language.split('-')[0] if '-' in language else language
        voices = self.voice_mappings.get(voice_type, {})
        return voices.get(lang_code, "en-US-JennyNeural")
    
    async def _synthesize_with_gemini(self, text: str, voice_type: VoiceType, language: str) -> bytes:
        """Synthesize speech using Gemini API"""
        voice = self._get_voice_for_character(voice_type, language)
        
        # Create enhanced prompt for Gemini TTS with character context
        prompt = f"""
        Generate high-quality speech audio for audiovisual content with the following specifications:
        
        CHARACTER ANALYSIS:
        - Voice Type: {voice_type.value}
        - Language: {language}
        - Target Voice: {voice}
        
        TEXT TO SYNTHESIZE: "{text}"
        
        REQUIREMENTS:
        1. Analyze the character's personality and emotional state from the text
        2. Consider the voice type characteristics:
           - Male Adult: Confident, mature, authoritative
           - Female Adult: Warm, clear, expressive
           - Male Child: Energetic, playful, innocent
           - Female Child: Sweet, cheerful, youthful
           - Male Elder: Wise, calm, experienced
           - Female Elder: Gentle, caring, dignified
        
        3. Emotional Context: Match the emotional tone of the text
        4. Speaking Style: Natural, conversational, suitable for dubbing
        5. Timing: Ensure the synthesized speech fits the original timing
        6. Character Consistency: Maintain the same voice personality throughout
        
        Please generate speech audio that perfectly captures the character's essence, emotional state, and speaking style while maintaining natural fluency in {language}.
        """
        
        try:
            # Note: This is a placeholder - actual Gemini TTS API call would go here
            # For now, we'll use Edge TTS as fallback since Gemini TTS is not yet publicly available
            import edge_tts
            communicate = edge_tts.Communicate(text, voice=voice)
            
            # Create temporary file
            temp_path = f"/tmp/gemini_tts_{uuid.uuid4().hex}.wav"
            await communicate.save(temp_path)
            
            # Read the audio file
            with open(temp_path, 'rb') as f:
                audio_data = f.read()
            
            # Clean up
            import os
            os.unlink(temp_path)
            
            return audio_data
            
        except Exception as e:
            raise Exception(f"Gemini TTS synthesis failed: {str(e)}")
    
    async def synthesize_segments(
        self,
        segments: list[TranslatedSegment],
        target_language: str,
        work_dir: Path,
        speaker_profiles: Dict[str, Any] = None,
        on_segment: SegmentCallback = None,
    ) -> list[AudioAsset]:
        """Synthesize speech for all segments using Gemini TTS"""
        work_dir.mkdir(parents=True, exist_ok=True)
        assets: list[AudioAsset] = []
        
        for seg in segments:
            # Determine voice type from speaker profile or use default
            voice_type = VoiceType.MALE_ADULT
            if speaker_profiles and seg.base.speaker in speaker_profiles:
                profile = speaker_profiles[seg.base.speaker]
                voice_type = profile.get('voice_type', VoiceType.MALE_ADULT)
            
            # Generate unique filename
            raw = work_dir / f"gemini_tts_{seg.base.segment_id}_{uuid.uuid4().hex}.wav"
            
            # Synthesize speech
            audio_data = await self._synthesize_with_gemini(
                seg.translated_text or "",
                voice_type,
                target_language
            )
            
            # Save audio file
            with open(raw, 'wb') as f:
                f.write(audio_data)
            
            # Compute durations
            from ..utils.ffmpeg import probe
            info = probe(str(raw))
            raw_dur = float(info.get("format", {}).get("duration", 0.0)) or 0.001
            target_dur = max(0.01, seg.base.end_time - seg.base.start_time)
            factor = raw_dur / target_dur if target_dur > 0 else 1.0
            
            # Emit callback
            try:
                if on_segment:
                    on_segment(seg, str(raw), raw_dur, target_dur, factor)
            except Exception:
                pass
            
            # Time stretch if needed
            stretched = work_dir / f"gemini_tts_{seg.base.segment_id}_retime.wav"
            wav_path = raw
            if abs(factor - 1.0) > 0.02:
                time_stretch(str(raw), str(stretched), factor)
                wav_path = stretched
            
            assets.append(AudioAsset(
                path=str(wav_path),
                start_time=seg.base.start_time,
                end_time=seg.base.end_time
            ))
        
        return assets
