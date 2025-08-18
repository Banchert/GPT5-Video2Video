from __future__ import annotations
import asyncio
import json
import base64
import wave
from pathlib import Path
import uuid
from typing import Optional, Dict, Any, Callable

try:
    from google import genai
except ImportError:
    genai = None

from ..workflow_types import TranslatedSegment, AudioAsset
from ..utils.ffmpeg import time_stretch
from ..voice.voice_type import VoiceType

SegmentCallback = Optional[Callable[[TranslatedSegment, str, float, float, float], None]]


class GeminiTTS:
    """Gemini TTS Engine using native Gemini 2.5 TTS API with voice selection for different character types"""
    
    def __init__(self, api_key: str):
        if genai is None:
            raise ImportError("Google GenAI library not installed. Run: pip install google-generativeai")
        
        self.client = genai.Client(api_key=api_key)
        self.model = "gemini-2.5-flash-preview-tts"  # Native TTS model
        
        # Native Gemini TTS voice mappings for different character types and languages
        # Using Gemini 2.5 TTS prebuilt voice names
        self.voice_mappings = {
            VoiceType.MALE_ADULT: {
                "th": "Kore",      # Firm voice for Thai male adult
                "lo": "Orus",      # Firm voice for Lao male adult  
                "en": "Puck",      # Upbeat voice for English male adult
                "zh": "Fenrir",    # Excitable voice for Chinese male adult
                "ja": "Iapetus",   # Clear voice for Japanese male adult
                "ko": "Alnilam",   # Firm voice for Korean male adult
            },
            VoiceType.FEMALE_ADULT: {
                "th": "Zephyr",    # Bright voice for Thai female adult
                "lo": "Autonoe",   # Bright voice for Lao female adult
                "en": "Leda",      # Youthful voice for English female adult
                "zh": "Aoede",     # Breezy voice for Chinese female adult
                "ja": "Callirrhoe", # Easy-going voice for Japanese female adult
                "ko": "Vindemiatrix", # Gentle voice for Korean female adult
            },
            VoiceType.MALE_CHILD: {
                "th": "Puck",      # Upbeat voice for Thai male child
                "lo": "Fenrir",    # Excitable voice for Lao male child
                "en": "Laomedeia", # Upbeat voice for English male child
                "zh": "Sadachbia", # Lively voice for Chinese male child
                "ja": "Achird",    # Friendly voice for Japanese male child
                "ko": "Puck",      # Upbeat voice for Korean male child
            },
            VoiceType.FEMALE_CHILD: {
                "th": "Leda",      # Youthful voice for Thai female child
                "lo": "Callirrhoe", # Easy-going voice for Lao female child
                "en": "Sadachbia", # Lively voice for English female child
                "zh": "Leda",      # Youthful voice for Chinese female child
                "ja": "Aoede",     # Breezy voice for Japanese female child
                "ko": "Laomedeia", # Upbeat voice for Korean female child
            },
            VoiceType.MALE_ELDER: {
                "th": "Gacrux",    # Mature voice for Thai male elder
                "lo": "Rasalgethi", # Informative voice for Lao male elder
                "en": "Sadaltager", # Knowledgeable voice for English male elder
                "zh": "Gacrux",    # Mature voice for Chinese male elder
                "ja": "Charon",    # Informative voice for Japanese male elder
                "ko": "Rasalgethi", # Informative voice for Korean male elder
            },
            VoiceType.FEMALE_ELDER: {
                "th": "Schedar",   # Even voice for Thai female elder
                "lo": "Vindemiatrix", # Gentle voice for Lao female elder
                "en": "Sulafat",   # Warm voice for English female elder
                "zh": "Pulcherrima", # Forward voice for Chinese female elder
                "ja": "Umbriel",   # Easy-going voice for Japanese female elder
                "ko": "Sulafat",   # Warm voice for Korean female elder
            }
        }
    
    def _get_voice_for_character(self, voice_type: VoiceType, language: str) -> str:
        """Get appropriate Gemini voice for character type and language"""
        lang_code = language.split('-')[0] if '-' in language else language
        voices = self.voice_mappings.get(voice_type, {})
        return voices.get(lang_code, "Kore")  # Default to Kore (firm voice)
    
    def _write_wave_file(self, filename: str, audio_data: bytes, channels: int = 1, rate: int = 24000, sample_width: int = 2) -> None:
        """Write audio data to WAV file with proper format"""
        with wave.open(filename, "wb") as wf:
            wf.setnchannels(channels)
            wf.setsampwidth(sample_width)
            wf.setframerate(rate)
            wf.writeframes(audio_data)
    
    async def _synthesize_with_gemini(self, text: str, voice_type: VoiceType, language: str) -> bytes:
        """Synthesize speech using native Gemini 2.5 TTS API"""
        voice_name = self._get_voice_for_character(voice_type, language)
        
        # Create character-aware prompt for better voice synthesis
        character_context = self._get_character_context(voice_type)
        
        # Enhanced prompt with character and emotional context
        enhanced_text = f"""Say in {character_context} style: {text}"""
        
        try:
            # Use native Gemini TTS API
            response = self.client.models.generate_content(
                model=self.model,
                contents=enhanced_text,
                config={
                    "response_modalities": ["AUDIO"],
                    "speech_config": {
                        "voice_config": {
                            "prebuilt_voice_config": {
                                "voice_name": voice_name,
                            }
                        }
                    }
                }
            )
            
            # Extract audio data from response
            if response.candidates and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if candidate.content and candidate.content.parts:
                    for part in candidate.content.parts:
                        if hasattr(part, 'inline_data') and part.inline_data:
                            return part.inline_data.data
            
            raise Exception("No audio data found in Gemini TTS response")
            
        except Exception as e:
            # Fallback to Edge TTS if Gemini TTS fails
            print(f"⚠️ Gemini TTS failed: {str(e)}, falling back to Edge TTS")
            return await self._fallback_edge_tts(text, voice_type, language)
    
    def _get_character_context(self, voice_type: VoiceType) -> str:
        """Get character context description for voice synthesis"""
        context_map = {
            VoiceType.MALE_ADULT: "confident, mature, and authoritative",
            VoiceType.FEMALE_ADULT: "warm, clear, and expressive",  
            VoiceType.MALE_CHILD: "energetic, playful, and innocent",
            VoiceType.FEMALE_CHILD: "sweet, cheerful, and youthful",
            VoiceType.MALE_ELDER: "wise, calm, and experienced",
            VoiceType.FEMALE_ELDER: "gentle, caring, and dignified",
            VoiceType.ROBOT: "mechanical, monotone, and robotic",
            VoiceType.GHOST: "spooky, ethereal, and mysterious"
        }
        return context_map.get(voice_type, "natural and conversational")
    
    async def _fallback_edge_tts(self, text: str, voice_type: VoiceType, language: str) -> bytes:
        """Fallback to Edge TTS if Gemini TTS is not available"""
        # Map to Edge TTS voices
        edge_voice_map = {
            VoiceType.MALE_ADULT: {
                "th": "th-TH-NiwatNeural",
                "en": "en-US-DavisNeural",
                "zh": "zh-CN-YunxiNeural",
                "ja": "ja-JP-NanjoNeural",
            },
            VoiceType.FEMALE_ADULT: {
                "th": "th-TH-PremwadeeNeural", 
                "en": "en-US-JennyNeural",
                "zh": "zh-CN-XiaoxiaoNeural",
                "ja": "ja-JP-NanamiNeural",
            }
        }
        
        lang_code = language.split('-')[0] if '-' in language else language
        voices = edge_voice_map.get(voice_type, {})
        voice = voices.get(lang_code, "en-US-JennyNeural")
        
        try:
            import edge_tts
            communicate = edge_tts.Communicate(text, voice=voice)
            temp_path = f"/tmp/gemini_tts_fallback_{uuid.uuid4().hex}.wav"
            await communicate.save(temp_path)
            with open(temp_path, 'rb') as f:
                audio_data = f.read()
            import os
            os.unlink(temp_path)
            return audio_data
        except Exception as e:
            raise Exception(f"Both Gemini TTS and Edge TTS fallback failed: {str(e)}")
    
    async def synthesize_segments(
        self,
        segments: list[TranslatedSegment],
        target_language: str,
        work_dir: Path,
        speaker_profiles: Dict[str, Any] = None,
        on_segment: SegmentCallback = None,
    ) -> list[AudioAsset]:
        """Synthesize speech for all segments using Gemini native TTS API"""
        work_dir.mkdir(parents=True, exist_ok=True)
        assets: list[AudioAsset] = []
        
        print(f"🧠 Starting Gemini TTS synthesis for {len(segments)} segments...")
        
        for i, seg in enumerate(segments):
            print(f"\n🎤 Processing segment {i+1}/{len(segments)}: {seg.base.segment_id}")
            
            # Determine voice type from speaker profile or use default
            voice_type = VoiceType.MALE_ADULT
            if speaker_profiles and seg.base.speaker in speaker_profiles:
                profile = speaker_profiles[seg.base.speaker]
                voice_type = profile.get('voice_type', VoiceType.MALE_ADULT)
            
            # Generate unique filename
            raw = work_dir / f"gemini_tts_{seg.base.segment_id}_{uuid.uuid4().hex}.wav"
            
            try:
                # Synthesize speech with Gemini native TTS
                audio_data = await self._synthesize_with_gemini(
                    seg.translated_text or "",
                    voice_type,
                    target_language
                )
                
                # Save audio file in proper WAV format
                self._write_wave_file(str(raw), audio_data)
                print(f"   ✅ Generated audio: {raw.stat().st_size} bytes")
                
            except Exception as e:
                print(f"   ❌ Gemini TTS failed: {str(e)}")
                # Create silent audio as fallback
                self._write_wave_file(str(raw), b'\x00' * 8000)  # 1 second silence
            
            # Compute durations
            from ..utils.ffmpeg import probe
            try:
                info = probe(str(raw))
                raw_dur = float(info.get("format", {}).get("duration", 0.0)) or 0.001
            except:
                raw_dur = 1.0  # fallback duration
                
            target_dur = max(0.01, seg.base.end_time - seg.base.start_time)
            factor = raw_dur / target_dur if target_dur > 0 else 1.0
            
            # Emit callback for progress tracking
            try:
                if on_segment:
                    on_segment(seg, str(raw), raw_dur, target_dur, factor)
            except Exception as e:
                print(f"   ⚠️ Callback error: {e}")
            
            # Time stretch if needed (significant duration mismatch)
            stretched = work_dir / f"gemini_tts_{seg.base.segment_id}_retime.wav"
            wav_path = raw
            if abs(factor - 1.0) > 0.02:
                try:
                    time_stretch(str(raw), str(stretched), factor)
                    wav_path = stretched
                    print(f"   🔧 Time-stretched: {factor:.3f}x ratio")
                except Exception as e:
                    print(f"   ⚠️ Time stretch failed: {e}, using original")
            
            assets.append(AudioAsset(
                path=str(wav_path),
                start_time=seg.base.start_time,
                end_time=seg.base.end_time
            ))
        
        print(f"\n🎯 Gemini TTS completed: {len(assets)} audio assets created")
        return assets
