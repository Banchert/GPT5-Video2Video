import React, { useState, useRef, useEffect, useCallback } from 'react';
import { WaveformTimeline } from './WaveformTimeline';
import { ProgressBar } from './ProgressBar';
import { SpeakerProfiles } from './SpeakerProfiles';
import { TranslationSettings } from './TranslationSettings';
import { FileUpload } from './FileUpload';
import { RealTimeUpdates } from './RealTimeUpdates';
import { VideoPreview } from './VideoPreview';
import { DownloadSection } from './DownloadSection';
import { VideoTrimmingPanel } from './VideoTrimmingPanel';
import { VideoTrimmingExample } from './VideoTrimmingExample';
import { useWebSocket } from '../hooks/useWebSocket';
import { useTranslationJob } from '../hooks/useTranslationJob';
import { 
  TranslationJob, 
  TimelineData,
  VideoTrimmingSettings
} from '../types/video-translation';

interface VideoTranslatorProps {
  apiKey?: string;
  onApiKeyChange?: (key: string) => void;
}

export const VideoTranslator: React.FC<VideoTranslatorProps> = ({ 
  apiKey, 
  onApiKeyChange 
}) => {
  const [currentJob, setCurrentJob] = useState<TranslationJob | null>(null);
  const [timelineData, setTimelineData] = useState<TimelineData | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [includeSubtitle, setIncludeSubtitle] = useState(true);
  const [jobSettings, setJobSettings] = useState<Record<string, string>>({});
  const [progress, setProgress] = useState(0);
  const [currentStage, setCurrentStage] = useState<string>('');
  const [error, setError] = useState<string | null>(null);
  const [isPaused, setIsPaused] = useState(false);
  const [videoDuration, setVideoDuration] = useState(0);
  const [videoSize, setVideoSize] = useState(0);
  
  const fileInputRef = useRef<HTMLInputElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  
  // WebSocket connection for real-time updates
  const { 
    messages, 
    isConnected, 
    connect, 
    disconnect 
  } = useWebSocket();
  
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
    
    // อัปเดตการตั้งค่าการตัดเริ่มต้น
    if (duration > 0) {
      setTrimmingSettings(prev => ({
        ...prev,
        end_time: duration
      }));
    }
  }, []);

  const handleTrimmingSettingsChange = useCallback((settings: VideoTrimmingSettings) => {
    setTrimmingSettings(settings);
  }, []);

  const getBackendUrl = useCallback(() => {
    const envUrl = (import.meta as any).env?.VITE_BACKEND_URL as string | undefined
    if (envUrl && typeof envUrl === 'string' && envUrl.trim().length > 0) {
      return envUrl.replace(/\/$/, '')
    }
    const isDev = Boolean((import.meta as any).env?.DEV)
    if (isDev) {
      // Use Vite proxy in dev
      return '/api'
    }
    // In production, assume same-origin backend
    if (typeof window !== 'undefined' && window.location?.origin) {
      return window.location.origin
    }
    // Fallback
    return 'http://127.0.0.1:8181'
  }, [])

  const getWebSocketUrl = useCallback((jobId: string) => {
    const envUrl = (import.meta as any).env?.VITE_BACKEND_URL as string | undefined
    const isDev = Boolean((import.meta as any).env?.DEV)
    const pageProtocol = typeof window !== 'undefined' ? window.location.protocol : 'http:'
    const pageHost = typeof window !== 'undefined' ? window.location.host : '127.0.0.1:5173'

    // In dev, prefer same-origin WS so Vite proxy "/ws" handles upgrade
    if (isDev && (!envUrl || envUrl.startsWith('/'))) {
      const wsProtocol = pageProtocol === 'https:' ? 'wss' : 'ws'
      return `${wsProtocol}://${pageHost}/ws/${jobId}`
    }

    // If absolute backend URL provided, use its origin
    if (envUrl && /^(https?:)?\/\//i.test(envUrl)) {
      const base = new URL(envUrl)
      const wsProtocol = base.protocol === 'https:' ? 'wss' : 'ws'
      return `${wsProtocol}://${base.host}/ws/${jobId}`
    }

    // Fallback to same-origin in prod
    if (typeof window !== 'undefined' && window.location?.origin) {
      const wsProtocol = pageProtocol === 'https:' ? 'wss' : 'ws'
      return `${wsProtocol}://${pageHost}/ws/${jobId}`
    }

    // Last resort
    return `ws://127.0.0.1:8181/ws/${jobId}`
  }, [])
  
  // Handle file upload
  const handleFileUpload = useCallback(async (file: File) => {
    if (!apiKey) {
      setError('กรุณาใส่ API Key ก่อน');
      return;
    }
    
    try {
      setIsProcessing(true);
      setError(null);
      setProgress(0);
      setCurrentStage('กำลังอัปโหลดไฟล์...');
      
      // Start translation job
      const extra: Record<string, string> = { 
        include_subtitle: includeSubtitle ? 'true' : 'false',
        trim_enabled: trimmingSettings.trim_enabled ? 'true' : 'false',
        trim_mode: trimmingSettings.trim_mode,
        start_time: trimmingSettings.start_time?.toString() || '0',
        end_time: trimmingSettings.end_time?.toString() || '0',
        auto_trim_threshold: trimmingSettings.auto_trim_threshold?.toString() || '5',
        preserve_audio_quality: trimmingSettings.preserve_audio_quality ? 'true' : 'false'
      };
      for (const [k, v] of Object.entries(jobSettings)) extra[k] = String(v);
      const job = await startJob(file, apiKey, false, extra);
      setCurrentJob({
        job_id: job.job_id,
        status: 'pending',
        progress: 0,
        current_stage: 'เริ่มงานแปล...',
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        input_path: job.input_path || '',
        output_path: job.output_path || '',
        settings: {
          source_language: 'auto',
          target_language: 'th',
          translation_backend: 'openai',
          tts_voice: 'auto',
          preserve_timing: true,
          speaker_diarization: false,
          voice_matching: true,
          quality: 'balanced',
          video_trimming: trimmingSettings
        }
      });
      
      // Connect to WebSocket for real-time updates
      if (job.job_id) {
        connect(getWebSocketUrl(job.job_id))
      }
      
      setCurrentStage('เริ่มประมวลผล...');
      
    } catch (err) {
      setError(`เกิดข้อผิดพลาด: ${err instanceof Error ? err.message : 'Unknown error'}`);
      setIsProcessing(false);
    }
  }, [apiKey, startJob, connect]);
  
  // Handle WebSocket messages
  useEffect(() => {
    if (messages.length === 0) return;
    
    const lastMessage = messages[messages.length - 1];
    
    try {
      const data = JSON.parse(lastMessage || '{}');
      
      switch (data.type) {
        case 'progress':
          setProgress(data.progress);
          setCurrentStage(data.stage);
          break;
          
        case 'segment_complete':
          // Update timeline with completed segment
          if (timelineData) {
            const updatedTimeline = { ...timelineData };
            const segmentIndex = updatedTimeline.segments.findIndex(
              s => s.segment_id === data.segment_id
            );
            
            if (segmentIndex !== -1) {
              updatedTimeline.segments[segmentIndex] = {
                ...updatedTimeline.segments[segmentIndex],
                ...data.segment_data
              };
              setTimelineData(updatedTimeline);
            }
          }
          break;
          
        case 'timeline_update':
          setTimelineData(data.timeline);
          break;
          
        case 'job_complete':
        case 'completed':
          setIsProcessing(false);
          setProgress(100);
          setCurrentStage('เสร็จสิ้น');
          
          // Update job status
          if (currentJob) {
            setCurrentJob({
              ...currentJob,
              status: 'completed',
              progress: 100,
              current_stage: 'เสร็จสิ้น',
              updated_at: new Date().toISOString(),
              output_path: data.output_path || currentJob.output_path
            });
          }
          
          // Load final timeline
          if (data.timeline_path) {
            (async () => {
              try {
                const base = getBackendUrl()
                // Handle absolute and relative paths
                const timelinePath = data.timeline_path.startsWith('http') 
                  ? data.timeline_path 
                  : `${base}${data.timeline_path.startsWith('/') ? '' : '/'}${data.timeline_path}`
                const response = await fetch(timelinePath);
                const timeline = await response.json();
                setTimelineData(timeline);
              } catch (err) {
                console.error('Failed to load timeline:', err);
              }
            })();
          }
          break;
          
        case 'error':
          setError(data.message || 'เกิดข้อผิดพลาดในการประมวลผล');
          setIsProcessing(false);
          setProgress(0);
          setCurrentStage('เกิดข้อผิดพลาด');
          break;
          
        case 'job_failed':
        case 'failed':
          setError(data.message || data.detail || 'การแปลล้มเหลว');
          setIsProcessing(false);
          setProgress(0);
          setCurrentStage('ล้มเหลว');
          break;
      }
      
    } catch (err) {
      console.error('Failed to parse WebSocket message:', err);
    }
  }, [messages, timelineData]);
  
  // Handle job cancellation
  const handleCancelJob = useCallback(async () => {
    if (currentJob) {
      await cancelJob(currentJob.job_id);
      setIsProcessing(false);
      disconnect();
      setCurrentJob(null);
    }
  }, [currentJob, cancelJob, disconnect]);
  
  // Handle URL input
  const handleUrlInput = useCallback(async (url: string) => {
    if (!apiKey) {
      setError('กรุณาใส่ API Key ก่อน');
      return;
    }
    
    try {
      setIsProcessing(true);
      setError(null);
      setProgress(0);
      setCurrentStage('กำลังดาวน์โหลดวิดีโอ...');
      
      // Start translation job with URL
      const extra: Record<string, string> = { 
        include_subtitle: includeSubtitle ? 'true' : 'false',
        trim_enabled: trimmingSettings.trim_enabled ? 'true' : 'false',
        trim_mode: trimmingSettings.trim_mode,
        start_time: trimmingSettings.start_time?.toString() || '0',
        end_time: trimmingSettings.end_time?.toString() || '0',
        auto_trim_threshold: trimmingSettings.auto_trim_threshold?.toString() || '5',
        preserve_audio_quality: trimmingSettings.preserve_audio_quality ? 'true' : 'false'
      };
      for (const [k, v] of Object.entries(jobSettings)) extra[k] = String(v);
      const job = await startJob(url, apiKey, true, extra);
      setCurrentJob({
        job_id: job.job_id,
        status: 'pending',
        progress: 0,
        current_stage: 'เริ่มงานแปล...',
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        input_path: job.input_path || '',
        output_path: job.output_path || '',
        settings: {
          source_language: 'auto',
          target_language: 'th',
          translation_backend: 'openai',
          tts_voice: 'auto',
          preserve_timing: true,
          speaker_diarization: false,
          voice_matching: true,
          quality: 'balanced',
          video_trimming: trimmingSettings
        }
      });
      
      if (job.job_id) {
        connect(getWebSocketUrl(job.job_id))
      }
      
      setCurrentStage('เริ่มประมวลผล...');
      
    } catch (err) {
      setError(`เกิดข้อผิดพลาด: ${err instanceof Error ? err.message : 'Unknown error'}`);
      setIsProcessing(false);
    }
  }, [apiKey, startJob, connect]);
  
  return (
    <div style={{ 
      minHeight: '100vh', 
      background: 'linear-gradient(135deg, #eff6ff 0%, #e0e7ff 100%)',
      padding: '1.5rem'
    }}>
      <div style={{ maxWidth: '1200px', margin: '0 auto' }}>
        {/* Header */}
        <div style={{ textAlign: 'center', marginBottom: '2rem' }}>
          <h1 style={{ 
            fontSize: '2.5rem', 
            fontWeight: '700', 
            color: '#1f2937', 
            marginBottom: '1rem',
            margin: '0 0 1rem 0'
          }}>
            🎬 VICTOR Video Translate
          </h1>
          <p style={{ 
            fontSize: '1.125rem', 
            color: '#4b5563',
            margin: '0'
          }}>
            ระบบแปลวิดีโอและสร้างเสียงพากย์อัตโนมัติด้วย AI
          </p>
        </div>
        
        {/* API Key Input */}
        <div style={{
          background: 'white',
          borderRadius: '0.75rem',
          boxShadow: '0 10px 25px rgba(0,0,0,0.1)',
          padding: '1.5rem',
          marginBottom: '1.5rem'
        }}>
          <h2 style={{ 
            fontSize: '1.5rem', 
            fontWeight: '600', 
            marginBottom: '1rem',
            color: '#1f2937',
            margin: '0 0 1rem 0'
          }}>
            🔑 API Configuration
          </h2>
          <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap' }}>
            <input
              type="password"
              placeholder="ใส่ API Key ของคุณ"
              value={apiKey || ''}
              onChange={(e) => onApiKeyChange?.(e.target.value)}
              style={{
                flex: '1',
                minWidth: '300px',
                padding: '0.75rem',
                border: '1px solid #d1d5db',
                borderRadius: '0.5rem',
                fontSize: '0.875rem',
                outline: 'none',
                transition: 'border-color 0.2s ease'
              }}
              onFocus={(e) => e.target.style.borderColor = '#3b82f6'}
              onBlur={(e) => e.target.style.borderColor = '#d1d5db'}
            />
            <button
              onClick={() => onApiKeyChange?.('')}
              style={{
                padding: '0.75rem 1.5rem',
                background: '#6b7280',
                color: 'white',
                border: 'none',
                borderRadius: '0.5rem',
                cursor: 'pointer',
                transition: 'background-color 0.2s ease',
                fontWeight: '500'
              }}
              onMouseEnter={(e) => e.currentTarget.style.background = '#4b5563'}
              onMouseLeave={(e) => e.currentTarget.style.background = '#6b7280'}
            >
              ล้าง
            </button>
          </div>
        </div>
        
        {/* File Upload & URL Input */}
        <div style={{
          background: 'white',
          borderRadius: '0.75rem',
          boxShadow: '0 10px 25px rgba(0,0,0,0.1)',
          padding: '1.5rem',
          marginBottom: '1.5rem'
        }}>
          <h2 style={{ 
            fontSize: '1.5rem', 
            fontWeight: '600', 
            marginBottom: '1rem',
            color: '#1f2937',
            margin: '0 0 1rem 0'
          }}>
            📁 อัปโหลดวิดีโอ
          </h2>
          <div style={{ marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <input 
              id="toggle-sub" 
              type="checkbox" 
              checked={includeSubtitle} 
              onChange={(e) => setIncludeSubtitle(e.target.checked)}
              style={{ accentColor: '#3b82f6' }}
            />
            <label 
              htmlFor="toggle-sub"
              style={{ fontSize: '0.875rem', color: '#374151', cursor: 'pointer' }}
            >
              เพิ่มคำบรรยาย (Subtitle)
            </label>
          </div>
          <FileUpload
            onFileUpload={handleFileUpload}
            onUrlInput={handleUrlInput}
            onVideoInfoChange={handleVideoInfoChange}
            isProcessing={isProcessing}
            onUrlProcessingStart={(jobId: string, url: string) => {
              // สร้าง job object และเชื่อมต่อ WebSocket
              setCurrentJob({
                job_id: jobId,
                status: 'pending',
                progress: 0,
                current_stage: 'เริ่มต้นการประมวลผล URL...',
                created_at: new Date().toISOString(),
                updated_at: new Date().toISOString(),
                input_path: url,
                output_path: '',
                settings: {
                  source_language: 'auto',
                  target_language: 'lo',
                  translation_backend: 'offline',
                  tts_voice: 'auto',
                  preserve_timing: true,
                  speaker_diarization: false,
                  voice_matching: true,
                  quality: 'balanced',
                  video_trimming: trimmingSettings
                }
              });
              
              // เชื่อมต่อ WebSocket
              connect(getWebSocketUrl(jobId));
              setIsProcessing(true);
            }}
            ref={fileInputRef}
          />
        </div>

        {/* Video Trimming Panel */}
        {videoDuration > 0 && (
          <div className="bg-white rounded-lg shadow-lg p-6 mb-6">
            <VideoTrimmingPanel
              settings={trimmingSettings}
              onSettingsChange={handleTrimmingSettingsChange}
              videoDuration={videoDuration}
              isProcessing={isProcessing}
            />
          </div>
        )}

        {/* Video Trimming Examples */}
        {videoDuration > 0 && (
          <div className="mb-6">
            <VideoTrimmingExample />
          </div>
        )}
        
        {/* Progress & Status */}
        {isProcessing && (
          <div className="bg-white rounded-lg shadow-lg p-6 mb-6">
            <h2 className="text-2xl font-semibold mb-4">⚡ สถานะการประมวลผล</h2>
            <ProgressBar 
              progress={progress} 
              stage={currentStage}
            onCancel={handleCancelJob}
            onPause={async () => {
              if (!currentJob) return;
              try {
                const base = getBackendUrl()
                await fetch(`${base}/pause/${currentJob.job_id}`, { method: 'POST' })
                setIsPaused(true)
              } catch {}
            }}
            onResume={async () => {
              if (!currentJob) return;
              try {
                const base = getBackendUrl()
                await fetch(`${base}/resume/${currentJob.job_id}`, { method: 'POST' })
                setIsPaused(false)
              } catch {}
            }}
            onReset={async () => {
              if (!currentJob) return;
              try {
                const base = getBackendUrl()
                await fetch(`${base}/reset/${currentJob.job_id}`, { method: 'POST' })
              } catch {}
            }}
            isPaused={isPaused}
            />
            <RealTimeUpdates 
              messages={messages}
              isConnected={isConnected}
            />
          </div>
        )}
        
        {/* Waveform Timeline */}
        {timelineData && (
          <div className="bg-white rounded-lg shadow-lg p-6 mb-6">
            <h2 className="text-2xl font-semibold mb-4">🎵 Timeline เสียง</h2>
            <WaveformTimeline 
              timelineData={timelineData}
              onSegmentClick={(segment) => {
                if (videoRef.current) {
                  videoRef.current.currentTime = segment.start_time || 0;
                  videoRef.current.play();
                }
              }}
            />
          </div>
        )}
        
        {/* Speaker Profiles */}
        {timelineData?.speakers && (
          <div className="bg-white rounded-lg shadow-lg p-6 mb-6">
            <h2 className="text-2xl font-semibold mb-4">👥 ตัวละคร</h2>
            <SpeakerProfiles 
              speakers={timelineData.speakers}
              onVoiceChange={(speakerId, voiceType) => {
                // Handle voice type change
                console.log(`Changing voice for ${speakerId} to ${voiceType}`);
              }}
            />
          </div>
        )}
        
        {/* Video Preview */}
        {currentJob?.input_path && (
          <div className="bg-white rounded-lg shadow-lg p-6 mb-6">
            <h2 className="text-2xl font-semibold mb-4">🎥 ตัวอย่างวิดีโอ</h2>
            <VideoPreview 
              videoPath={currentJob.input_path}
              ref={videoRef}
            />
          </div>
        )}
        
        {/* Translation Settings */}
        <div className="bg-white rounded-lg shadow-lg p-6 mb-6">
          <h2 className="text-2xl font-semibold mb-4">⚙️ การตั้งค่า</h2>
          <TranslationSettings 
            onSettingsChange={(settings) => {
              setJobSettings(prev => ({ ...prev, ...Object.fromEntries(Object.entries(settings).map(([k, v]) => [k, String(v)])) }))
            }}
          />
        </div>
        
        {/* Download Section */}
        {currentJob?.output_path && !isProcessing && (
          <div className="bg-white rounded-lg shadow-lg p-6 mb-6">
            <h2 className="text-2xl font-semibold mb-4">💾 ดาวน์โหลด</h2>
            <DownloadSection 
              job={currentJob}
              timelineData={timelineData}
            />
          </div>
        )}
        
        {/* Error Display */}
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-6">
            <div className="flex">
              <div className="flex-shrink-0">
                <svg className="h-5 w-5 text-red-400" viewBox="0 0 20 20" fill="currentColor">
                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
                </svg>
              </div>
              <div className="ml-3 flex-1">
                <h3 className="text-sm font-medium text-red-800">เกิดข้อผิดพลาด</h3>
                <div className="mt-2 text-sm text-red-700">{error}</div>
                {currentJob && (
                  <div className="mt-3">
                    <button
                      onClick={() => {
                        setError(null);
                        setIsProcessing(false);
                        setCurrentJob(null);
                        setProgress(0);
                        setCurrentStage('');
                      }}
                      className="bg-red-100 hover:bg-red-200 text-red-800 text-xs font-medium px-3 py-1 rounded"
                    >
                      ล้างข้อผิดพลาดและลองใหม่
                    </button>
                    {currentJob.job_id && (
                      <button
                        onClick={async () => {
                          try {
                            const base = getBackendUrl();
                            const response = await fetch(`${base}/logs/${currentJob.job_id}`);
                            const data = await response.json();
                            console.log('Job logs:', data.logs);
                            alert('ดู Console สำหรับ logs รายละเอียด');
                          } catch (err) {
                            console.error('Failed to fetch logs:', err);
                          }
                        }}
                        className="ml-2 bg-blue-100 hover:bg-blue-200 text-blue-800 text-xs font-medium px-3 py-1 rounded"
                      >
                        ดู Debug Logs
                      </button>
                    )}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
