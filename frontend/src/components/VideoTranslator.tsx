import React, { useState, useRef, useEffect, useCallback } from 'react';
import { WaveformTimeline } from './WaveformTimeline';
import { ProgressBar } from './ProgressBar';
import { SpeakerProfiles } from './SpeakerProfiles';
import { TranslationSettings } from './TranslationSettings';
import { FileUpload } from './FileUpload';
import { RealTimeUpdates } from './RealTimeUpdates';
import { VideoPreview } from './VideoPreview';
import { DownloadSection } from './DownloadSection';
import { useWebSocket } from '../hooks/useWebSocket';
import { useTranslationJob } from '../hooks/useTranslationJob';
import { 
  TranslationJob, 
  TimelineData 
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
  const [progress, setProgress] = useState(0);
  const [currentStage, setCurrentStage] = useState<string>('');
  const [error, setError] = useState<string | null>(null);
  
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
    return `ws://127.0.0.1:8000/ws/${jobId}`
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
      const job = await startJob(file, apiKey);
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
          quality: 'balanced'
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
          setIsProcessing(false);
          setProgress(100);
          setCurrentStage('เสร็จสิ้น');
          
          // Load final timeline
          if (data.timeline_path) {
            (async () => {
              try {
                const response = await fetch(data.timeline_path);
                const timeline = await response.json();
                setTimelineData(timeline);
              } catch (err) {
                console.error('Failed to load timeline:', err);
              }
            })();
          }
          break;
          
        case 'error':
          setError(data.message);
          setIsProcessing(false);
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
      const job = await startJob(url, apiKey, true);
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
          quality: 'balanced'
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
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 p-6">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="text-center mb-8">
          <h1 className="text-4xl font-bold text-gray-900 mb-4">
            🎬 ระบบแปลวิดีโอระดับเทพ
          </h1>
          <p className="text-xl text-gray-600">
            แปลวิดีโอพร้อมรักษาจังหวะการพูดและแยกตัวละครแบบแม่นยำ
          </p>
        </div>
        
        {/* API Key Input */}
        <div className="bg-white rounded-lg shadow-lg p-6 mb-6">
          <h2 className="text-2xl font-semibold mb-4">🔑 API Configuration</h2>
          <div className="flex gap-4">
            <input
              type="password"
              placeholder="ใส่ API Key ของคุณ"
              value={apiKey || ''}
              onChange={(e) => onApiKeyChange?.(e.target.value)}
              className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
            <button
              onClick={() => onApiKeyChange?.('')}
              className="px-6 py-2 bg-gray-500 text-white rounded-lg hover:bg-gray-600 transition-colors"
            >
              ล้าง
            </button>
          </div>
        </div>
        
        {/* File Upload & URL Input */}
        <div className="bg-white rounded-lg shadow-lg p-6 mb-6">
          <h2 className="text-2xl font-semibold mb-4">📁 อัปโหลดวิดีโอ</h2>
          <FileUpload
            onFileUpload={handleFileUpload}
            onUrlInput={handleUrlInput}
            isProcessing={isProcessing}
            ref={fileInputRef}
          />
        </div>
        
        {/* Progress & Status */}
        {isProcessing && (
          <div className="bg-white rounded-lg shadow-lg p-6 mb-6">
            <h2 className="text-2xl font-semibold mb-4">⚡ สถานะการประมวลผล</h2>
            <ProgressBar 
              progress={progress} 
              stage={currentStage}
              onCancel={handleCancelJob}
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
              console.log('Settings changed:', settings);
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
              <div className="ml-3">
                <h3 className="text-sm font-medium text-red-800">เกิดข้อผิดพลาด</h3>
                <div className="mt-2 text-sm text-red-700">{error}</div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
