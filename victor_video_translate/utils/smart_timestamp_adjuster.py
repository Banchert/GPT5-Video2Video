"""
Smart Timestamp Adjuster for GPT5 Video Translate
Handles timing sync between original and synthesized audio
"""

import os
import math
import subprocess
from typing import List, Optional, Dict, Tuple
from dataclasses import dataclass
from pathlib import Path

from ..workflow_types import SpeakerSegment, TranslatedSegment
from ..utils.logger import get_logger

logger = get_logger(__name__)

@dataclass
class TimingAdjustment:
    """Configuration for timing adjustments"""
    mode: str  # 'center', 'stretch', 'overlap', 'crossfade'
    speed_ratio: float = 1.0
    fade_duration: float = 0.1
    max_overlap: float = 0.5
    target_duration: float = 0.0

class SmartTimestampAdjuster:
    """Smart timestamp adjustment for natural dubbing"""
    
    def __init__(self, 
                 dubbing_mode: str = "balanced",  # smooth, balanced, fast
                 max_speed_ratio: float = 1.3,
                 min_speed_ratio: float = 0.8,
                 center_threshold: float = 0.15,
                 max_overlap: float = 0.5):
        self.dubbing_mode = dubbing_mode
        self.max_speed_ratio = max_speed_ratio
        self.min_speed_ratio = min_speed_ratio
        self.center_threshold = center_threshold
        self.max_overlap = max_overlap
        
    def analyze_timing_mismatch(self, 
                               original_duration: float, 
                               new_duration: float) -> TimingAdjustment:
        """Analyze timing difference and determine adjustment strategy"""
        
        ratio = new_duration / original_duration
        duration_diff = abs(new_duration - original_duration)
        relative_diff = duration_diff / original_duration
        
        logger.debug(f"Timing analysis: orig={original_duration:.2f}s, new={new_duration:.2f}s, ratio={ratio:.2f}")
        
        # Strategy 1: Center placement (if difference is small)
        if relative_diff <= self.center_threshold:
            return TimingAdjustment(
                mode='center',
                target_duration=original_duration,
                fade_duration=min(0.1, duration_diff / 2)
            )
        
        # Strategy 2: Speed adjustment (if within acceptable range)
        elif self.min_speed_ratio <= ratio <= self.max_speed_ratio:
            return TimingAdjustment(
                mode='stretch',
                speed_ratio=ratio,
                target_duration=original_duration
            )
        
        # Strategy 3: Overlap mode (for moderate overshoot)
        elif ratio > self.max_speed_ratio and duration_diff <= 1.0:
            overlap_time = min(duration_diff, self.max_overlap)
            return TimingAdjustment(
                mode='overlap',
                target_duration=original_duration + overlap_time,
                fade_duration=0.2
            )
        
        # Strategy 4: Hybrid (stretch + overlap for large differences)
        else:
            # Use maximum acceptable speed ratio, then overlap the rest
            target_speed = min(ratio, self.max_speed_ratio)
            adjusted_duration = new_duration / target_speed
            overlap_time = max(0, adjusted_duration - original_duration)
            
            return TimingAdjustment(
                mode='hybrid',
                speed_ratio=target_speed,
                target_duration=original_duration + min(overlap_time, self.max_overlap),
                fade_duration=0.15
            )
    
    def apply_timing_adjustment(self, 
                               audio_file: str, 
                               adjustment: TimingAdjustment,
                               output_file: str) -> bool:
        """Apply timing adjustment to audio file using FFmpeg"""
        
        try:
            filters = []
            
            # Apply speed adjustment if needed
            if adjustment.mode in ['stretch', 'hybrid'] and adjustment.speed_ratio != 1.0:
                # Use atempo for speed adjustment (preserves pitch)
                speed = adjustment.speed_ratio
                # FFmpeg atempo filter has limits, so we might need multiple stages
                if speed > 2.0:
                    filters.append("atempo=2.0")
                    remaining = speed / 2.0
                    if remaining > 1.0:
                        filters.append(f"atempo={remaining}")
                elif speed < 0.5:
                    filters.append("atempo=0.5")
                    remaining = speed / 0.5
                    if remaining < 1.0:
                        filters.append(f"atempo={remaining}")
                else:
                    filters.append(f"atempo={speed}")
            
            # Apply fade for smooth transitions
            if adjustment.fade_duration > 0:
                fade_time = adjustment.fade_duration
                filters.append(f"afade=t=in:st=0:d={fade_time}")
                filters.append(f"afade=t=out:st={adjustment.target_duration-fade_time}:d={fade_time}")
            
            # Build FFmpeg command
            cmd = [
                'ffmpeg', '-y',
                '-i', audio_file,
                '-filter:a', ','.join(filters) if filters else 'anull',
                '-c:a', 'libmp3lame',
                '-b:a', '128k',
                output_file
            ]
            
            logger.debug(f"FFmpeg command: {' '.join(cmd)}")
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            logger.info(f"Applied {adjustment.mode} adjustment: {adjustment.speed_ratio:.2f}x speed")
            return True
            
        except subprocess.CalledProcessError as e:
            logger.error(f"FFmpeg adjustment failed: {e.stderr}")
            return False
        except Exception as e:
            logger.error(f"Adjustment error: {e}")
            return False
    
    def create_center_placement(self, 
                               audio_file: str, 
                               original_duration: float,
                               output_file: str) -> bool:
        """Center short audio within original timeframe"""
        
        try:
            # Get actual audio duration
            probe_cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json',
                '-show_format', audio_file
            ]
            
            result = subprocess.run(probe_cmd, capture_output=True, text=True, check=True)
            import json
            info = json.loads(result.stdout)
            actual_duration = float(info['format']['duration'])
            
            if actual_duration >= original_duration:
                # No need to center, just copy
                import shutil
                shutil.copy2(audio_file, output_file)
                return True
            
            # Calculate padding
            padding = (original_duration - actual_duration) / 2
            
            # Create silent audio for padding
            cmd = [
                'ffmpeg', '-y',
                '-f', 'lavfi', '-i', f'anullsrc=d={padding}:r=44100:cl=stereo',
                '-i', audio_file,
                '-f', 'lavfi', '-i', f'anullsrc=d={padding}:r=44100:cl=stereo',
                '-filter_complex', '[0:a][1:a][2:a]concat=n=3:v=0:a=1[out]',
                '-map', '[out]',
                '-c:a', 'libmp3lame',
                '-b:a', '128k',
                output_file
            ]
            
            subprocess.run(cmd, capture_output=True, text=True, check=True)
            logger.info(f"Centered audio: {actual_duration:.2f}s -> {original_duration:.2f}s")
            return True
            
        except Exception as e:
            logger.error(f"Center placement failed: {e}")
            return False
    
    def process_segment_timing(self, 
                              segment: TranslatedSegment,
                              tts_audio_file: str,
                              output_dir: str) -> Optional[str]:
        """Process single segment timing adjustment"""
        
        original_duration = segment.base.end - segment.base.start
        
        # Get TTS audio duration
        try:
            probe_cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json',
                '-show_format', tts_audio_file
            ]
            
            result = subprocess.run(probe_cmd, capture_output=True, text=True, check=True)
            import json
            info = json.loads(result.stdout)
            tts_duration = float(info['format']['duration'])
            
        except Exception as e:
            logger.error(f"Failed to get TTS duration: {e}")
            return None
        
        # Analyze and determine adjustment
        adjustment = self.analyze_timing_mismatch(original_duration, tts_duration)
        
        # Generate output filename
        output_file = os.path.join(output_dir, f"adjusted_{os.path.basename(tts_audio_file)}")
        
        # Apply adjustment based on mode
        if adjustment.mode == 'center':
            success = self.create_center_placement(tts_audio_file, original_duration, output_file)
        else:
            success = self.apply_timing_adjustment(tts_audio_file, adjustment, output_file)
        
        if success:
            logger.info(f"Segment timing adjusted: {adjustment.mode} mode, {original_duration:.2f}s -> {adjustment.target_duration:.2f}s")
            return output_file
        else:
            logger.warning(f"Timing adjustment failed, using original: {tts_audio_file}")
            return tts_audio_file

