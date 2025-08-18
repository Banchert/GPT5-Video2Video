"""
OpenRouter Translation Service
Supports both free and premium models for Enhanced Offline and Online modes
"""

from __future__ import annotations
import asyncio
import aiohttp
import time
import json
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

from ..workflow_types import SpeakerSegment, TranslatedSegment
from ..utils.logger import get_logger

logger = get_logger(__name__)

@dataclass
class OpenRouterModel:
    id: str
    name: str
    description: str
    pricing: Dict[str, float]
    context_length: int
    is_free: bool

class OpenRouterTranslator:
    """OpenRouter API translation service"""
    
    BASE_URL = "https://openrouter.ai/api/v1"
    
    # Available models on OpenRouter
    FREE_MODELS = [
        {
            "id": "mistralai/mistral-7b-instruct:free",
            "name": "Mistral 7B Instruct (Free)",
            "description": "Fast and efficient instruction-following model",
            "context_length": 32768,
            "is_free": True
        },
        {
            "id": "meta-llama/llama-3-8b-instruct:free", 
            "name": "Llama 3 8B Instruct (Free)",
            "description": "Meta's latest instruction-tuned model",
            "context_length": 8192,
            "is_free": True
        },
        {
            "id": "huggingfaceh4/zephyr-7b-beta:free",
            "name": "Zephyr 7B Beta (Free)", 
            "description": "Fine-tuned for helpful conversations",
            "context_length": 4096,
            "is_free": True
        },
        {
            "id": "google/gemma-7b-it:free",
            "name": "Gemma 7B IT (Free)",
            "description": "Google's instruction-tuned model",
            "context_length": 8192,
            "is_free": True
        },
        {
            "id": "microsoft/wizardlm-2-8x22b:free",
            "name": "WizardLM 2 8x22B (Free)",
            "description": "Microsoft's advanced reasoning model",
            "context_length": 8192,
            "is_free": True
        }
    ]
    
    # Premium models for Online mode
    PREMIUM_MODELS = [
        {
            "id": "anthropic/claude-3.5-sonnet",
            "name": "Claude 3.5 Sonnet",
            "description": "Anthropic's most advanced model for complex tasks",
            "context_length": 200000,
            "is_free": False,
            "category": "premium"
        },
        {
            "id": "anthropic/claude-3-haiku",
            "name": "Claude 3 Haiku",
            "description": "Fast and efficient Claude model",
            "context_length": 200000,
            "is_free": False,
            "category": "fast"
        },
        {
            "id": "openai/gpt-4o-mini",
            "name": "GPT-4o Mini",
            "description": "OpenAI's efficient GPT-4 variant",
            "context_length": 128000,
            "is_free": False,
            "category": "balanced"
        },
        {
            "id": "openai/gpt-4o",
            "name": "GPT-4o",
            "description": "OpenAI's multimodal flagship model",
            "context_length": 128000,
            "is_free": False,
            "category": "premium"
        },
        {
            "id": "meta-llama/llama-3.1-70b-instruct",
            "name": "Llama 3.1 70B Instruct",
            "description": "Meta's large instruction-tuned model",
            "context_length": 131072,
            "is_free": False,
            "category": "balanced"
        },
        {
            "id": "mistralai/mistral-large",
            "name": "Mistral Large",
            "description": "Mistral's flagship model for complex reasoning",
            "context_length": 128000,
            "is_free": False,
            "category": "premium"
        },
        {
            "id": "google/gemini-pro-1.5",
            "name": "Gemini Pro 1.5",
            "description": "Google's advanced multimodal model",
            "context_length": 1048576,
            "is_free": False,
            "category": "premium"
        }
    ]
    
    def __init__(self, api_key: str, model: str = "mistralai/mistral-7b-instruct:free", fallback_models: Optional[List[str]] = None):
        self.api_key = api_key
        self.model = model
        self.fallback_models = fallback_models or [
            "meta-llama/llama-3-8b-instruct:free",
            "google/gemma-7b-it:free",
            "huggingfaceh4/zephyr-7b-beta:free"
        ]
        self.session: Optional[aiohttp.ClientSession] = None
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    def get_free_models(self) -> List[OpenRouterModel]:
        """Get list of available free models"""
        models = []
        for model_info in self.FREE_MODELS:
            model = OpenRouterModel(
                id=model_info["id"],
                name=model_info["name"],
                description=model_info["description"],
                pricing={"prompt": 0.0, "completion": 0.0},
                context_length=model_info["context_length"],
                is_free=True
            )
            models.append(model)
        return models
    
    def get_premium_models(self) -> List[OpenRouterModel]:
        """Get list of available premium models"""
        models = []
        for model_info in self.PREMIUM_MODELS:
            model = OpenRouterModel(
                id=model_info["id"],
                name=model_info["name"],
                description=model_info["description"],
                pricing={"prompt": 0.01, "completion": 0.03},  # Approximate pricing
                context_length=model_info["context_length"],
                is_free=False
            )
            models.append(model)
        return models
    
    def get_all_models(self, mode: str = "all") -> List[OpenRouterModel]:
        """Get models based on mode (free, premium, or all)"""
        if mode == "free":
            return self.get_free_models()
        elif mode == "premium":
            return self.get_premium_models()
        else:
            return self.get_free_models() + self.get_premium_models()
    
    def get_models_by_category(self, category: str) -> List[OpenRouterModel]:
        """Get models by category (fast, balanced, premium)"""
        all_models = self.get_all_models()
        if category == "free":
            return [m for m in all_models if m.is_free]
        
        # For premium models, check the category from PREMIUM_MODELS
        premium_models = []
        for model_info in self.PREMIUM_MODELS:
            if model_info.get("category") == category:
                model = OpenRouterModel(
                    id=model_info["id"],
                    name=model_info["name"],
                    description=model_info["description"],
                    pricing={"prompt": 0.01, "completion": 0.03},
                    context_length=model_info["context_length"],
                    is_free=False
                )
                premium_models.append(model)
        return premium_models
    
    async def get_available_models(self) -> List[OpenRouterModel]:
        """Fetch available models from OpenRouter API"""
        if not self.session:
            self.session = aiohttp.ClientSession()
        
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            async with self.session.get(f"{self.BASE_URL}/models", headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    models = []
                    
                    for model_data in data.get("data", []):
                        model = OpenRouterModel(
                            id=model_data["id"],
                            name=model_data.get("name", model_data["id"]),
                            description=model_data.get("description", ""),
                            pricing=model_data.get("pricing", {}),
                            context_length=model_data.get("context_length", 4096),
                            is_free=model_data.get("pricing", {}).get("prompt", 1) == 0
                        )
                        models.append(model)
                    
                    logger.info(f"Fetched {len(models)} models from OpenRouter")
                    return models
                else:
                    logger.warning(f"Failed to fetch models: {response.status}")
                    return self.get_free_models()  # Fallback to free models
                    
        except Exception as e:
            logger.error(f"Error fetching OpenRouter models: {e}")
            return self.get_free_models()  # Fallback to free models
    
    async def translate_text(self, text: str, target_language: str, model_override: Optional[str] = None) -> Optional[str]:
        """Translate single text using OpenRouter with fallback support"""
        if not self.session:
            self.session = aiohttp.ClientSession()
        
        # Create translation prompt
        language_names = {
            'th': 'Thai',
            'lo': 'Lao', 
            'en': 'English',
            'ja': 'Japanese',
            'ko': 'Korean',
            'zh': 'Chinese',
            'vi': 'Vietnamese',
            'es': 'Spanish',
            'fr': 'French',
            'de': 'German'
        }
        
        target_lang_name = language_names.get(target_language.lower(), target_language)
        
        prompt = f"""Translate the following text to {target_lang_name}. 
Provide only the translation, no explanations or additional text.
Maintain the original tone and meaning.

Text to translate: {text}

Translation:"""
        
        # Models to try (primary + fallbacks)
        models_to_try = [model_override or self.model] + [m for m in self.fallback_models if m != (model_override or self.model)]
        
        for attempt, model in enumerate(models_to_try):
            try:
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "https://gpt5-video-translate.local",
                    "X-Title": "GPT5 Video Translate"
                }
                
                payload = {
                    "model": model,
                    "messages": [
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    "max_tokens": 500,
                    "temperature": 0.3,
                    "top_p": 0.9
                }
                
                async with self.session.post(f"{self.BASE_URL}/chat/completions", 
                                           headers=headers, json=payload) as response:
                    if response.status == 200:
                        data = await response.json()
                        translated_text = data["choices"][0]["message"]["content"].strip()
                        
                        # Clean up the response (remove any prefixes/suffixes)
                        if translated_text.startswith('"') and translated_text.endswith('"'):
                            translated_text = translated_text[1:-1]
                        
                        # If successful with fallback model, log it
                        if attempt > 0:
                            logger.info(f"Translation successful with fallback model: {model}")
                        
                        return translated_text
                    
                    elif response.status == 429:  # Rate limit
                        logger.warning(f"Rate limit hit for model {model}, waiting...")
                        await asyncio.sleep(2)
                        continue  # Try next model
                    
                    elif response.status in [400, 404, 502, 503]:  # Model unavailable
                        error_text = await response.text()
                        logger.warning(f"Model {model} unavailable ({response.status}): {error_text}")
                        continue  # Try next model
                    
                    else:
                        error_text = await response.text()
                        logger.error(f"OpenRouter API error {response.status} for model {model}: {error_text}")
                        continue  # Try next model
                        
            except Exception as e:
                logger.error(f"Translation error with model {model}: {e}")
                if attempt < len(models_to_try) - 1:
                    logger.info(f"Trying fallback model...")
                    continue
                else:
                    logger.error("All fallback models failed")
                    return None
        
        logger.error("All models failed for translation")
        return None
    
    async def translate_segments(
        self, 
        segments: List[SpeakerSegment], 
        target_language: str,
        batch_size: int = 5
    ) -> List[TranslatedSegment]:
        """Translate multiple segments with batching and rate limiting"""
        
        if not self.session:
            self.session = aiohttp.ClientSession()
        
        translated_segments = []
        
        # Process segments in batches to respect rate limits
        for i in range(0, len(segments), batch_size):
            batch = segments[i:i + batch_size]
            batch_tasks = []
            
            for segment in batch:
                if segment.text and segment.text.strip():
                    task = self.translate_text(segment.text, target_language)
                    batch_tasks.append((segment, task))
                else:
                    # Empty segment, keep original
                    translated_segments.append(TranslatedSegment(
                        base=segment,
                        translated_text=segment.text,
                        target_language=target_language
                    ))
            
            # Execute batch
            if batch_tasks:
                results = await asyncio.gather(*[task for _, task in batch_tasks], 
                                             return_exceptions=True)
                
                for (segment, _), result in zip(batch_tasks, results):
                    if isinstance(result, Exception):
                        logger.error(f"Translation failed for segment: {result}")
                        translated_text = segment.text  # Fallback to original
                    else:
                        translated_text = result or segment.text
                    
                    translated_segments.append(TranslatedSegment(
                        base=segment,
                        translated_text=translated_text,
                        target_language=target_language
                    ))
            
            # Rate limiting between batches (for free models)
            if i + batch_size < len(segments):
                await asyncio.sleep(0.5)  # Small delay between batches
            
            logger.info(f"Translated batch {i//batch_size + 1}/{(len(segments) + batch_size - 1)//batch_size}")
        
        return translated_segments


# Convenience function for backward compatibility
async def translate_segments_openrouter(
    segments: List[SpeakerSegment],
    target_language: str,
    api_key: str,
    model: str = "mistralai/mistral-7b-instruct:free"
) -> List[TranslatedSegment]:
    """
    Translate segments using OpenRouter API
    
    Args:
        segments: List of speaker segments to translate
        target_language: Target language code
        api_key: OpenRouter API key
        model: Model to use for translation
    
    Returns:
        List of translated segments
    """
    async with OpenRouterTranslator(api_key, model) as translator:
        return await translator.translate_segments(segments, target_language)


def get_openrouter_free_models() -> List[Dict[str, Any]]:
    """Get list of free OpenRouter models for UI"""
    translator = OpenRouterTranslator("dummy_key")
    models = translator.get_free_models()
    
    return [
        {
            "id": model.id,
            "name": model.name,
            "description": model.description,
            "context_length": model.context_length,
            "is_free": model.is_free
        }
        for model in models
    ]