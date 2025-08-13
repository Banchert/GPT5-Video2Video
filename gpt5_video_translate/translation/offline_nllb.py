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
    """
    Offline translation using NLLB. If transformers/models are unavailable,
    gracefully fall back to identity translation so downstream steps can proceed.
    """
    try:
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM, pipeline
    except Exception as e:
        print(f"⚠️ transformers not available for NLLB ({e}); falling back to identity translation")
        # Fallback: return original texts (ensures steps 8-10 still function)
        return list(texts)

    cache_dir = str(models_dir)
    os.environ.setdefault("HF_HOME", cache_dir)
    if hf_token:
        os.environ.setdefault("HF_TOKEN", hf_token)

    try:
        tokenizer = AutoTokenizer.from_pretrained(model_name, cache_dir=cache_dir, use_auth_token=hf_token)
        model = AutoModelForSeq2SeqLM.from_pretrained(model_name, cache_dir=cache_dir, use_auth_token=hf_token)
    except Exception as e:
        print(f"⚠️ Failed to load NLLB model '{model_name}': {e}")
        print("🔄 Falling back to identity translation (no model)")
        return list(texts)

    # Use GPU if available and working properly, fallback to CPU
    if device == "auto":
        try:
            import torch
            if torch.cuda.is_available():
                try:
                    # Test CUDA functionality with proper cleanup
                    test_tensor = torch.tensor([1.0]).cuda()
                    _ = test_tensor * 2
                    del test_tensor
                    torch.cuda.empty_cache()
                    device = "cuda"
                    print(f"✅ Using CUDA for NLLB translation (GPU: {torch.cuda.get_device_name()})")
                except RuntimeError as e:
                    if "out of memory" in str(e).lower():
                        print(f"⚠️ GPU out of memory for NLLB: {e}")
                        print("🔄 Falling back to CPU for NLLB translation")
                        device = "cpu"
                    else:
                        print(f"⚠️ CUDA runtime error for NLLB: {e}")
                        print("🔄 Falling back to CPU for NLLB translation")
                        device = "cpu"
                except Exception as e:
                    print(f"⚠️ CUDA test failed for NLLB: {e}")
                    print("🔄 Falling back to CPU for NLLB translation")
                    device = "cpu"
            else:
                print("💡 CUDA not available, using CPU for NLLB translation")
                device = "cpu"
        except Exception as e:
            print(f"⚠️ Torch check failed: {e}")
            device = "cpu"

    src_nllb = _iso_to_nllb(source_language or "en")
    tgt_nllb = _iso_to_nllb(target_language or "th")

    try:
        task = pipeline("translation", model=model, tokenizer=tokenizer, device=0 if device == "cuda" else -1)
        results: List[str] = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i+batch_size]
            out = task(batch, src_lang=src_nllb, tgt_lang=tgt_nllb)
            # pipeline returns list of dicts with 'translation_text'
            results.extend([o.get("translation_text", "") for o in out])
        return results
    except Exception as e:
        print(f"⚠️ NLLB pipeline failed: {e}")
        print("🔄 Falling back to identity translation (pipeline error)")
        return list(texts)