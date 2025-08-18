import React, { useState, useRef, useEffect, useCallback } from 'react';
import { WaveformTimeline } from './WaveformTimeline';
import { ProgressBar } from './ProgressBar';
import { SpeakerProfiles } from './SpeakerProfiles';
import { OrganizedSettingsPanel } from './OrganizedSettingsPanel';
import { FileUpload } from './FileUpload';
import { RealTimeUpdates } from './RealTimeUpdates';
import { VideoPreview } from './VideoPreview';
import { DownloadSection } from './DownloadSection';
import { EnhancedVideoTrimmer } from './EnhancedVideoTrimmer';
import { LanguageSwitcher } from './LanguageSwitcher';
import ModelDownloader from './ModelDownloader';
import ComputeModeSelector from './ComputeModeSelector';
import RVCManager from './RVCManager';
import SocialMediaUploader from './SocialMediaUploader';
import { useWebSocket } from '../hooks/useWebSocket';
import { useTranslationJob } from '../hooks/useTranslationJob';
import { useTranslation } from '../hooks/useTranslation';
import { 
  TranslationJob, 
  TimelineData,
  VideoTrimmingSettings,
  SpeakerProfile,
  VoiceMapping
} from '../types/video-translation';

interface OrganizedVideoTranslatorProps {
  apiKey?: string;
  onApiKeyChange?: (key: string) => void;
}

