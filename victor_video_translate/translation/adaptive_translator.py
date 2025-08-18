"""
Advanced Translation & Adaptation System
AI-powered localization with context awareness and natural language adaptation
"""

from __future__ import annotations
import asyncio
import json
from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass
import logging

from ..workflow_types import SpeakerSegment, TranslatedSegment
from ..utils.logger import get_logger

logger = get_logger(__name__)

@dataclass
class AdaptationConfig:
    """Configuration for translation adaptation"""
    target_language: str = "th"
    target_language_name: str = "Thai"
    content_type: str = "general"  # general, movie, documentary, news, conversation
    tone_style: str = "natural"  # formal, natural, casual, dramatic
    preserve_speaker_style: bool = True
    enable_localization: bool = True
    enable_cultural_adaptation: bool = True
    max_context_segments: int = 3
    
class AdaptiveTranslator:
    """Advanced AI translator with context awareness and adaptation"""
    
    LANGUAGE_NAMES = {
        'th': 'Thai', 'lo': 'Lao', 'en': 'English', 'ja': 'Japanese',
        'ko': 'Korean', 'zh': 'Chinese', 'vi': 'Vietnamese', 'es': 'Spanish',
        'fr': 'French', 'de': 'German', 'it': 'Italian', 'pt': 'Portuguese'
    }
    
    CONTENT_TYPE_PROMPTS = {
        'movie': 'This is dialogue from a movie. Maintain dramatic tone and natural conversation flow.',
        'documentary': 'This is narration from a documentary. Use clear, informative language.',
        'news': 'This is news content. Use formal, accurate language.',
        'conversation': 'This is casual conversation. Use natural, everyday language.',
        'general': 'This is general content. Use natural, appropriate language.'
    }
    
    def __init__(self, provider: str, api_key: str, model: str, config: AdaptationConfig):
        self.provider = provider.lower()
        self.api_key = api_key
        self.model = model
        self.config = config
        
        # Initialize API clients
        if self.provider == 'openai':
            self._init_openai()
        elif self.provider == 'gemini':
            self._init_gemini()
        elif self.provider == 'openrouter':
            self._init_openrouter()
        else:
            raise ValueError(f"Unsupported provider: {provider}")
    
    def _init_openai(self):
        """Initialize OpenAI client"""
        try:
            import openai
            self.client = openai.AsyncOpenAI(api_key=self.api_key)
            logger.info("OpenAI client initialized for adaptive translation")
        except ImportError:
            raise ImportError("OpenAI library not available. Install with: pip install openai")
    
    def _init_gemini(self):
        """Initialize Gemini client"""
        try:
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            self.client = genai.GenerativeModel(self.model)
            logger.info("Gemini client initialized for adaptive translation")
        except ImportError:
            raise ImportError("Google AI library not available. Install with: pip install google-generativeai")
    
    def _init_openrouter(self):
        """Initialize OpenRouter client"""
        try:
            import openai
            self.client = openai.AsyncOpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=self.api_key
            )
            logger.info("OpenRouter client initialized for adaptive translation")
        except ImportError:
            raise ImportError("OpenAI library not available for OpenRouter. Install with: pip install openai")
    
    def _build_adaptation_prompt(self, segments_context: List[Dict], target_segments: List[Dict]) -> str:
        """Build comprehensive prompt for translation and adaptation"""
        
        target_lang_name = self.LANGUAGE_NAMES.get(self.config.target_language, self.config.target_language_name)
        content_hint = self.CONTENT_TYPE_PROMPTS.get(self.config.content_type, self.CONTENT_TYPE_PROMPTS['general'])
        
        prompt = f"""You are an expert translator and localization specialist. Your task is to translate and adapt dialogue/content to {target_lang_name} with high cultural sensitivity and naturalness.

## Translation Requirements:
1. **Accuracy**: Translate the meaning accurately while preserving the original intent
2. **Naturalness**: Make it sound natural for native {target_lang_name} speakers
3. **Context Awareness**: Consider the conversation flow and speaker relationships
4. **Cultural Adaptation**: Adapt cultural references and expressions appropriately
5. **Tone Preservation**: Maintain the emotional tone and speaking style
6. **Timestamp Preservation**: Keep the exact same timing information

## Content Context:
{content_hint}

## Style Guidelines:
- Tone: {self.config.tone_style}
- Preserve speaker characteristics: {self.config.preserve_speaker_style}
- Enable cultural localization: {self.config.enable_localization}

"""
        
        # Add context segments if available
        if segments_context:
            prompt += "\n## Previous Context:\n"
            for i, seg in enumerate(segments_context):
                prompt += f"[{seg['start']:.1f}s - {seg['end']:.1f}s] {seg['speaker']}: {seg['text']}\n"
        
        # Add target segments to translate
        prompt += f"\n## Segments to Translate:\n"
        for i, seg in enumerate(target_segments):
            prompt += f"[{seg['start']:.1f}s - {seg['end']:.1f}s] {seg['speaker']}: {seg['text']}\n"
        
        # Add output format instructions
        prompt += f"""
## Output Format:
Return ONLY a valid JSON array with the translated segments. Each segment must have exactly these fields:
- "start": float (exact same as input)
- "end": float (exact same as input) 
- "speaker": string (exact same as input)
- "text": string (translated and adapted text in {target_lang_name})

Example output:
[
  {{"start": 0.0, "end": 4.5, "speaker": "spk1", "text": "หวัดดี เป็นยังไงบ้าง?"}},
  {{"start": 4.5, "end": 9.0, "speaker": "spk2", "text": "สบายดี ขอบใจนะ!"}}
]

## Important Notes:
- Use natural, conversational {target_lang_name}
- Adapt expressions and idioms culturally
- Maintain speaker personalities and relationships
- Keep responses concise but natural
- Do NOT include any text outside the JSON array
- Ensure proper JSON formatting
"""
        
        return prompt
    
    async def _call_api(self, prompt: str) -> str:
        """Call the appropriate API based on provider"""
        try:
            if self.provider == 'openai' or self.provider == 'openrouter':
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.3,
                    max_tokens=1500,
                    response_format={"type": "json_object"} if self.provider == 'openai' else None
                )
                return response.choices[0].message.content.strip()
                
            elif self.provider == 'gemini':
                # Synchronous call for Gemini (wrapped in async)
                response = await asyncio.to_thread(
                    self.client.generate_content,
                    prompt,
                    generation_config={
                        "temperature": 0.3,
                        "max_output_tokens": 1500,
                    }
                )
                return response.text.strip()
                
        except Exception as e:
            logger.error(f"API call failed for {self.provider}: {e}")
            raise
    
    def _parse_api_response(self, response: str, fallback_segments: List[Dict]) -> List[Dict]:
        """Parse and validate API response"""
        try:
            # Clean up response - extract JSON if wrapped in markdown
            if '```json' in response:
                start = response.find('```json') + 7
                end = response.find('```', start)
                response = response[start:end].strip()
            elif '```' in response:
                start = response.find('```') + 3
                end = response.find('```', start)
                response = response[start:end].strip()
            
            # Remove any text before/after JSON
            response = response.strip()
            if not response.startswith('['):
                # Find the first [ and last ]
                start = response.find('[')
                end = response.rfind(']') + 1
                if start >= 0 and end > start:
                    response = response[start:end]
            
            # Parse JSON
            segments = json.loads(response)
            
            # Validate structure
            if not isinstance(segments, list):
                raise ValueError("Response is not a list")
            
            validated_segments = []
            for i, seg in enumerate(segments):
                if not isinstance(seg, dict):
                    raise ValueError(f"Segment {i} is not a dictionary")
                
                required_fields = ['start', 'end', 'speaker', 'text']
                for field in required_fields:
                    if field not in seg:
                        raise ValueError(f"Segment {i} missing field: {field}")
                
                # Ensure proper types
                validated_seg = {
                    'start': float(seg['start']),
                    'end': float(seg['end']),
                    'speaker': str(seg['speaker']),
                    'text': str(seg['text']).strip()
                }
                
                # Validate timing
                if validated_seg['start'] < 0 or validated_seg['end'] <= validated_seg['start']:
                    raise ValueError(f"Invalid timing in segment {i}")
                
                # Validate text is not empty
                if not validated_seg['text']:
                    logger.warning(f"Empty translation for segment {i}, using fallback")
                    validated_seg['text'] = fallback_segments[i]['text']
                
                validated_segments.append(validated_seg)
            
            logger.info(f"Successfully parsed {len(validated_segments)} translated segments")
            return validated_segments
            
        except Exception as e:
            logger.error(f"Failed to parse API response: {e}")
            logger.error(f"Raw response: {response[:200]}...")
            # Return fallback segments with original text
            return fallback_segments
    
    async def translate_segments_batch(
        self, 
        segments: List[SpeakerSegment], 
        start_idx: int = 0,
        batch_size: int = 5
    ) -> List[TranslatedSegment]:
        """Translate segments in batches with context awareness"""
        
        all_translated = []
        
        for i in range(0, len(segments), batch_size):
            batch_segments = segments[i:i + batch_size]
            
            # Prepare context (previous segments)
            context_start = max(0, i - self.config.max_context_segments)
            context_segments = []
            
            if i > 0 and self.config.max_context_segments > 0:
                for ctx_seg in segments[context_start:i]:
                    context_segments.append({
                        'start': ctx_seg.start_time,
                        'end': ctx_seg.end_time,
                        'speaker': ctx_seg.speaker,
                        'text': ctx_seg.text
                    })
            
            # Prepare target segments for translation
            target_segments = []
            for seg in batch_segments:
                target_segments.append({
                    'start': seg.start_time,
                    'end': seg.end_time,
                    'speaker': seg.speaker,
                    'text': seg.text
                })
            
            try:
                # Build prompt and call API
                prompt = self._build_adaptation_prompt(context_segments, target_segments)
                response = await self._call_api(prompt)
                
                # Parse response
                translated_batch = self._parse_api_response(response, target_segments)
                
                # Convert to TranslatedSegment objects
                for j, (original_seg, translated_data) in enumerate(zip(batch_segments, translated_batch)):
                    translated_seg = TranslatedSegment(
                        base=original_seg,
                        translated_text=translated_data['text'],
                        target_language=self.config.target_language
                    )
                    all_translated.append(translated_seg)
                
                logger.info(f"Translated batch {i//batch_size + 1}: {len(translated_batch)} segments")
                
                # Small delay to respect rate limits
                if i + batch_size < len(segments):
                    await asyncio.sleep(0.5)
                    
            except Exception as e:
                logger.error(f"Translation batch {i//batch_size + 1} failed: {e}")
                
                # Fallback: use original text
                for seg in batch_segments:
                    fallback_seg = TranslatedSegment(
                        base=seg,
                        translated_text=seg.text,  # Keep original text
                        target_language=self.config.target_language
                    )
                    all_translated.append(fallback_seg)
        
        return all_translated
    
    async def translate_segments(self, segments: List[SpeakerSegment]) -> List[TranslatedSegment]:
        """Main translation method with adaptation"""
        logger.info(f"Starting adaptive translation: {len(segments)} segments to {self.config.target_language}")
        logger.info(f"Using {self.provider} ({self.model}) with {self.config.content_type} content type")
        
        if not segments:
            return []
        
        try:
            return await self.translate_segments_batch(segments)
        except Exception as e:
            logger.error(f"Adaptive translation failed: {e}")
            # Ultimate fallback: return original segments
            fallback_segments = []
            for seg in segments:
                fallback_seg = TranslatedSegment(
                    base=seg,
                    translated_text=seg.text,
                    target_language=self.config.target_language
                )
                fallback_segments.append(fallback_seg)
            return fallback_segments


