from __future__ import annotations
import os
from dataclasses import dataclass, field, asdict
from dotenv import load_dotenv
from pathlib import Path


def _env_int(name: str, default: int) -> int:
    v = os.getenv(name)
    try:
        return int(v) if v is not None else default
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    v = os.getenv(name)
    try:
        return float(v) if v is not None else default
    except ValueError:
        return default


@dataclass
class Config:
    openai_api_key: str | None = None
    gemini_api_key: str | None = None
    openrouter_api_key: str | None = None
    huggingface_token: str | None = None

    target_language: str = "th"

    chunk_seconds: int = 300
    max_file_mb: int = 1500
    max_duration_min: int = 240

    tts_engine: str = "edge"
    edge_tts_voice_default: str = "lo-LA-ChanthavongNeural"  # default; Lao voice for Lao language

    translation_backend: str = "openai"  # openai|gemini|openrouter|offline
    openrouter_model: str = "openai/gpt-4o-mini"  # Default OpenRouter model
    openai_model: str = "gpt-4o-mini"            # Default OpenAI model
    gemini_model: str = "gemini-pro"             # Default Gemini model

    output_dir: Path = Path("outputs")
    temp_dir: Path = Path(".temp")
    device: str = "auto"  # auto|cpu|cuda - GPU acceleration with fallback

    enable_diarization: bool = False
    keep_music: bool = False

    output_path: str | None = None

    # Offline models
    models_dir: Path = Path(".models")
    offline_model_name: str = "facebook/nllb-200-distilled-600M"
    offline_device: str = "auto"
    offline_batch_size: int = 32  # Optimized for RTX 4090

    # Segment Rebalancer
    rebalancer_enable: bool = True
    rebalancer_max_chars: int = 100
    rebalancer_target_chars: int = 60
    rebalancer_max_duration_s: float = 8.0
    rebalancer_max_merge_gap_s: float = 0.35
    translation_allow_profanity: bool = True
    
    # TTS Settings
    tts_enable_mixed_language: bool = True
    
    # Processing Mode
    processing_mode: str = "offline"  # offline|online
    online_use_gemini: bool = True  # Use Gemini for translation and TTS in online mode
    
    # Audio Separation & Music Preservation
    enable_audio_separation: bool = True
    demucs_model: str = "htdemucs"  # htdemucs, htdemucs_ft, mdx_extra, mdx_extra_q
    vocals_gain_db: float = 0.0  # Gain for new vocals (0 = no change)
    instrumental_gain_db: float = -3.0  # Gain for background music (negative = quieter)
    music_target_level_db: float = -18.0  # Target level for background music

    @staticmethod
    def load() -> "Config":
        load_dotenv(override=False)
        cfg = Config(
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            gemini_api_key=os.getenv("GEMINI_API_KEY"),
            openrouter_api_key=os.getenv("OPENROUTER_API_KEY"),
            huggingface_token=os.getenv("HUGGINGFACE_TOKEN"),
            target_language=os.getenv("TARGET_LANGUAGE", "th"),
            chunk_seconds=_env_int("CHUNK_SECONDS", 300),
            max_file_mb=_env_int("MAX_FILE_MB", 1500),
            max_duration_min=_env_int("MAX_DURATION_MIN", 240),
            tts_engine=os.getenv("TTS_ENGINE", "edge"),
            edge_tts_voice_default=os.getenv("EDGE_TTS_VOICE_DEFAULT", "lo-LA-ChanthavongNeural"),
            translation_backend=os.getenv("TRANSLATION_BACKEND", "openai"),
            openrouter_model=os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini"),
            openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-pro"),
            output_dir=Path(os.getenv("OUTPUT_DIR", "outputs")),
            temp_dir=Path(os.getenv("TEMP_DIR", ".temp")),
            device=os.getenv("DEVICE", "auto"),
            models_dir=Path(os.getenv("MODELS_DIR", ".models")),
            offline_model_name=os.getenv("OFFLINE_MODEL_NAME", "facebook/nllb-200-distilled-600M"),
            offline_device=os.getenv("OFFLINE_DEVICE", "auto"),
            offline_batch_size=_env_int("OFFLINE_BATCH_SIZE", 32),
            rebalancer_enable=os.getenv("REBALANCER_ENABLE", "true").lower() in ("1", "true", "yes"),
            rebalancer_max_chars=_env_int("REBALANCER_MAX_CHARS", 100),
            rebalancer_target_chars=_env_int("REBALANCER_TARGET_CHARS", 60),
            rebalancer_max_duration_s=_env_float("REBALANCER_MAX_DURATION_S", 8.0),
            rebalancer_max_merge_gap_s=_env_float("REBALANCER_MAX_MERGE_GAP_S", 0.35),
            tts_enable_mixed_language=os.getenv("TTS_ENABLE_MIXED_LANGUAGE", "true").lower() in ("1", "true", "yes"),
            processing_mode=os.getenv("PROCESSING_MODE", "offline"),
            online_use_gemini=os.getenv("ONLINE_USE_GEMINI", "true").lower() in ("1", "true", "yes"),
            enable_audio_separation=os.getenv("ENABLE_AUDIO_SEPARATION", "true").lower() in ("1", "true", "yes"),
            # Fix env var name: support both DEMUCS_MODEL (correct) and legacy DEMUSC_MODEL typo
            demucs_model=os.getenv("DEMUCS_MODEL", os.getenv("DEMUSC_MODEL", "htdemucs")),
            vocals_gain_db=_env_float("VOCALS_GAIN_DB", 0.0),
            instrumental_gain_db=_env_float("INSTRUMENTAL_GAIN_DB", -3.0),
            music_target_level_db=_env_float("MUSIC_TARGET_LEVEL_DB", -18.0),
        )
        cfg.output_dir.mkdir(parents=True, exist_ok=True)
        cfg.temp_dir.mkdir(parents=True, exist_ok=True)
        cfg.models_dir.mkdir(parents=True, exist_ok=True)
        return cfg

    def to_jsonable_dict(self) -> dict:
        d = asdict(self)
        d["output_dir"] = str(self.output_dir)
        d["temp_dir"] = str(self.temp_dir)
        d["models_dir"] = str(self.models_dir)
        return d

    @staticmethod
    def from_jsonable_dict(d: dict) -> "Config":
        cfg = Config(
            openai_api_key=d.get("openai_api_key"),
            gemini_api_key=d.get("gemini_api_key"),
            openrouter_api_key=d.get("openrouter_api_key"),
            huggingface_token=d.get("huggingface_token"),
            target_language=d.get("target_language", "th"),
            chunk_seconds=int(d.get("chunk_seconds", 300)),
            max_file_mb=int(d.get("max_file_mb", 1500)),
            max_duration_min=int(d.get("max_duration_min", 240)),
            tts_engine=d.get("tts_engine", "edge"),
            edge_tts_voice_default=d.get("edge_tts_voice_default", "lo-LA-ChanthavongNeural"),
            translation_backend=d.get("translation_backend", "openai"),
            openrouter_model=d.get("openrouter_model", "openai/gpt-4o-mini"),
            openai_model=d.get("openai_model", "gpt-4o-mini"),
            gemini_model=d.get("gemini_model", "gemini-pro"),
            output_dir=Path(d.get("output_dir", "outputs")),
            temp_dir=Path(d.get("temp_dir", ".temp")),
            device=d.get("device", "cpu"),
            models_dir=Path(d.get("models_dir", ".models")),
            offline_model_name=d.get("offline_model_name", "facebook/nllb-200-distilled-600M"),
            offline_device=d.get("offline_device", "cpu"),
            offline_batch_size=int(d.get("offline_batch_size", 32)),
            rebalancer_enable=bool(d.get("rebalancer_enable", True)),
            rebalancer_max_chars=int(d.get("rebalancer_max_chars", 100)),
            rebalancer_target_chars=int(d.get("rebalancer_target_chars", 60)),
            rebalancer_max_duration_s=float(d.get("rebalancer_max_duration_s", 8.0)),
            rebalancer_max_merge_gap_s=float(d.get("rebalancer_max_merge_gap_s", 0.35)),
            tts_enable_mixed_language=bool(d.get("tts_enable_mixed_language", True)),
            processing_mode=d.get("processing_mode", "offline"),
            online_use_gemini=bool(d.get("online_use_gemini", False)),
            enable_audio_separation=bool(d.get("enable_audio_separation", True)),
            demucs_model=d.get("demucs_model", "htdemucs"),
            vocals_gain_db=float(d.get("vocals_gain_db", 0.0)),
            instrumental_gain_db=float(d.get("instrumental_gain_db", -3.0)),
            music_target_level_db=float(d.get("music_target_level_db", -18.0)),
        )
        cfg.enable_diarization = bool(d.get("enable_diarization", False))
        cfg.keep_music = bool(d.get("keep_music", False))
        cfg.output_path = d.get("output_path")
        cfg.output_dir.mkdir(parents=True, exist_ok=True)
        cfg.temp_dir.mkdir(parents=True, exist_ok=True)
        cfg.models_dir.mkdir(parents=True, exist_ok=True)
        return cfg 