def create_smart_timeline(segments: List[TranslatedSegment], 
                         adjusted_audio_files: List[str],
                         output_dir: str,
                         background_audio: Optional[str] = None) -> str:
    """Create smart timeline with proper crossfades and overlaps"""
    
    timeline_file = os.path.join(output_dir, "smart_timeline.txt")
    
    try:
        with open(timeline_file, 'w') as f:
            f.write("# Smart Timeline for FFmpeg concat\n")
            f.write("ffconcat version 1.0\n\n")
            
            for i, (segment, audio_file) in enumerate(zip(segments, adjusted_audio_files)):
                start_time = segment.base.start
                
                # Add silence before first segment if needed
                if i == 0 and start_time > 0:
                    f.write(f"file 'anullsrc=d={start_time}:r=44100:cl=stereo'\n")
                    f.write("duration {}\n\n".format(start_time))
                
                # Add adjusted audio segment
                f.write(f"file '{audio_file}'\n")
                f.write(f"# Segment {i+1}: {segment.base.start:.2f}s - {segment.base.end:.2f}s\n")
                f.write(f"# Text: {segment.translated_text[:50]}...\n\n")
                
                # Add gap between segments if needed
                if i < len(segments) - 1:
                    next_start = segments[i + 1].base.start
                    current_end = segment.base.end
                    gap = next_start - current_end
                    
                    if gap > 0.1:  # Add silence for gaps > 100ms
                        f.write(f"file 'anullsrc=d={gap}:r=44100:cl=stereo'\n")
                        f.write("duration {}\n\n".format(gap))
        
        logger.info(f"Smart timeline created: {timeline_file}")
        return timeline_file
        
    except Exception as e:
        logger.error(f"Failed to create timeline: {e}")
        return ""

# Usage example and testing functions
def test_timestamp_adjuster():
    """Test the timestamp adjuster with sample data"""
    adjuster = SmartTimestampAdjuster(dubbing_mode="balanced")
    
    # Test cases
    test_cases = [
        (3.0, 2.5),  # Short case - should center
        (3.0, 3.8),  # Moderate long - should stretch
        (3.0, 4.5),  # Long case - should overlap
        (3.0, 6.0),  # Very long - should use hybrid
    ]
    
    for orig, new in test_cases:
        adjustment = adjuster.analyze_timing_mismatch(orig, new)
        print(f"Original: {orig}s, New: {new}s -> Mode: {adjustment.mode}, Speed: {adjustment.speed_ratio:.2f}")

if __name__ == "__main__":
    test_timestamp_adjuster()