export const OrganizedVideoTranslator: React.FC<OrganizedVideoTranslatorProps> = ({ 
  apiKey, 
  onApiKeyChange 
}) => {
  // Translation hook for language switching
  const { currentLanguage } = useTranslation();
  // State management
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);
  const [videoUrl, setVideoUrl] = useState<string>('');
  const [currentJob, setCurrentJob] = useState<TranslationJob | null>(null);
  const [timelineData, setTimelineData] = useState<TimelineData | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [includeSubtitle, setIncludeSubtitle] = useState(true);
  const [jobSettings, setJobSettings] = useState<Record<string, any>>({
    source_language: 'auto',
    target_language: 'lo',
    translation_backend: 'offline',
    processing_mode: 'enhanced_offline',
    offline_translation_engine: 'nllb-local',
    diarization: 'false',
    enable_audio_separation: 'true',
    preserve_timing: 'true',
    fast_mode: 'false',
    quality: 'balanced',
    chunk_seconds: 300,
    tts_engine: 'edge_tts',
    voice_type: 'female',
    lao_voice: 'lo-LA-KeomanyNeural',
    asr_model: 'medium',
    // Audio mixing settings for preserving background music
    demucs_model: 'htdemucs',
    vocals_gain_db: '0.0',
    instrumental_gain_db: '-3.0',
    music_target_level_db: '-18.0',
  });
  const [progress, setProgress] = useState(0);
  const [currentStage, setCurrentStage] = useState<string>('');
  const [error, setError] = useState<string | null>(null);
  const [isPaused, setIsPaused] = useState(false);
  const [videoDuration, setVideoDuration] = useState(0);
  const [videoSize, setVideoSize] = useState(0);
  
  // Speaker and voice mapping state
  const [speakers, setSpeakers] = useState<SpeakerProfile[]>([]);
  const [voiceMappings, setVoiceMappings] = useState<{ [speakerId: string]: VoiceMapping }>({});

  // UI State
  const [activeTab, setActiveTab] = useState<'upload' | 'settings' | 'trimming' | 'processing' | 'models' | 'compute' | 'rvc' | 'social'>('upload');
  const [showAdvancedSettings, setShowAdvancedSettings] = useState(false);
  
  const fileInputRef = useRef<HTMLInputElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  
  // WebSocket connection for real-time updates
  const { 
    messages, 
    isConnected, 
    connect, 
    disconnect 
  } = useWebSocket();

  // Handle WebSocket messages for job status updates
  useEffect(() => {
    if (!messages || messages.length === 0) return;

    const latestMessage = messages[messages.length - 1];
    
    try {
      // Try to parse as JSON for structured updates
      const messageData = JSON.parse(latestMessage);
      
      if (messageData.type === 'status') {
        setCurrentStage(messageData.stage || messageData.detail || '');
        setProgress(messageData.progress || 0);
        
        // Update current job status
        if (currentJob && messageData.stage) {
          setCurrentJob(prev => prev ? {
            ...prev,
            status: messageData.stage === 'done' ? 'completed' : 
                   messageData.stage === 'error' ? 'failed' : 'processing',
            current_stage: messageData.stage,
            progress: messageData.progress || prev.progress,
            updated_at: new Date().toISOString(),
            output_path: messageData.result || prev.output_path
          } : null);
        }
        
        // Handle completion
        if (messageData.stage === 'done' || messageData.type === 'complete') {
          setIsProcessing(false);
          if (messageData.result) {
            setCurrentJob(prev => prev ? {
              ...prev,
              status: 'completed',
              output_path: messageData.result,
              updated_at: new Date().toISOString()
            } : null);
          }
        }
        
        // Handle errors
        if (messageData.stage === 'error' || messageData.type === 'error') {
          setIsProcessing(false);
          setError(messageData.message || messageData.detail || 'เกิดข้อผิดพลาดในการประมวลผล');
        }
      }
    } catch (e) {
      // Handle plain text messages
      if (latestMessage.includes('stage=')) {
        const stageMatch = latestMessage.match(/stage=(\w+)/);
        const progressMatch = latestMessage.match(/progress=(\d+)/);
        
        if (stageMatch) {
          const stage = stageMatch[1];
          setCurrentStage(stage);
          
          if (progressMatch) {
            setProgress(parseInt(progressMatch[1]));
          }
          
          // Update job status based on stage
          if (currentJob) {
            setCurrentJob(prev => prev ? {
              ...prev,
              status: stage === 'done' ? 'completed' : 
                     stage === 'error' ? 'failed' : 'processing',
              current_stage: stage,
              updated_at: new Date().toISOString()
            } : null);
          }
          
          // Handle completion
          if (stage === 'done') {
            setIsProcessing(false);
          }
          
          // Handle errors
          if (stage === 'error') {
            setIsProcessing(false);
            setError('เกิดข้อผิดพลาดในการประมวลผล');
          }
        }
      }
    }
  }, [messages, currentJob]);
  
  // Translation job management
  const { 
    startJob, 
    cancelJob 
  } = useTranslationJob();

  // Video trimming settings
  const [trimmingSettings, setTrimmingSettings] = useState<VideoTrimmingSettings>({
    trim_enabled: false,
    trim_mode: 'none',
    start_time: 0,
    end_time: 0,
    auto_trim_threshold: 5,
    preserve_audio_quality: true
  });

  const handleVideoInfoChange = useCallback((duration: number, size: number) => {
    setVideoDuration(duration);
    setVideoSize(size);
    
    if (duration > 0) {
      setTrimmingSettings(prev => ({
        ...prev,
        end_time: duration
      }));
    }
  }, []);

  const handleFileUpload = (file: File) => {
    setUploadedFile(file);
    setVideoUrl(''); // Clear URL when file is uploaded
    console.log('File uploaded:', file);
  };

  const handleUrlInput = (url: string) => {
    setVideoUrl(url);
    setUploadedFile(null); // Clear file when URL is entered
    console.log('URL input:', url);
    
    // Clear any previous errors
    setError(null);
    
    // Validate URL format
    if (url && url.trim()) {
      const trimmedUrl = url.trim();
      
      // Basic URL validation
      const urlPattern = /^https?:\/\/.+/i;
      const youtubePattern = /(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)/i;
      const facebookPattern = /facebook\.com.*\/videos\//i;
      const drivePattern = /drive\.google\.com/i;
      
      if (!urlPattern.test(trimmedUrl)) {
        setError('กรุณาใส่ URL ที่ถูกต้อง (ต้องขึ้นต้นด้วย http:// หรือ https://)');
        return;
      }
      
      // Show supported platform info
      if (youtubePattern.test(trimmedUrl)) {
        console.log('YouTube URL detected');
      } else if (facebookPattern.test(trimmedUrl)) {
        console.log('Facebook URL detected');
      } else if (drivePattern.test(trimmedUrl)) {
        console.log('Google Drive URL detected');
      } else {
        console.log('Generic URL detected');
      }
    }
  };

  const handleUrlProcessingStart = (jobId: string, url: string) => {
    console.log('URL processing started:', jobId, url);
    
    // Create a new job for URL processing
    const newJob: TranslationJob = {
      job_id: jobId,
      input_path: url,
      status: 'processing',
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      progress: 0,
      current_stage: 'กำลังประมวลผล URL...',
      settings: jobSettings as any,
    };

    setCurrentJob(newJob);
    setIsProcessing(true);
    setActiveTab('processing');
    
    // Connect to WebSocket for real-time updates
    const isDev = Boolean((import.meta as any).env?.DEV);
    const pageProtocol = typeof window !== 'undefined' ? window.location.protocol : 'http:';
    const pageHost = typeof window !== 'undefined' ? window.location.host : '127.0.0.1:5959';
    
    const wsProtocol = pageProtocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = isDev 
      ? `${wsProtocol}//${pageHost}/ws/${jobId}`
      : `${wsProtocol}//${pageHost}/ws/${jobId}`;
    
    connect(wsUrl);
  };

  const handleStartTranslation = async () => {
    // Check if we have either a file or URL
    const hasFile = uploadedFile !== null;
    const hasUrl = videoUrl && videoUrl.trim() !== '';
    
    if (!hasFile && !hasUrl) {
      setError('กรุณาอัปโหลดไฟล์วิดีโอหรือใส่ URL ก่อนเริ่มการแปล');
      setActiveTab('upload');
      return;
    }

    const translationBackend = jobSettings.translation_backend;

    if (translationBackend !== 'offline' && !apiKey) {
      setError('Please enter your API Key in the settings page');
      setActiveTab('settings');
      return;
    }

    setIsProcessing(true);
    setError(null);
    setActiveTab('processing');

    const combinedSettings = {
      ...jobSettings,
      ...trimmingSettings,
      include_subtitles: includeSubtitle,
    };

    const stringifiedSettings = Object.entries(combinedSettings).reduce((acc, [key, value]) => {
      acc[key] = String(value);
      return acc;
    }, {} as Record<string, string>);

    try {
      let jobResult;
      let inputPath: string;
      
      if (hasFile && uploadedFile) {
        // Use uploaded file
        jobResult = await startJob(uploadedFile, apiKey, false, stringifiedSettings);
        inputPath = uploadedFile.name;
      } else if (hasUrl) {
        // Use URL - create a FormData with URL
        const formData = new FormData();
        formData.append('url', videoUrl.trim());
        formData.append('target_language', jobSettings.target_language || 'th');
        formData.append('api_key', apiKey || '');
        
        // Add all settings to FormData
        Object.entries(stringifiedSettings).forEach(([key, value]) => {
          formData.append(key, value);
        });
        
        // Submit URL job
        const response = await fetch(`${getBackendUrl()}/submit`, {
          method: 'POST',
          body: formData,
        });
        
        if (!response.ok) {
          const errorData = await response.json();
          throw new Error(errorData.error || 'Failed to submit URL job');
        }
        
        jobResult = await response.json();
        inputPath = videoUrl.trim();
      } else {
        throw new Error('No input source provided');
      }
      
      const newJob: TranslationJob = {
        job_id: jobResult.job_id,
        input_path: inputPath,
        status: 'pending',
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        progress: 0,
        current_stage: 'Starting...',
        settings: combinedSettings as any,
      };

      setCurrentJob(newJob);

      // Connect to WebSocket after getting job_id
      const isDev = Boolean((import.meta as any).env?.DEV);
      const pageProtocol = typeof window !== 'undefined' ? window.location.protocol : 'http:';
      const pageHost = typeof window !== 'undefined' ? window.location.host : '127.0.0.1:5959';
      
      // In dev, use Vite proxy "/ws" for WebSocket upgrade
      const wsProtocol = pageProtocol === 'https:' ? 'wss:' : 'ws:';
      const wsUrl = isDev 
        ? `${wsProtocol}//${pageHost}/ws/${jobResult.job_id}`
        : `${wsProtocol}//${pageHost}/ws/${jobResult.job_id}`;
      
      connect(wsUrl);

    } catch (err) {
      setError(`Could not start translation: ${(err as Error).message}`);
      setIsProcessing(false);
    }
  };

  const handleTrimmingSettingsChange = useCallback((settings: VideoTrimmingSettings) => {
    setTrimmingSettings(settings);
  }, []);

  const handleEnhancedTrimSettingsChange = useCallback((trimSettings: {
    enabled: boolean;
    startTime: number;
    endTime: number;
    duration: number;
  }) => {
    const newSettings: VideoTrimmingSettings = {
      trim_enabled: trimSettings.enabled,
      trim_mode: trimSettings.enabled ? 'manual' : 'none',
      start_time: trimSettings.startTime,
      end_time: trimSettings.endTime,
      auto_trim_threshold: trimmingSettings.auto_trim_threshold,
      preserve_audio_quality: trimmingSettings.preserve_audio_quality
    };
    setTrimmingSettings(newSettings);
  }, [trimmingSettings.auto_trim_threshold, trimmingSettings.preserve_audio_quality]);

  const handleVoiceMappingChange = (speakerId: string, mapping: VoiceMapping) => {
    setVoiceMappings(prev => ({ ...prev, [speakerId]: mapping }));
  };

  const handleVoiceMappingsUpdate = (mappings: { [speakerId: string]: VoiceMapping }) => {
    setVoiceMappings(mappings);
  };

  const handleSettingsChange = (newSettings: Record<string, any>) => {
    setJobSettings(prevSettings => ({ ...prevSettings, ...newSettings }));
  };

  const getBackendUrl = useCallback(() => {
    const envUrl = (import.meta as any).env?.VITE_BACKEND_URL as string | undefined
    if (envUrl && typeof envUrl === 'string' && envUrl.trim().length > 0) {
      return envUrl.replace(/\/$/, '')
    }
    const isDev = Boolean((import.meta as any).env?.DEV)
    if (isDev) {
      return '/api'
    }
    if (typeof window !== 'undefined' && window.location?.origin) {
      return window.location.origin
    }
    return 'http://127.0.0.1:8181'
  }, []);

  useEffect(() => {
    // Disconnect WebSocket on component unmount
    return () => {
      disconnect();
    };
  }, [disconnect]);

  return (
    <div className={`organized-translator ${currentLanguage === 'lo' ? 'lang-lao' : ''}`}>
      {/* Header */}
      <header className="translator-header">
        <div className="header-content">
          <div className="header-main">
            <h1 className="app-title">
              <span className="title-icon">🎬</span>
              AI Automation Content Creator
            </h1>
            <p className="app-subtitle">
              สร้างโดย Victor Sign - สร้างเสียงภาค และ แปล video
            </p>
          </div>
          <div className="header-controls">
            <LanguageSwitcher size="small" showLabel={false} />
          </div>
        </div>
      </header>

      {/* Main Content */}
      <div className="translator-main">
        {/* Sidebar Navigation */}
        <aside className="translator-sidebar">
          <nav className="sidebar-nav">
            <button 
              className={`nav-tab ${activeTab === 'upload' ? 'active' : ''}`}
              onClick={() => setActiveTab('upload')}
            >
              <span className="tab-icon">📁</span>
              <span className="tab-label">Upload File</span>
            </button>
            
            <button 
              className={`nav-tab ${activeTab === 'settings' ? 'active' : ''}`}
              onClick={() => setActiveTab('settings')}
            >
              <span className="tab-icon">⚙️</span>
              <span className="tab-label">Settings</span>
            </button>
            
            <button 
              className={`nav-tab ${activeTab === 'trimming' ? 'active' : ''}`}
              onClick={() => setActiveTab('trimming')}
            >
              <span className="tab-icon">✂️</span>
              <span className="tab-label">Trim Video</span>
            </button>
            
            <button 
              className={`nav-tab ${activeTab === 'processing' ? 'active' : ''}`}
              onClick={() => setActiveTab('processing')}
            >
              <span className="tab-icon">🚀</span>
              <span className="tab-label">Process</span>
            </button>
            
            <button 
              className={`nav-tab ${activeTab === 'models' ? 'active' : ''}`}
              onClick={() => setActiveTab('models')}
            >
              <span className="tab-icon">📦</span>
              <span className="tab-label">Models</span>
            </button>
            
            <button 
              className={`nav-tab ${activeTab === 'compute' ? 'active' : ''}`}
              onClick={() => setActiveTab('compute')}
            >
              <span className="tab-icon">⚡</span>
              <span className="tab-label">GPU/CPU</span>
            </button>
            
            <button 
              className={`nav-tab ${activeTab === 'rvc' ? 'active' : ''}`}
              onClick={() => setActiveTab('rvc')}
            >
              <span className="tab-icon">🎭</span>
              <span className="tab-label">RVC</span>
            </button>
            
            <button 
              className={`nav-tab ${activeTab === 'social' ? 'active' : ''}`}
              onClick={() => setActiveTab('social')}
            >
              <span className="tab-icon">📱</span>
              <span className="tab-label">Social Media</span>
            </button>
          </nav>

          {/* Quick Stats */}
          <div className="sidebar-stats">
            <div className="stat-item">
              <span className="stat-label">Status</span>
              <span className={`stat-value ${isConnected ? 'connected' : 'disconnected'}`}>
               {isConnected ? 'Connected' : 'Not Connected'}
              </span>
            </div>
            {videoDuration > 0 && (
              <div className="stat-item">
                <span className="stat-label">Duration</span>
                <span className="stat-value">{Math.round(videoDuration)}s</span>
              </div>
            )}
            {videoSize > 0 && (
              <div className="stat-item">
                <span className="stat-label">Size</span>
                <span className="stat-value">{(videoSize / 1024 / 1024).toFixed(1)}MB</span>
              </div>
            )}
          </div>
        </aside>

        {/* Main Content Area */}
        <main className="translator-content">
          {/* Upload Section */}
          {activeTab === 'upload' && (
            <section className="content-section upload-section">
              <div className="section-header">
                <h2 className="section-title">📁 Upload Video File</h2>
                <p className="section-description">
                  Select a video file or enter a YouTube URL to start the translation
                </p>
              </div>
              
              <div className="upload-area">
                <FileUpload 
                  ref={fileInputRef}
                  onFileUpload={handleFileUpload}
                  onUrlInput={handleUrlInput}
                  onVideoInfoChange={handleVideoInfoChange}
                  isProcessing={isProcessing}
                  onUrlProcessingStart={handleUrlProcessingStart}
                />
              </div>

              {/* Fast Mode Settings */}
              <div className="fast-mode-panel">
                <div className="panel-header">
                  <h3 className="panel-title">⚡ Speed Settings</h3>
                  <button 
                    className="toggle-button"
                    onClick={() => setShowAdvancedSettings(!showAdvancedSettings)}
                  >
                    {showAdvancedSettings ? 'Hide' : 'Show'} Advanced Settings
                  </button>
                </div>
                
                <div className="fast-mode-settings">
                  <div className="setting-group">
                    <label className="setting-label">
                      <input
                        type="checkbox"
                        checked={jobSettings.fast_mode === 'true' || false}
                        onChange={(e) => handleSettingsChange({ fast_mode: String(e.target.checked) })}
                        className="setting-checkbox"
                      />
                      🚀 Fast Mode
                    </label>
                    <p className="setting-description">
                      Reduce processing time by 50-70% by using a smaller model
                    </p>
                  </div>

                  {showAdvancedSettings && (
                    <div className="advanced-settings">
                      <div className="setting-group">
                        <label className="setting-label">🎯 Quality</label>
                        <select
                          value={jobSettings.quality}
                          onChange={(e) => handleSettingsChange({ quality: e.target.value })}
                          className="setting-select"
                        >
                          <option value="fast">Fast</option>
                          <option value="balanced">Balanced</option>
                          <option value="high">High</option>
                        </select>
                      </div>

                      <div className="setting-group">
                        <label className="setting-label">📦 Processing Chunk Size</label>
                        <select
                          value={jobSettings.chunk_seconds}
                          onChange={(e) => handleSettingsChange({ chunk_seconds: Number(e.target.value) })}
                          className="setting-select"
                        >
                          <option value={60}>60 seconds - Fastest</option>
                          <option value={120}>120 seconds - Fast</option>
                          <option value={300}>300 seconds - Normal</option>
                          <option value={600}>600 seconds - Slow</option>
                        </select>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </section>
          )}

          {/* Settings Section */}
          {activeTab === 'settings' && (
            <section className="content-section settings-section">
              <div className="section-header">
                <h2 className="section-title">⚙️ Translation Settings</h2>
                <p className="section-description">
                  Customize translation and voice-over settings
                </p>
              </div>
              
              <div className="settings-grid">
                <OrganizedSettingsPanel 
                  settings={jobSettings}
                  onSettingsChange={handleSettingsChange}
                  apiKey={apiKey}
                  onApiKeyChange={onApiKeyChange}
                  speakers={speakers}
                  voiceMappings={voiceMappings}
                  onVoiceMappingChange={handleVoiceMappingChange}
                  onVoiceMappingsUpdate={handleVoiceMappingsUpdate}
                  backendBase={getBackendUrl()}
                />
              </div>
            </section>
          )}

          {/* Trimming Section */}
          {activeTab === 'trimming' && (
            <section className="content-section trimming-section">
              <div className="section-header">
                <h2 className="section-title">✂️ Trim Video</h2>
                <p className="section-description">
                  Trim the video before translation
                </p>
              </div>
              
              <div className="trimming-area">
                <EnhancedVideoTrimmer
                  videoFile={uploadedFile}
                  videoUrl={videoUrl}
                  onTrimSettingsChange={handleEnhancedTrimSettingsChange}
                />
              </div>
            </section>
          )}

          {/* Processing Section */}
          {activeTab === 'processing' && (
            <section className="content-section processing-section">
              <div className="section-header">
                <h2 className="section-title">🚀 Process</h2>
                <p className="section-description">
                  Start the translation and track its progress
                </p>
              </div>
              
              <div className="processing-area">
                {isProcessing ? (
                  <div className="processing-status">
                    <ProgressBar progress={progress} />
                    <p className="current-stage">{currentStage}</p>
                    
                    {/* Cancel Button */}
                    <div className="cancel-section">
                      <button 
                        className="btn btn-error"
                        onClick={async () => {
                          if (currentJob?.job_id) {
                            await cancelJob(currentJob.job_id);
                          }
                          setIsProcessing(false);
                          setCurrentJob(null);
                          disconnect();
                        }}
                      >
                        ❌ ยกเลิกการแปล
                      </button>
                    </div>
                    
                    <RealTimeUpdates messages={messages} isConnected={isConnected} />
                    
                    {/* Timeline Display */}
                    {timelineData && (
                      <div className="timeline-section">
                        <h4 className="timeline-title">📊 Timeline Segments</h4>
                        <WaveformTimeline 
                          timelineData={timelineData}
                          onSegmentClick={(segment) => {
                            console.log('Segment clicked:', segment);
                          }}
                        />
                      </div>
                    )}
                    
                    {/* Speaker Profiles */}
                    {speakers.length > 0 && (
                      <div className="speakers-section">
                        <h4 className="speakers-title">🎤 Speaker Profiles</h4>
                        <SpeakerProfiles 
                          speakers={speakers.reduce((acc, speaker) => {
                            acc[speaker.speaker_id] = speaker;
                            return acc;
                          }, {} as Record<string, any>)}
                          onVoiceChange={(speakerId, voiceType) => {
                            console.log('Voice changed:', speakerId, voiceType);
                            // Update voice mapping
                            handleVoiceMappingChange(speakerId, { 
                              speaker_id: speakerId,
                              gender: voiceType === 'male' || voiceType === 'female' ? voiceType : 'unknown',
                              tts_provider: 'edge_tts',
                              voice_name: voiceType,
                              speed_rate: 1.0,
                              pitch_adjustment: 0
                            });
                          }}
                        />
                      </div>
                    )}
                  </div>
                ) : currentJob && currentJob.status === 'completed' && currentJob.output_path ? (
                  <div className="processing-completed">
                    <div className="completion-header">
                      <h3 className="completion-title">✅ การแปลเสร็จสิ้น</h3>
                      <p className="completion-description">
                        วิดีโอของคุณแปลเสร็จแล้ว คุณสามารถดูตัวอย่างและดาวน์โหลดได้
                      </p>
                    </div>
                    
                    {/* Video Preview */}
                    <div className="preview-section">
                      <h4 className="preview-title">🎬 ตัวอย่างวิดีโอที่แปลแล้ว</h4>
                      <div className="preview-container">
                        <VideoPreview videoPath={currentJob.output_path} />
                      </div>
                    </div>
                    
                    {/* Download Section */}
                    <div className="download-section">
                      <h4 className="download-title">📥 ดาวน์โหลดไฟล์</h4>
                      <DownloadSection job={currentJob} timelineData={timelineData} />
                      
                      <div className="additional-actions">
                        <button 
                          className="btn btn-secondary"
                          onClick={() => {
                            setCurrentJob(null);
                            setIsProcessing(false);
                            setActiveTab('upload');
                          }}
                        >
                          🔄 แปลวิดีโอใหม่
                        </button>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="start-processing">
                    {/* Subtitle Option */}
                    <div className="subtitle-option">
                      <label className="subtitle-checkbox">
                        <input
                          type="checkbox"
                          checked={includeSubtitle}
                          onChange={(e) => setIncludeSubtitle(e.target.checked)}
                          className="checkbox-input"
                        />
                        <span className="checkbox-label">
                          📝 รวมซับไตเติ้ลในวิดีโอ (Include Subtitles in Video)
                        </span>
                      </label>
                      <p className="subtitle-description">
                        เลือกเพื่อรวมซับไตเติ้ลลงในวิดีโอขั้นตอนสุดท้าย
                      </p>
                    </div>

                    <button 
                      className="start-button" 
                      onClick={handleStartTranslation}
                      disabled={isProcessing}
                    >
                      {isProcessing ? 'Processing...' : '🚀 Start Translation'}
                    </button>
                    {error && <p className="error-message" style={{ color: 'red', marginTop: '10px' }}>{error}</p>}
                  </div>
                )}
              </div>
            </section>
          )}

          {/* Models Section */}
          {activeTab === 'models' && (
            <section className="content-section models-section">
              <div className="section-header">
                <h2 className="section-title">📦 Download AI Models</h2>
                <p className="section-description">
                  Download required AI models for offline processing
                </p>
              </div>
              
              <div className="models-area">
                <ModelDownloader backendBase={getBackendUrl()} />
              </div>
            </section>
          )}

          {/* Compute Mode Section */}
          {activeTab === 'compute' && (
            <section className="content-section compute-section">
              <div className="section-header">
                <h2 className="section-title">⚡ GPU/CPU Settings</h2>
                <p className="section-description">
                  Configure compute mode for optimal performance
                </p>
              </div>
              
              <div className="compute-area">
                <ComputeModeSelector
                  selectedMode={jobSettings.compute_mode || 'auto'}
                  onModeChange={(mode) => handleSettingsChange({ compute_mode: mode })}
                  estimatedDuration={videoDuration / 60}
                  className="compute-selector"
                />
              </div>
            </section>
          )}

          {/* RVC Manager Section */}
          {activeTab === 'rvc' && (
            <section className="content-section rvc-section">
              <div className="section-header">
                <h2 className="section-title">🎭 RVC Voice Models</h2>
                <p className="section-description">
                  Manage RVC voice cloning models for custom voices
                </p>
              </div>
              
              <div className="rvc-area">
                <RVCManager />
              </div>
            </section>
          )}

          {/* Social Media Section */}
          {activeTab === 'social' && (
            <section className="content-section social-section">
              <div className="section-header">
                <h2 className="section-title">📱 Social Media Upload</h2>
                <p className="section-description">
                  Upload your translated video to TikTok, Facebook, and YouTube with AI-generated content
                </p>
              </div>
              
              <div className="social-area">
                <SocialMediaUploader
                  videoPath={currentJob?.output_path || (uploadedFile ? uploadedFile.name : undefined)}
                  onUploadComplete={(results) => {
                    console.log('Upload results:', results);
                    // Handle upload completion
                  }}
                  backendBase={getBackendUrl()}
                />
              </div>
            </section>
          )}
        </main>
      </div>

      {/* Footer */}
      <footer className="translator-footer">
        <div className="footer-content">
          <p className="footer-text">
            © 2024 AI Automation Content Creator - สร้างโดย Victor Sign
          </p>
        </div>
      </footer>
    </div>
  );
};
