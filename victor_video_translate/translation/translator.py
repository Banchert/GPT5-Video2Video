from __future__ import annotations
from typing import List
from ..workflow_types import SpeakerSegment, TranslatedSegment
from ..config import Config


def _build_translation_prompt(
    texts: List[str],
    target_language: str,
    allow_profanity: bool = True,
    source_language: str | None = None,
) -> str:
    joined = "\n".join(f"[{i}] {t}" for i, t in enumerate(texts))
    rules = [
        "You are a professional audiovisual translator with expertise in character analysis and emotional context.",
        "First, carefully analyze ALL lines to understand:",
        "  - Character personalities, emotions, and speaking styles",
        "  - Context and relationships between speakers",
        "  - Tone (formal, casual, angry, happy, sad, etc.)",
        "  - Cultural references and idioms",
        "  - Overall narrative flow and story context",
        "",
        "Then translate EACH line while:",
        "  - Preserving character voice and personality",
        "  - Maintaining emotional tone and intensity",
        "  - Adapting cultural references appropriately for target language",
        "  - Keeping natural, conversational flow",
        "  - Ensuring timing suitability for dubbing/subtitles",
        "  - Preserving names, numbers, technical terms accurately",
        "  - Maintaining speaker consistency across the entire text",
        "",
        "Output format:",
        "  - EXACTLY one translated line per input line",
        "  - Same order, no numbering or extra text",
        "  - Natural, fluent target language",
        "  - Character-appropriate speech patterns",
    ]
    if allow_profanity:
        rules.insert(15, "  - Do NOT censor profanity; keep swear words if present.")
    
    lang_line = f"Target language: {target_language}"
    if source_language:
        lang_line += f" | Source language: {source_language}"
    
    prompt = (
        "\n".join(rules)
        + "\n\n"
        + lang_line
        + "\n\n"
        + "TEXTS TO TRANSLATE:\n"
        + joined
        + "\n\n"
        + "Remember: Each line should feel like the same character speaking in the target language, maintaining their unique voice and emotional state."
    )
    return prompt


def _openai_translate_texts(
    texts: List[str],
    target_language: str,
    api_key: str,
    allow_profanity: bool = True,
    model: str = "gpt-4o-mini",
    source_language: str | None = None,
) -> List[str]:
    from openai import OpenAI

    if not api_key or api_key.strip() == "":
        raise ValueError("OpenAI API key is required but not provided")
    
    try:
        client = OpenAI(api_key=api_key)
        prompt = _build_translation_prompt(
            texts, target_language, allow_profanity=allow_profanity, source_language=source_language
        )
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
        )
        content = resp.choices[0].message.content or ""
        lines = [l.strip() for l in content.splitlines() if l.strip()]
        if len(lines) != len(texts):
            lines = lines[: len(texts)] + [""] * max(0, len(texts) - len(lines))
        return lines
    except Exception as e:
        if "401" in str(e) or "authentication" in str(e).lower():
            raise ValueError(f"Invalid OpenAI API key: {str(e)}")
        elif "quota" in str(e).lower() or "billing" in str(e).lower():
            raise ValueError(f"OpenAI API quota exceeded: {str(e)}")
        else:
            raise ValueError(f"OpenAI API error: {str(e)}")


def _gemini_translate_texts(
    texts: List[str],
    target_language: str,
    api_key: str,
    allow_profanity: bool = True,
    model_name: str = "gemini-pro",
    source_language: str | None = None,
) -> List[str]:
    import google.generativeai as genai

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(model_name)
    
    prompt = _build_translation_prompt(
        texts, target_language, allow_profanity=allow_profanity, source_language=source_language
    )
    
    response = model.generate_content(prompt)
    content = response.text or ""
    lines = [l.strip() for l in content.splitlines() if l.strip()]
    if len(lines) != len(texts):
        lines = lines[: len(texts)] + [""] * max(0, len(texts) - len(lines))
    return lines


def _openrouter_translate_texts(
    texts: List[str],
    target_language: str,
    api_key: str,
    model: str = "openai/gpt-4o-mini",
    allow_profanity: bool = True,
    source_language: str | None = None,
) -> List[str]:
    from openai import OpenAI

    # OpenRouter uses OpenAI-compatible API
    client = OpenAI(
        api_key=api_key,
        base_url="https://openrouter.ai/api/v1"
    )
    
    prompt = _build_translation_prompt(
        texts, target_language, allow_profanity=allow_profanity, source_language=source_language
    )
    
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    )
    content = resp.choices[0].message.content or ""
    lines = [l.strip() for l in content.splitlines() if l.strip()]
    if len(lines) != len(texts):
        lines = lines[: len(texts)] + [""] * max(0, len(texts) - len(lines))
    return lines


def _offline_translate_texts(texts: List[str], target_language: str, cfg: Config, source_language: str | None = None) -> List[str]:
    from .offline_nllb import translate_nllb
    return translate_nllb(
        texts,
        target_language,
        cfg.offline_model_name,
        cfg.models_dir,
        cfg.offline_device,
        cfg.offline_batch_size,
        cfg.huggingface_token,
        source_language=source_language,
    )


def translate_segments_backend(segments: List[SpeakerSegment], target_language: str, backend: str, api_key: str | None, cfg: Config | None = None) -> List[TranslatedSegment]:
    if not segments:
        return []
    texts = [s.text for s in segments]
    source_language = segments[0].language if segments and getattr(segments[0], 'language', None) else None
    if backend == "openai" and api_key:
        translated = _openai_translate_texts(texts, target_language, api_key, allow_profanity=(cfg.translation_allow_profanity if cfg else True), model=(cfg.openai_model if cfg else "gpt-4o-mini"), source_language=source_language)
    elif backend == "gemini" and api_key:
        translated = _gemini_translate_texts(texts, target_language, api_key, allow_profanity=(cfg.translation_allow_profanity if cfg else True), model_name=(cfg.gemini_model if cfg else "gemini-pro"), source_language=source_language)
    elif backend == "openrouter" and api_key:
        model = cfg.openrouter_model if cfg else "openai/gpt-4o-mini"
        translated = _openrouter_translate_texts(texts, target_language, api_key, model, allow_profanity=(cfg.translation_allow_profanity if cfg else True), source_language=source_language)
    else:
        if cfg is None:
            raise RuntimeError("Offline translation requires Config")
        translated = _offline_translate_texts(texts, target_language, cfg, source_language=source_language)
    out: List[TranslatedSegment] = []
    for s, t in zip(segments, translated):
        out.append(TranslatedSegment(base=s, translated_text=t, target_language=target_language))
    return out 