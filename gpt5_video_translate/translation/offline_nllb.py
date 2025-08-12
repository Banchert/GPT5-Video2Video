from __future__ import annotations
from typing import List
from pathlib import Path
import os

# transformers is heavy; import lazily


def _iso_to_nllb(lang_code: str) -> str:
    code = (lang_code or "").lower()
    mapping = {
        "en": "eng_Latn",
        "th": "tha_Thai",
        "ja": "jpn_Jpan",
        "ko": "kor_Hang",
        "zh": "zho_Hans",
        "zh-cn": "zho_Hans",
        "zh-hans": "zho_Hans",
        "zh-tw": "zho_Hant",
        "zh-hant": "zho_Hant",
        "vi": "vie_Latn",
        "id": "ind_Latn",
        "ms": "zsm_Latn",
        "fr": "fra_Latn",
        "de": "deu_Latn",
        "es": "spa_Latn",
        "pt": "por_Latn",
        "ru": "rus_Cyrl",
        "hi": "hin_Deva",
        "ar": "arb_Arab",
        "tr": "tur_Latn",
        "it": "ita_Latn",
        "pl": "pol_Latn",
        "nl": "nld_Latn",
        "sv": "swe_Latn",
        "fi": "fin_Latn",
        "no": "nob_Latn",
        "da": "dan_Latn",
        "fa": "pes_Arab",
        "he": "heb_Hebr",
        "uk": "ukr_Cyrl",
        "cs": "ces_Latn",
        "ro": "ron_Latn",
        "bg": "bul_Cyrl",
        "hr": "hrv_Latn",
        "sr": "srp_Cyrl",
        "el": "ell_Grek",
        "ur": "urd_Arab",
        "my": "mya_Mymr",
        "km": "khm_Khmr",
        "lo": "lao_Laoo",
        "tl": "tgl_Latn",
    }
    return mapping.get(code, "eng_Latn")


def translate_nllb(
    texts: List[str],
    target_language: str,
    model_name: str,
    models_dir: Path,
    device: str = "cpu",
    batch_size: int = 8,
    hf_token: str | None = None,
    source_language: str | None = None,
) -> List[str]:
    from transformers import AutoTokenizer, AutoModelForSeq2SeqLM, pipeline

    cache_dir = str(models_dir)
    os.environ.setdefault("HF_HOME", cache_dir)
    if hf_token:
        os.environ.setdefault("HF_TOKEN", hf_token)

    tokenizer = AutoTokenizer.from_pretrained(model_name, cache_dir=cache_dir, use_auth_token=hf_token)
    model = AutoModelForSeq2SeqLM.from_pretrained(model_name, cache_dir=cache_dir, use_auth_token=hf_token)

    # Force CPU usage to avoid CUDA errors
    device = "cpu" if device == "auto" else device

    src_nllb = _iso_to_nllb(source_language or "en")
    tgt_nllb = _iso_to_nllb(target_language or "th")

    task = pipeline("translation", model=model, tokenizer=tokenizer, device=0 if device == "cuda" else -1)

    results: List[str] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i+batch_size]
        out = task(batch, src_lang=src_nllb, tgt_lang=tgt_nllb)
        # pipeline returns list of dicts with 'translation_text'
        results.extend([o.get("translation_text", "") for o in out])
    return results 