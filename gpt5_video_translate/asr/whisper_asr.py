from __future__ import annotations
from dataclasses import dataclass
from typing import List, Tuple
import torch
from faster_whisper import WhisperModel
from ..workflow_types import SpeakerSegment, WordTime, DetectedLanguage


@dataclass
class ASRResult:
    language: DetectedLanguage
    segments: List[SpeakerSegment]


def transcribe(audio_path: str, device: str = "auto", beam_size: int = 5, vad_filter: bool = True) -> ASRResult:
    # Use GPU if available and properly configured, fallback to CPU
    if device == "auto":
        if torch.cuda.is_available():
            try:
                # Test CUDA functionality with proper cleanup
                test_tensor = torch.tensor([1.0]).cuda()
                _ = test_tensor * 2  # Simple operation test
                del test_tensor  # Clean up
                torch.cuda.empty_cache()  # Clear cache
                device = "cuda"
                print(f"✅ Using CUDA for Whisper ASR (GPU: {torch.cuda.get_device_name()})")
            except RuntimeError as e:
                if "out of memory" in str(e).lower():
                    print(f"⚠️ GPU out of memory: {e}")
                    print("🔄 Falling back to CPU for Whisper ASR")
                    device = "cpu"
                else:
                    print(f"⚠️ CUDA runtime error: {e}")
                    print("🔄 Falling back to CPU for Whisper ASR")
                    device = "cpu"
            except Exception as e:
                print(f"⚠️ CUDA test failed: {e}")
                print("🔄 Falling back to CPU for Whisper ASR")
                device = "cpu"
        else:
            print(f"💡 CUDA not available, using CPU for Whisper ASR")
            device = "cpu"
    
    try:
        # Use smaller model for faster processing, especially for GPU
        model_size = "small" if device == "cuda" else "medium"
        model = WhisperModel(model_size, device=device, compute_type="float16" if device == "cuda" else "int8")
        print(f"📝 Whisper model '{model_size}' loaded on {device}")
    except Exception as e:
        if device == "cuda":
            print(f"❌ Failed to load Whisper on CUDA: {e}")
            print("🔄 Retrying with CPU...")
            device = "cpu"
            model = WhisperModel("medium", device=device, compute_type="int8")
            print(f"✅ Whisper model loaded on CPU")
        else:
            raise e

    segments_out: List[SpeakerSegment] = []
    language_code = ""
    language_prob = 0.0

    # Transcribe with word timestamps
    segments, info = model.transcribe(
        audio_path,
        beam_size=beam_size,
        vad_filter=vad_filter,
        language=None,
        word_timestamps=True,
    )
    language_code = info.language
    language_prob = info.language_probability or 0.0

    segment_id = 0
    for seg in segments:
        words = [WordTime(word=w.word, start=w.start or seg.start, end=w.end or seg.end) for w in (seg.words or [])]
        segments_out.append(
            SpeakerSegment(
                segment_id=segment_id,
                speaker="spk_1",
                start_time=float(seg.start),
                end_time=float(seg.end),
                language=language_code,
                text=seg.text.strip(),
                words=words,
                metadata={},
            )
        )
        segment_id += 1

    return ASRResult(language=DetectedLanguage(code=language_code, probability=language_prob), segments=segments_out) 