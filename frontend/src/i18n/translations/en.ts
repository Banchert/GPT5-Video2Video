/**
 * English Language Translations
 */

export const enTranslations = {
  // Navigation & General
  app: {
    title: 'AI Video Content Creator',
    subtitle: 'Create video content with AI automatically - Translation, Voice synthesis & Complete content management',
    createdBy: 'Created by Victor Sign',
    version: 'Version'
  },

  // Language Switcher
  language: {
    switcher: 'Change Language',
    thai: 'Thai',
    lao: 'Lao',
    english: 'English'
  },

  // Navigation Tabs
  tabs: {
    upload: 'Upload',
    settings: 'Settings',
    trimming: 'Trimming',
    processing: 'Processing'
  },

  // File Upload
  upload: {
    title: 'Upload Video File',
    subtitle: 'Select a video file to translate and create voice dubbing',
    dragDrop: 'Drag files here or click to select',
    selectFile: 'Select Video File',
    supportedFormats: 'Supported: MP4, AVI, MOV, MKV, WEBM',
    maxSize: 'Max file size: 2GB',
    uploading: 'Uploading...',
    uploaded: 'Upload successful',
    failed: 'Upload failed'
  },

  // Video Information
  video: {
    info: 'Video Information',
    duration: 'Duration',
    size: 'File Size',
    format: 'Format',
    resolution: 'Resolution',
    fps: 'Frames per Second'
  },

  // Settings
  settings: {
    title: 'Translation Settings',
    subtitle: 'Configure translation and voice synthesis settings',
    
    // Language Settings
    language: {
      title: 'Language Settings',
      source: 'Source Language',
      target: 'Target Language',
      auto: 'Auto Detect'
    },

    // Processing Mode
    mode: {
      title: 'Processing Mode',
      enhanced_offline: 'Enhanced Offline Mode',
      online: 'Online Mode',
      hybrid: 'Hybrid Mode',
      description: {
        enhanced_offline: 'Use offline AI with high accuracy',
        online: 'Use cloud AI with excellent quality',
        hybrid: 'Combine offline and online processing'
      }
    },

    // Translation Engine
    translation: {
      title: 'Translation Engine',
      backend: 'Translation System',
      engine: 'Translation Engine',
      offline: 'Offline',
      online: 'Online',
      openrouter: 'OpenRouter',
      gemini: 'Google Gemini',
      nllb: 'Meta NLLB'
    },

    // Voice & TTS
    voice: {
      title: 'Voice Settings',
      engine: 'Voice Engine',
      type: 'Voice Type',
      speed: 'Voice Speed',
      pitch: 'Voice Pitch',
      male: 'Male',
      female: 'Female',
      child: 'Child',
      elder: 'Elder'
    },

    // Audio Settings
    audio: {
      title: 'Audio Settings',
      separation: 'Audio Separation',
      mixing: 'Audio Mixing',
      background: 'Background Audio',
      vocals: 'Vocals',
      instrumental: 'Instrumental',
      gain: 'Gain Level (dB)',
      enable: 'Enable',
      disable: 'Disable'
    },

    // Quality Settings
    quality: {
      title: 'Quality',
      fast: 'Fast',
      balanced: 'Balanced',
      high: 'High',
      description: {
        fast: 'Fast processing, medium quality',
        balanced: 'Balance between speed and quality',
        high: 'Highest quality, takes longer'
      }
    },

    // Advanced Settings
    advanced: {
      title: 'Advanced Settings',
      show: 'Show Advanced Settings',
      hide: 'Hide Advanced Settings',
      diarization: 'Speaker Diarization',
      timing: 'Preserve Timing',
      chunk: 'Chunk Size (seconds)',
      model: 'ASR Model',
      device: 'Processing Device',
      cpu: 'CPU',
      gpu: 'GPU',
      auto: 'Auto'
    }
  },

  // Video Trimming
  trimming: {
    title: 'Video Trimming',
    subtitle: 'Select the portion of video to translate',
    enable: 'Enable Video Trimming',
    mode: 'Trimming Mode',
    manual: 'Manual Trimming',
    auto: 'Auto Trimming',
    startTime: 'Start Time',
    endTime: 'End Time',
    duration: 'Selected Duration',
    preview: 'Preview',
    reset: 'Reset'
  },

  // Processing
  processing: {
    title: 'Processing',
    subtitle: 'Please wait while we translate and create voice dubbing for you',
    stage: 'Stage',
    progress: 'Progress',
    timeRemaining: 'Time Remaining',
    currentFile: 'Current File',
    
    stages: {
      uploading: 'Uploading file',
      extracting: 'Extracting audio',
      transcribing: 'Converting speech to text',
      translating: 'Translating text',
      synthesizing: 'Generating voice dubbing',
      mixing: 'Mixing audio',
      rendering: 'Rendering video',
      finalizing: 'Finalizing files',
      completed: 'Completed'
    }
  },

  // Results & Download
  results: {
    title: 'Results',
    subtitle: 'Translation completed. Download your files',
    preview: 'Preview',
    download: 'Download',
    downloadVideo: 'Download Video',
    downloadSubtitle: 'Download Subtitle',
    downloadAudio: 'Download Audio',
    
    stats: {
      title: 'Statistics',
      originalDuration: 'Original Duration',
      processedDuration: 'Processed Duration',
      wordsTranslated: 'Words Translated',
      processingTime: 'Processing Time',
      fileSize: 'File Size'
    }
  },

  // Real-time Updates
  realtime: {
    title: 'Real-time Updates',
    connected: 'Connected',
    connecting: 'Connecting',
    disconnected: 'Disconnected',
    status: 'Status',
    lastUpdate: 'Last Update'
  },

  // Speaker Profiles
  speakers: {
    title: 'Speaker Profiles',
    subtitle: 'Configure voice for each speaker',
    speaker: 'Speaker',
    voiceType: 'Voice Type',
    voice: 'Voice',
    gender: 'Gender',
    age: 'Age',
    confidence: 'Confidence',
    auto: 'Auto',
    manual: 'Manual'
  },

  // Timeline
  timeline: {
    title: 'Timeline',
    subtitle: 'View audio and text arrangement',
    time: 'Time',
    speaker: 'Speaker',
    original: 'Original',
    translated: 'Translated',
    waveform: 'Waveform'
  },

  // Buttons
  buttons: {
    start: 'Start',
    stop: 'Stop',
    pause: 'Pause',
    resume: 'Resume',
    cancel: 'Cancel',
    reset: 'Reset',
    save: 'Save',
    load: 'Load',
    export: 'Export',
    import: 'Import',
    next: 'Next',
    previous: 'Previous',
    close: 'Close',
    ok: 'OK',
    apply: 'Apply',
    refresh: 'Refresh'
  },

  // Messages
  messages: {
    success: 'Success',
    error: 'Error',
    warning: 'Warning',
    info: 'Information',
    loading: 'Loading...',
    saving: 'Saving...',
    processing: 'Processing...',
    
    errors: {
      fileTooBig: 'File size too large',
      unsupportedFormat: 'Unsupported file format',
      uploadFailed: 'Upload failed',
      processingFailed: 'Processing failed',
      networkError: 'Network error occurred',
      serverError: 'Server error occurred'
    },

    success: {
      fileUploaded: 'File uploaded successfully',
      settingsSaved: 'Settings saved',
      processingComplete: 'Processing completed',
      downloadReady: 'File ready for download'
    }
  },

  // Tooltips & Help
  help: {
    fileUpload: 'Select a video file to translate. Maximum file size is 2GB',
    sourceLanguage: 'Language of the original video. Select "Auto Detect" if unsure',
    targetLanguage: 'Language to translate to',
    processingMode: 'Offline mode processes on your machine, Online mode uses cloud AI',
    audioSeparation: 'Separate speech from music to translate only speech',
    voiceType: 'Select voice type for voice dubbing',
    quality: 'Higher quality takes longer but produces better results'
  }
};