# Factory function for easy integration
async def create_adaptive_translator(
    provider: str,
    api_key: str, 
    model: str,
    target_language: str = "th",
    content_type: str = "general",
    tone_style: str = "natural"
) -> AdaptiveTranslator:
    """Factory function to create adaptive translator"""
    
    config = AdaptationConfig(
        target_language=target_language,
        target_language_name=AdaptiveTranslator.LANGUAGE_NAMES.get(target_language, target_language),
        content_type=content_type,
        tone_style=tone_style,
        preserve_speaker_style=True,
        enable_localization=True,
        enable_cultural_adaptation=True,
        max_context_segments=3
    )
    
    return AdaptiveTranslator(provider, api_key, model, config)


# Convenience wrapper function
async def translate_segments_adaptive(
    segments: List[SpeakerSegment],
    provider: str,
    api_key: str,
    model: str,
    target_language: str = "th",
    content_type: str = "general",
    tone_style: str = "natural"
) -> List[TranslatedSegment]:
    """
    Translate segments using adaptive AI translation
    
    Args:
        segments: List of speaker segments to translate
        provider: API provider (openai, gemini, openrouter)
        api_key: API key for the provider
        model: Model name to use
        target_language: Target language code
        content_type: Type of content (movie, documentary, news, conversation, general)
        tone_style: Translation tone (formal, natural, casual, dramatic)
    
    Returns:
        List of translated segments
    """
    translator = await create_adaptive_translator(
        provider=provider,
        api_key=api_key,
        model=model,
        target_language=target_language,
        content_type=content_type,
        tone_style=tone_style
    )
    
    return await translator.translate_segments(segments)