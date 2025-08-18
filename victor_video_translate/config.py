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
    # API Keys
    openai_api_key: str | None = None
    gemini_api_key: str | None = None
    openrouter_api_key: str | None = None
    google_cloud_credentials: str | None = None  # Path to Google Cloud credentials JSON
    huggingface_token: str | None = None

    target_language: str = "lo"
    
    # Processing Mode Selection
    processing_mode: str = "enhanced_offline"  # enhanced_offline|online|legacy_offline
    
    # Output Mode Selection - NEW: Storytelling Mode
    output_mode: str = "transcript"  # transcript|storytelling
    storytelling_style: str = "dramatic"  # dramatic|casual|documentary|adventure|romance|comedy
    storytelling_perspective: str = "third_person"  # first_person|third_person|narrator
    storytelling_length: str = "medium"  # short|medium|long|detailed
    storytelling_combine_segments: bool = True  # Combine multiple segments into narrative paragraphs
    storytelling_add_emotions: bool = True  # Add emotional context and descriptions
    storytelling_context_awareness: bool = True  # Use context from previous segments
    
    # ASR Configuration
    use_thonburian_whisper: bool = False  # Use Thonburian Whisper model for Thai ASR

    # Enhanced Offline Mode Settings
    offline_translation_engine: str = "nllb-local"  # nllb-local|openrouter-free
    
    # Online Mode Settings  
    online_translation_provider: str = "gemini"  # gemini|openai|openrouter
    online_tts_provider: str = "google-cloud"  # google-cloud|edge-tts|auto
    
    # OpenRouter Configuration
    openrouter_model: str = "mistralai/mistral-7b-instruct:free"  # Default free model
    openrouter_free_models: list[str] = field(default_factory=lambda: [
        "mistralai/mistral-7b-instruct:free",
        "meta-llama/llama-3-8b-instruct:free",
        "huggingfaceh4/zephyr-7b-beta:free",
        "openchat/openchat-7b:free",
        "nousresearch/nous-capybara-7b:free"
    ])
    
    # Model Selection
    openai_model: str = "gpt-4o-mini"            # Default OpenAI model
    gemini_model: str = "gemini-pro"             # Default Gemini model

    chunk_seconds: int = 300
    max_file_mb: int = 1500
    max_duration_min: int = 240

    # TTS Configuration
    tts_engine: str = "edge"  # edge|google-cloud|edge-rvc
    edge_tts_voice_default: str = "lo-LA-ChanthavongNeural"  # Lao voice as default
    google_cloud_voice: str = "lo-LA-Standard-A"  # Lao Google Cloud voice as default
    
    # RVC Voice Cloning
    enable_rvc_cloning: bool = False
    rvc_model_path: str = ""
    rvc_voice_upload_url: str = ""  # URL or local path for voice model

    # Translation & Adaptation (Online Mode)
    enable_adaptive_translation: bool = True  # Use AI-powered adaptation
    content_type: str = "general"  # general|movie|documentary|news|conversation
    tone_style: str = "natural"  # formal|natural|casual|dramatic
    preserve_speaker_style: bool = True
    enable_localization: bool = True
    enable_cultural_adaptation: bool = True
    max_context_segments: int = 3  # Number of previous segments for context
    
    # Multi-Speaker TTS System
    enable_multi_speaker_tts: bool = False  # Enable multi-speaker TTS with natural timing
    speaker_voice_mappings: dict = field(default_factory=dict)  # Custom voice mappings per speaker

    translation_backend: str = "openai"  # Legacy compatibility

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
    
    # Subtitle Settings
    include_subtitle: bool = True
    subtitle_format: str = "srt"  # srt|vtt
    
    online_use_gemini: bool = True  # Use Gemini for translation and TTS in online mode
    
    # Audio Separation & Music Preservation
    enable_audio_separation: bool = True
    demucs_model: str = "htdemucs"  # htdemucs, htdemucs_ft, mdx_extra, mdx_extra_q
    vocals_gain_db: float = 0.0  # Gain for new vocals (0 = no change)
    instrumental_gain_db: float = -3.0  # Gain for background music (negative = quieter)
    music_target_level_db: float = -18.0  # Target level for background music

    # RVC / TTS-VICTOR options
    enable_rvc: bool = False
    rvc_model: str = ""
    rvc_transpose: int = 0
    rvc_index_ratio: float = 0.75

    # Character assignment (Speaker → Character Profile)
    character_mapping_file: Path | None = Path("gpt5_video_translate/config/characters.json")
    allow_character_override: bool = True

    # Autonomous Narration mode
    autonarration_enable: bool = False
    autonarration_force: bool = False
    autonarration_style: str = "drama"  # funny|serious|adventure|documentary|drama
    autonarration_character_mode: str = "auto"  # auto|manual
    autonarration_narrator_voice: str = ""  # override voice id; empty = auto by target_language
    vision_backend: str = "none"  # none|gemini|openai
    vision_max_frames_per_scene: int = 2

    # Custom Edge TTS Configuration
    use_custom_edge_tts: bool = False  # Enable custom Edge TTS
    custom_edge_tts_path: str | None = None  # Path to custom Edge TTS project
    edge_tts_max_concurrent: int = 6  # Increased from 2 to 6
    edge_tts_bypass_limits: bool = False  # Bypass Microsoft's rate limits
    
    # Video Trimming Configuration
    trim_enabled: bool = False  # Enable video trimming
    trim_start_time: int = 0  # Start time in seconds
    trim_end_time: int = 600  # End time in seconds (10 minutes default)
    
    # ASR Configuration  
    asr_timeout: int = 600  # ASR timeout in seconds (10 minutes default)
    asr_beam_size: int = 5  # Beam size for ASR (lower = faster, higher = more accurate)
    asr_model_size: str = "auto"  # auto, tiny, base, small, medium, large, large-v2, large-v3
    asr_model: str = "medium"  # Whisper model: small, medium, large, large-v2, large-v3
    asr_device: str = "auto"  # Device: auto, cpu, cuda
    asr_vad_filter: bool = True  # Enable voice activity detection filter
    asr_fast_mode: bool = False  # Enable fast mode for quicker processing

    # Long Video Processing Configuration
    enable_long_video_processing: bool = True  # Enable processing for videos > 10 minutes
    long_video_chunk_duration: int = 600  # Chunk duration in seconds (10 minutes)
    long_video_max_chunks: int = 20  # Maximum number of chunks to process
    long_video_enable_checkpoint: bool = True  # Enable checkpoint system for long videos
    long_video_checkpoint_interval: int = 300  # Save checkpoint every 5 minutes
    long_video_memory_limit_gb: float = 8.0  # Memory limit for processing
    long_video_enable_parallel: bool = False  # Enable parallel processing of chunks
    long_video_max_workers: int = 2  # Maximum parallel workers
    
    # Advanced Processing Options
    enable_smart_chunking: bool = True  # Smart chunking based on scene detection
    enable_progressive_processing: bool = True  # Process chunks progressively
    enable_quality_optimization: bool = True  # Optimize quality for long videos

    @staticmethod
    def load() -> "Config":
        load_dotenv(override=False)
        cfg = Config(
            # API Keys
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            gemini_api_key=os.getenv("GEMINI_API_KEY"),
            openrouter_api_key=os.getenv("OPENROUTER_API_KEY"),
            google_cloud_credentials=os.getenv("GOOGLE_CLOUD_CREDENTIALS"),
            huggingface_token=os.getenv("HUGGINGFACE_TOKEN"),
            
            target_language=os.getenv("TARGET_LANGUAGE", "lo"),
            
            # Enhanced Offline Mode
            offline_translation_engine=os.getenv("OFFLINE_TRANSLATION_ENGINE", "nllb-local"),
            
            # Online Mode
            online_translation_provider=os.getenv("ONLINE_TRANSLATION_PROVIDER", "gemini"),
            online_tts_provider=os.getenv("ONLINE_TTS_PROVIDER", "google-cloud"),
            
            # OpenRouter
            openrouter_model=os.getenv("OPENROUTER_MODEL", "mistralai/mistral-7b-instruct:free"),
            
            # Model Selection
            openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-pro"),
            
            # Basic settings
            chunk_seconds=_env_int("CHUNK_SECONDS", 300),
            max_file_mb=_env_int("MAX_FILE_MB", 1500),
            max_duration_min=_env_int("MAX_DURATION_MIN", 240),
            
            # TTS Configuration
            tts_engine=os.getenv("TTS_ENGINE", "edge"),
            edge_tts_voice_default=os.getenv("EDGE_TTS_VOICE_DEFAULT", "lo-LA-ChanthavongNeural"),
            google_cloud_voice=os.getenv("GOOGLE_CLOUD_VOICE", "lo-LA-Standard-A"),
            
            # RVC Configuration
            enable_rvc_cloning=os.getenv("ENABLE_RVC_CLONING", "false").lower() in ("1", "true", "yes"),
            rvc_model_path=os.getenv("RVC_MODEL_PATH", ""),
            rvc_voice_upload_url=os.getenv("RVC_VOICE_UPLOAD_URL", ""),
            
            # Translation & Adaptation Configuration
            enable_adaptive_translation=os.getenv("ENABLE_ADAPTIVE_TRANSLATION", "true").lower() in ("1", "true", "yes"),
            content_type=os.getenv("CONTENT_TYPE", "general"),
            tone_style=os.getenv("TONE_STYLE", "natural"),
            preserve_speaker_style=os.getenv("PRESERVE_SPEAKER_STYLE", "true").lower() in ("1", "true", "yes"),
            enable_localization=os.getenv("ENABLE_LOCALIZATION", "true").lower() in ("1", "true", "yes"),
            enable_cultural_adaptation=os.getenv("ENABLE_CULTURAL_ADAPTATION", "true").lower() in ("1", "true", "yes"),
            max_context_segments=_env_int("MAX_CONTEXT_SEGMENTS", 3),
            
            # Multi-Speaker TTS Configuration
            enable_multi_speaker_tts=os.getenv("ENABLE_MULTI_SPEAKER_TTS", "false").lower() in ("1", "true", "yes"),
            speaker_voice_mappings={},
            
            # Legacy compatibility
            translation_backend=os.getenv("TRANSLATION_BACKEND", "openai"),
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
            include_subtitle=os.getenv("INCLUDE_SUBTITLE", "true").lower() in ("1", "true", "yes"),
            subtitle_format=os.getenv("SUBTITLE_FORMAT", "srt"),
            online_use_gemini=os.getenv("ONLINE_USE_GEMINI", "true").lower() in ("1", "true", "yes"),
            enable_audio_separation=os.getenv("ENABLE_AUDIO_SEPARATION", "true").lower() in ("1", "true", "yes"),
            # Fix env var name: support both DEMUCS_MODEL (correct) and legacy DEMUSC_MODEL typo
            demucs_model=os.getenv("DEMUCS_MODEL", os.getenv("DEMUSC_MODEL", "htdemucs")),
            vocals_gain_db=_env_float("VOCALS_GAIN_DB", 0.0),
            instrumental_gain_db=_env_float("INSTRUMENTAL_GAIN_DB", -3.0),
            music_target_level_db=_env_float("MUSIC_TARGET_LEVEL_DB", -18.0),
            # RVC
            enable_rvc=os.getenv("ENABLE_RVC", "false").lower() in ("1", "true", "yes"),
            rvc_model=os.getenv("RVC_MODEL", ""),
            rvc_transpose=_env_int("RVC_TRANSPOSE", 0),
            rvc_index_ratio=_env_float("RVC_INDEX_RATIO", 0.75),
            character_mapping_file=Path(os.getenv("CHARACTER_MAPPING_FILE", "gpt5_video_translate/config/characters.json")),
            allow_character_override=os.getenv("ALLOW_CHARACTER_OVERRIDE", "true").lower() in ("1", "true", "yes"),
            # Autonomous Narration
            autonarration_enable=os.getenv("AUTONARRATION_ENABLE", "false").lower() in ("1", "true", "yes"),
            autonarration_force=os.getenv("AUTONARRATION_FORCE", "false").lower() in ("1", "true", "yes"),
            autonarration_style=os.getenv("AUTONARRATION_STYLE", "drama"),
            autonarration_character_mode=os.getenv("AUTONARRATION_CHARACTER_MODE", "auto"),
            autonarration_narrator_voice=os.getenv("AUTONARRATION_NARRATOR_VOICE", ""),
            vision_backend=os.getenv("VISION_BACKEND", "none"),
            vision_max_frames_per_scene=_env_int("VISION_MAX_FRAMES_PER_SCENE", 2),
            # Custom Edge TTS
            use_custom_edge_tts=os.getenv("USE_CUSTOM_EDGE_TTS", "false").lower() in ("1", "true", "yes"),
            custom_edge_tts_path=os.getenv("CUSTOM_EDGE_TTS_PATH"),
            edge_tts_max_concurrent=_env_int("EDGE_TTS_MAX_CONCURRENT", 6),
            edge_tts_bypass_limits=os.getenv("EDGE_TTS_BYPASS_LIMITS", "false").lower() in ("1", "true", "yes"),
            # Video Trimming
            trim_enabled=os.getenv("TRIM_ENABLED", "false").lower() in ("1", "true", "yes"),
            trim_start_time=_env_int("TRIM_START_TIME", 0),
            trim_end_time=_env_int("TRIM_END_TIME", 600),
            # ASR Configuration  
            asr_timeout=_env_int("ASR_TIMEOUT", 600),
            asr_beam_size=_env_int("ASR_BEAM_SIZE", 5),
            asr_model_size=os.getenv("ASR_MODEL_SIZE", "auto"),
            asr_model=os.getenv("ASR_MODEL", "medium"),
            asr_device=os.getenv("ASR_DEVICE", "auto"),
            asr_vad_filter=os.getenv("ASR_VAD_FILTER", "true").lower() in ("1", "true", "yes"),
            asr_fast_mode=os.getenv("ASR_FAST_MODE", "false").lower() in ("1", "true", "yes"),
            # Long Video Processing Configuration
            enable_long_video_processing=os.getenv("ENABLE_LONG_VIDEO_PROCESSING", "true").lower() in ("1", "true", "yes"),
            long_video_chunk_duration=_env_int("LONG_VIDEO_CHUNK_DURATION", 600),
            long_video_max_chunks=_env_int("LONG_VIDEO_MAX_CHUNKS", 20),
            long_video_enable_checkpoint=os.getenv("LONG_VIDEO_ENABLE_CHECKPOINT", "true").lower() in ("1", "true", "yes"),
            long_video_checkpoint_interval=_env_int("LONG_VIDEO_CHECKPOINT_INTERVAL", 300),
            long_video_memory_limit_gb=_env_float("LONG_VIDEO_MEMORY_LIMIT_GB", 8.0),
            long_video_enable_parallel=os.getenv("LONG_VIDEO_ENABLE_PARALLEL", "false").lower() in ("1", "true", "yes"),
            long_video_max_workers=_env_int("LONG_VIDEO_MAX_WORKERS", 2),
            # Advanced Processing Options
            enable_smart_chunking=os.getenv("ENABLE_SMART_CHUNKING", "true").lower() in ("1", "true", "yes"),
            enable_progressive_processing=os.getenv("ENABLE_PROGRESSIVE_PROCESSING", "true").lower() in ("1", "true", "yes"),
            enable_quality_optimization=os.getenv("ENABLE_QUALITY_OPTIMIZATION", "true").lower() in ("1", "true", "yes"),
            
            # Storytelling Mode Configuration
            output_mode=os.getenv("OUTPUT_MODE", "transcript"),
            storytelling_style=os.getenv("STORYTELLING_STYLE", "dramatic"),
            storytelling_perspective=os.getenv("STORYTELLING_PERSPECTIVE", "third_person"),
            storytelling_length=os.getenv("STORYTELLING_LENGTH", "medium"),
            storytelling_combine_segments=os.getenv("STORYTELLING_COMBINE_SEGMENTS", "true").lower() in ("1", "true", "yes"),
            storytelling_add_emotions=os.getenv("STORYTELLING_ADD_EMOTIONS", "true").lower() in ("1", "true", "yes"),
            storytelling_context_awareness=os.getenv("STORYTELLING_CONTEXT_AWARENESS", "true").lower() in ("1", "true", "yes"),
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
            target_language=d.get("target_language", "lo"),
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
            include_subtitle=bool(d.get("include_subtitle", True)),
            subtitle_format=d.get("subtitle_format", "srt"),
            processing_mode=d.get("processing_mode", "offline"),
            online_use_gemini=bool(d.get("online_use_gemini", False)),
            enable_audio_separation=bool(d.get("enable_audio_separation", True)),
            demucs_model=d.get("demucs_model", "htdemucs"),
            vocals_gain_db=float(d.get("vocals_gain_db", 0.0)),
            instrumental_gain_db=float(d.get("instrumental_gain_db", -3.0)),
            music_target_level_db=float(d.get("music_target_level_db", -18.0)),
            # RVC
            enable_rvc=bool(d.get("enable_rvc", False)),
            rvc_model=d.get("rvc_model", ""),
            rvc_transpose=int(d.get("rvc_transpose", 0)),
            rvc_index_ratio=float(d.get("rvc_index_ratio", 0.75)),
            character_mapping_file=Path(d.get("character_mapping_file", "gpt5_video_translate/config/characters.json")),
            allow_character_override=bool(d.get("allow_character_override", True)),
            autonarration_enable=bool(d.get("autonarration_enable", False)),
            autonarration_force=bool(d.get("autonarration_force", False)),
            autonarration_style=d.get("autonarration_style", "drama"),
            autonarration_character_mode=d.get("autonarration_character_mode", "auto"),
            autonarration_narrator_voice=d.get("autonarration_narrator_voice", ""),
            vision_backend=d.get("vision_backend", "none"),
            vision_max_frames_per_scene=int(d.get("vision_max_frames_per_scene", 2)),
            # Custom Edge TTS
            use_custom_edge_tts=bool(d.get("use_custom_edge_tts", False)),
            custom_edge_tts_path=d.get("custom_edge_tts_path"),
            edge_tts_max_concurrent=int(d.get("edge_tts_max_concurrent", 6)),
            edge_tts_bypass_limits=bool(d.get("edge_tts_bypass_limits", False)),
            # Video Trimming
            trim_enabled=bool(d.get("trim_enabled", False)),
            trim_start_time=int(d.get("trim_start_time", 0)),
            trim_end_time=int(d.get("trim_end_time", 600)),
            # ASR Configuration  
            asr_timeout=int(d.get("asr_timeout", 600)),
            asr_beam_size=int(d.get("asr_beam_size", 5)),
            asr_model_size=d.get("asr_model_size", "auto"),
            asr_model=d.get("asr_model", "medium"),
            asr_device=d.get("asr_device", "auto"),
            asr_vad_filter=bool(d.get("asr_vad_filter", True)),
            asr_fast_mode=bool(d.get("asr_fast_mode", False)),
            # Long Video Processing Configuration
            enable_long_video_processing=os.getenv("ENABLE_LONG_VIDEO_PROCESSING", "true").lower() in ("1", "true", "yes"),
            long_video_chunk_duration=_env_int("LONG_VIDEO_CHUNK_DURATION", 600),
            long_video_max_chunks=_env_int("LONG_VIDEO_MAX_CHUNKS", 20),
            long_video_enable_checkpoint=os.getenv("LONG_VIDEO_ENABLE_CHECKPOINT", "true").lower() in ("1", "true", "yes"),
            long_video_checkpoint_interval=_env_int("LONG_VIDEO_CHECKPOINT_INTERVAL", 300),
            long_video_memory_limit_gb=_env_float("LONG_VIDEO_MEMORY_LIMIT_GB", 8.0),
            long_video_enable_parallel=os.getenv("LONG_VIDEO_ENABLE_PARALLEL", "false").lower() in ("1", "true", "yes"),
            long_video_max_workers=_env_int("LONG_VIDEO_MAX_WORKERS", 2),
            # Advanced Processing Options
            enable_smart_chunking=os.getenv("ENABLE_SMART_CHUNKING", "true").lower() in ("1", "true", "yes"),
            enable_progressive_processing=os.getenv("ENABLE_PROGRESSIVE_PROCESSING", "true").lower() in ("1", "true", "yes"),
            enable_quality_optimization=os.getenv("ENABLE_QUALITY_OPTIMIZATION", "true").lower() in ("1", "true", "yes"),
        )
        cfg.enable_diarization = bool(d.get("enable_diarization", False))
        cfg.keep_music = bool(d.get("keep_music", False))
        cfg.output_path = d.get("output_path")
        cfg.output_dir.mkdir(parents=True, exist_ok=True)
        cfg.temp_dir.mkdir(parents=True, exist_ok=True)
        cfg.models_dir.mkdir(parents=True, exist_ok=True)
        return cfg
