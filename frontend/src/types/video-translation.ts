/**
 * Type definitions for the video translation system
 */

export interface TranslationJob {
  job_id: string;
  input_path: string;
  output_path?: string;
  status: 'pending' | 'processing' | 'completed' | 'failed' | 'cancelled';
  created_at: string;
  updated_at: string;
  progress: number;
  current_stage: string;
  error_message?: string;
  settings: TranslationSettings;
}

export interface VideoTrimmingSettings {
  trim_enabled: boolean;
  trim_mode: 'manual' | 'auto' | 'none';
  start_time?: number; // seconds
  end_time?: number; // seconds
  auto_trim_threshold?: number; // seconds for auto trim
  preserve_audio_quality: boolean;
}

export interface TranslationSettings {
  source_language: string;
  target_language: string;
  translation_backend: 'gemini' | 'openrouter' | 'openai' | 'nllb';
  tts_voice: string;
  preserve_timing: boolean;
  speaker_diarization: boolean;
  voice_matching: boolean;
  quality: 'fast' | 'balanced' | 'high';
  video_trimming: VideoTrimmingSettings;
}

export interface SpeakerProfile {
  speaker_id: string;
  voice_type: VoiceType;
  edge_tts_voice: string;
  gender: 'male' | 'female' | 'unknown';
  age_group: 'child' | 'adult' | 'elder' | 'unknown';
  confidence: number;
  voice_characteristics?: VoiceCharacteristics;
  avg_pitch: number;
  segments_count: number;
  duration: number;
  avg_energy: number;
  tts_voice_male: string;
  tts_voice_female: string;
  custom_voice?: string;
  recommended_tts_voice: string;
}

export interface VoiceCharacteristics {
  mean_f0?: number;
  f0_range?: number;
  f0_std?: number;
  mfcc_mean?: number[];
  mfcc_std?: number[];
  energy_mean?: number;
  energy_std?: number;
  spectral_centroid_mean?: number;
}

export interface TimestampSegment {
  segment_id: string;
  start_time: number;
  end_time: number;
  speaker_id: string;
  text_original: string;
  text_translated: string;
  voice_type: VoiceType;
  edge_tts_voice: string;
  tts_speed: number;
  silence_padding: number;
  audio_path?: string;
  confidence: number;
}

export interface TimelineSegment {
  type: 'speech' | 'silence';
  start: number;
  end: number;
  duration: number;
  segment_id?: string;
  speaker_id?: string;
  text_original?: string;
  text_translated?: string;
  voice_type?: string;
  tts_speed?: number;
}

export interface TimelineData {
  metadata: {
    total_segments: number;
    total_duration: number;
    speakers_count: number;
  };
  speakers: Record<string, SpeakerProfile>;
  segments: TimestampSegment[];
  timeline: TimelineSegment[];
}

export interface VoiceType {
  value: string;
  display_name: string;
  edge_tts_voice: string;
}

export interface WebSocketMessage {
  type: 'progress' | 'segment_complete' | 'timeline_update' | 'job_complete' | 'error';
  [key: string]: any;
}

export interface ProgressUpdate {
  progress: number;
  stage: string;
  detail?: string;
}

export interface SegmentComplete {
  segment_id: string;
  segment_data: Partial<TimestampSegment>;
}

export interface JobComplete {
  timeline_path: string;
  output_path: string;
}

export interface VoiceMapping {
  speaker_id: string;
  gender: string;
  tts_provider: string;
  voice_name: string;
  custom_voice?: string;
  speed_rate: number;
  pitch_adjustment: number;
}

export interface ErrorMessage {
  message: string;
  code?: string;
  details?: any;
}

// API Response types
export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  error?: string;
  message?: string;
}

export interface StartJobResponse {
  job_id: string;
  status: string;
  message: string;
}

export interface JobStatusResponse {
  job: TranslationJob;
  timeline?: TimelineData;
}

// File upload types
export interface FileUploadResponse {
  file_id: string;
  filename: string;
  size: number;
  upload_url?: string;
}

// Translation backend types
export interface TranslationBackend {
  name: string;
  display_name: string;
  supported_languages: string[];
  max_file_size: number;
  pricing_per_minute?: number;
}

export interface Language {
  code: string;
  name: string;
  native_name: string;
  supported_tts: boolean;
}

// TTS Voice types
export interface TTSVoice {
  voice_id: string;
  name: string;
  language: string;
  gender: 'male' | 'female';
  age_group: 'child' | 'adult' | 'elder';
  sample_rate: number;
  preview_url?: string;
}

// Waveform types
export interface WaveformData {
  samples: number[];
  sample_rate: number;
  duration: number;
  channels: number;
}

export interface WaveformSegment {
  start: number;
  end: number;
  amplitude: number;
  segment_id?: string;
  speaker_id?: string;
  text?: string;
}

// Real-time processing types
export interface ProcessingStatus {
  stage: string;
  progress: number;
  current_segment?: number;
  total_segments?: number;
  estimated_remaining?: number;
  current_text?: string;
  current_speaker?: string;
}

// Settings validation types
export interface ValidationResult {
  valid: boolean;
  errors: string[];
  warnings: string[];
}

// Export types
export interface ExportOptions {
  format: 'mp4' | 'avi' | 'mov' | 'mkv';
  quality: 'low' | 'medium' | 'high';
  include_subtitles: boolean;
  subtitle_format: 'srt' | 'vtt' | 'ass';
  audio_only: boolean;
  video_codec: 'h264' | 'h265' | 'vp9';
  audio_codec: 'aac' | 'mp3' | 'opus';
}

export interface ExportJob {
  export_id: string;
  job_id: string;
  options: ExportOptions;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  progress: number;
  output_path?: string;
  created_at: string;
  completed_at?: string;
}
