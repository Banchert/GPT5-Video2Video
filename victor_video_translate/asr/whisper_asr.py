from __future__ import annotations
from dataclasses import dataclass
from typing import List, Tuple
import torch
import time
import signal
import os
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from faster_whisper import WhisperModel
from ..workflow_types import SpeakerSegment, WordTime, DetectedLanguage


@dataclass
class ASRResult:
    language: DetectedLanguage
    segments: List[SpeakerSegment]


def transcribe(audio_path: str, device: str = "auto", beam_size: int = 5, vad_filter: bool = True, timeout: int = 600, config=None) -> ASRResult:
    """
    Transcribe audio with timeout and performance optimizations
    
    Args:
        audio_path: Path to audio file
        device: Device to use ("auto", "cpu", "cuda")
        beam_size: Beam size for decoding (lower = faster, higher = more accurate)
        vad_filter: Enable voice activity detection filter
        timeout: Maximum time in seconds before timeout (default: 10 minutes)
        config: Configuration object with ASR settings
    """
    # Override settings from config if provided
    if config:
        beam_size = getattr(config, 'asr_beam_size', beam_size)
        timeout = getattr(config, 'asr_timeout', timeout)
        device = getattr(config, 'asr_device', device)
        vad_filter = getattr(config, 'asr_vad_filter', vad_filter)
        if getattr(config, 'asr_fast_mode', False):
            timeout = min(timeout, 300)  # Fast mode: max 5 minutes
            beam_size = min(beam_size, 3)  # Fast mode: max beam size 3
    
    print(f"🎯 Starting ASR transcription with {timeout}s timeout")
    start_time = time.time()
    
    # Optimize parameters for faster processing
    if timeout < 300:  # If timeout is less than 5 minutes, use fast settings
        beam_size = min(beam_size, 3)  # Reduce beam size for speed
        vad_filter = True  # Always use VAD for faster processing
        print(f"⚡ Fast mode: beam_size={beam_size}, vad_filter={vad_filter}")
    
    def _transcribe_with_timeout():
        # Use GPU if available and properly configured, fallback to CPU
        device_to_use = device
        if device == "auto":
            if torch.cuda.is_available():
                try:
                    # Test CUDA functionality with proper cleanup
                    test_tensor = torch.tensor([1.0]).cuda()
                    _ = test_tensor * 2  # Simple operation test
                    del test_tensor  # Clean up
                    torch.cuda.empty_cache()  # Clear cache
                    device_to_use = "cuda"
                    print(f"✅ Using CUDA for Whisper ASR (GPU: {torch.cuda.get_device_name()})")
                except RuntimeError as e:
                    if "out of memory" in str(e).lower():
                        print(f"⚠️ GPU out of memory: {e}")
                        print("🔄 Falling back to CPU for Whisper ASR")
                        device_to_use = "cpu"
                    else:
                        print(f"⚠️ CUDA runtime error: {e}")
                        print("🔄 Falling back to CPU for Whisper ASR")
                        device_to_use = "cpu"
                except Exception as e:
                    print(f"⚠️ CUDA test failed: {e}")
                    print("🔄 Falling back to CPU for Whisper ASR")
                    device_to_use = "cpu"
            else:
                print(f"💡 CUDA not available, using CPU for Whisper ASR")
                device_to_use = "cpu"
        
        try:
            # Support for Thonburian Whisper model for Thai language
            use_thonburian = False
            if config and hasattr(config, 'use_thonburian_whisper'):
                use_thonburian = config.use_thonburian_whisper
            
            # Use medium model as default for better accuracy
            model_size = "medium"  # Default to medium model
            model_path = None  # Default to use standard Whisper models
            
            # Use Thonburian Whisper for Thai if enabled
            if use_thonburian:
                model_size = "medium"  # Thonburian is based on medium model
                model_path = "airesearch/thonburian-whisper-medium-ts"
                print(f"📦 Loading Thonburian Whisper model for enhanced Thai ASR on {device_to_use}")
            else:
                # Use model from config if available
                if config and hasattr(config, 'asr_model') and config.asr_model != "auto":
                    # Map frontend model names to faster-whisper model names
                    model_name = config.asr_model
                    if model_name.startswith('whisper-'):
                        model_size = model_name.replace('whisper-', '')
                    else:
                        model_size = model_name
                elif config and hasattr(config, 'asr_model_size') and config.asr_model_size != "auto":
                    model_size = config.asr_model_size
                else:
                    # Auto-select based on device and timeout, defaulting to medium
                    if timeout < 300:  # Fast mode
                        model_size = "small" if device_to_use == "cpu" else "medium"
                    elif device_to_use == "cuda":
                        model_size = "medium"  # GPU can handle medium model well
                    else:
                        model_size = "medium"  # Default to medium model for better accuracy
                
                print(f"📦 Loading standard Whisper model: {model_size} on {device_to_use}")
            
            # Optimize compute type based on device and speed requirements
            if device_to_use == "cuda":
                compute_type = "float16"  # Faster on GPU
            else:
                compute_type = "int8"  # Faster on CPU
                
            model = WhisperModel(
                model_size if model_path is None else model_path, 
                device=device_to_use, 
                compute_type=compute_type,
                num_workers=1,  # Single worker for consistency
                download_root=None,
                local_files_only=False
            )
            print(f"📝 Whisper model '{model_size}' loaded on {device_to_use}")
        except Exception as e:
            if device_to_use == "cuda":
                print(f"❌ Failed to load Whisper on CUDA: {e}")
                print("🔄 Retrying with CPU...")
                device_to_use = "cpu"
                model = WhisperModel("medium", device=device_to_use, compute_type="int8")
                print(f"✅ Whisper model loaded on CPU")
            else:
                raise e

        segments_out: List[SpeakerSegment] = []
        language_code = ""
        language_prob = 0.0

        print(f"🎵 Transcribing audio file: {audio_path}")
        
        # Transcribe with optimized parameters
        segments, info = model.transcribe(
            audio_path,
            beam_size=beam_size,
            vad_filter=vad_filter,
            language=None,  # Auto-detect language
            word_timestamps=True,
            condition_on_previous_text=False,  # Disable for speed
            no_speech_threshold=0.6,  # Higher threshold for speed
            log_prob_threshold=-1.0,  # Default threshold
            compression_ratio_threshold=2.4,  # Default threshold
            temperature=0.0,  # Deterministic for speed
        )
        language_code = info.language
        language_prob = info.language_probability or 0.0

        print(f"🗣️ Language detected: {language_code} (confidence: {language_prob:.2f})")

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
            
            # Progress indicator for long transcriptions
            if segment_id % 50 == 0:
                elapsed = time.time() - start_time
                print(f"📊 Processed {segment_id} segments in {elapsed:.1f}s")

        # Clean up GPU memory
        if device_to_use == "cuda":
            del model
            torch.cuda.empty_cache()
            print("🧹 GPU memory cleaned")

        return ASRResult(language=DetectedLanguage(code=language_code, probability=language_prob), segments=segments_out)

    # Execute with timeout using ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(_transcribe_with_timeout)
        
        try:
            result = future.result(timeout=timeout)
            elapsed = time.time() - start_time
            print(f"✅ ASR completed in {elapsed:.1f}s")
            return result
            
        except FuturesTimeoutError:
            print(f"⏰ ASR timeout after {timeout}s - canceling...")
            future.cancel()
            
            # Clean up GPU memory in case of timeout
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                print("🧹 GPU memory cleaned after timeout")
            
            # Return minimal result with timeout error
            raise RuntimeError(f"ASR transcription timed out after {timeout} seconds. Consider using a smaller model or increasing timeout.")
        
        except Exception as e:
            print(f"❌ ASR failed: {e}")
            
            # Clean up GPU memory in case of error
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                print("🧹 GPU memory cleaned after error")
            
            raise e
