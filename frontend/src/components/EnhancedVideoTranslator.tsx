/**
 * Enhanced Video Translator with Beautiful UI
 * AI Video Content Creator - Main Component
 */

import React, { useState, useRef, useEffect, useCallback } from 'react';
import { Layout, Card, Space, Button, Typography, Badge, Divider } from 'antd';
import { 
  Upload, 
  Settings, 
  Scissors, 
  Play, 
  Download,
  Sparkles,
  Cpu,
  Zap
} from 'lucide-react';
import { AppHeader } from './AppHeader';
import { LanguageSwitcher } from './LanguageSwitcher';
import { WaveformTimeline } from './WaveformTimeline';
import { ProgressBar } from './ProgressBar';
import { SpeakerProfiles } from './SpeakerProfiles';
import { OrganizedSettingsPanel } from './OrganizedSettingsPanel';
import { FileUpload } from './FileUpload';
import { RealTimeUpdates } from './RealTimeUpdates';
import { VideoPreview } from './VideoPreview';
import { DownloadSection } from './DownloadSection';
import { VideoTrimmingPanel } from './VideoTrimmingPanel';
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

const { Content, Sider } = Layout;
const { Title, Text } = Typography;

interface EnhancedVideoTranslatorProps {
  apiKey?: string;
  onApiKeyChange?: (key: string) => void;
}

export const EnhancedVideoTranslator: React.FC<EnhancedVideoTranslatorProps> = ({ 
  apiKey, 
  onApiKeyChange 
}) => {
  const { t } = useTranslation();
  
  // State management
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);
  const [currentJob, setCurrentJob] = useState<TranslationJob | null>(null);
  const [timelineData, setTimelineData] = useState<TimelineData | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [includeSubtitle, setIncludeSubtitle] = useState(true);
  const [jobSettings, setJobSettings] = useState<Record<string, any>>({
    source_language: 'auto',
    target_language: 'th',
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
    asr_model: 'medium',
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
  const [activeTab, setActiveTab] = useState<'upload' | 'settings' | 'trimming' | 'processing'>('upload');
  const [showAdvancedSettings, setShowAdvancedSettings] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  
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
    
    // Auto-set end time for trimming
    if (trimmingSettings.end_time === 0) {
      setTrimmingSettings(prev => ({
        ...prev,
        end_time: duration
      }));
    }
  }, [trimmingSettings.end_time]);

  // Navigation tabs with beautiful design
  const navigationTabs = [
    {
      key: 'upload',
      label: t('tabs.upload'),
      icon: <Upload size={18} />,
      color: '#1890ff'
    },
    {
      key: 'settings',
      label: t('tabs.settings'),
      icon: <Settings size={18} />,
      color: '#722ed1'
    },
    {
      key: 'trimming',
      label: t('tabs.trimming'),
      icon: <Scissors size={18} />,
      color: '#fa541c'
    },
    {
      key: 'processing',
      label: t('tabs.processing'),
      icon: <Play size={18} />,
      color: '#52c41a'
    }
  ];

  const handleStartTranslation = useCallback(async () => {
    if (!uploadedFile) return;
    
    setIsProcessing(true);
    setActiveTab('processing');
    setError(null);
    
    try {
      const result = await startJob({
        file: uploadedFile,
        settings: {
          ...jobSettings,
          trimming: trimmingSettings,
          voiceMappings
        }
      });
      
      setCurrentJob(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
      setIsProcessing(false);
    }
  }, [uploadedFile, jobSettings, trimmingSettings, voiceMappings, startJob]);

  return (
    <Layout style={{ minHeight: '100vh', background: '#f0f2f5' }}>
      <AppHeader />
      
      <Layout>
        {/* Sidebar */}
        <Sider 
          width={280} 
          collapsible
          collapsed={collapsed}
          onCollapse={setCollapsed}
          style={{
            background: '#ffffff',
            boxShadow: '2px 0 8px rgba(0,0,0,0.1)',
            borderRight: '1px solid #e8e8e8'
          }}
        >
          <div style={{ padding: '16px' }}>
            {/* Navigation Tabs */}
            <Space direction="vertical" size="small" style={{ width: '100%' }}>
              {navigationTabs.map((tab) => (
                <Button
                  key={tab.key}
                  type={activeTab === tab.key ? 'primary' : 'text'}
                  icon={tab.icon}
                  onClick={() => setActiveTab(tab.key as any)}
                  style={{
                    width: '100%',
                    height: '48px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: collapsed ? 'center' : 'flex-start',
                    borderRadius: '8px',
                    background: activeTab === tab.key ? tab.color : 'transparent',
                    borderColor: activeTab === tab.key ? tab.color : 'transparent',
                    color: activeTab === tab.key ? '#ffffff' : '#666666'
                  }}
                >
                  {!collapsed && tab.label}
                </Button>
              ))}
            </Space>

            {!collapsed && (
              <>
                <Divider />
                
                {/* Quick Stats */}
                <Card 
                  size="small" 
                  style={{ 
                    background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                    border: 'none',
                    borderRadius: '12px'
                  }}
                >
                  <Space direction="vertical" size="small" style={{ width: '100%' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <Text style={{ color: '#ffffff', fontSize: '12px' }}>
                        {t('processing.progress')}
                      </Text>
                      <Text style={{ color: '#ffffff', fontSize: '12px', fontWeight: 600 }}>
                        {progress}%
                      </Text>
                    </div>
                    
                    <div style={{
                      height: '4px',
                      background: 'rgba(255,255,255,0.3)',
                      borderRadius: '2px',
                      overflow: 'hidden'
                    }}>
                      <div style={{
                        height: '100%',
                        width: `${progress}%`,
                        background: '#ffffff',
                        borderRadius: '2px',
                        transition: 'width 0.3s ease'
                      }} />
                    </div>
                    
                    {currentStage && (
                      <Text style={{ color: 'rgba(255,255,255,0.9)', fontSize: '11px' }}>
                        {currentStage}
                      </Text>
                    )}
                  </Space>
                </Card>

                {/* Connection Status */}
                <div style={{ marginTop: '12px' }}>
                  <Badge 
                    status={isConnected ? 'success' : 'error'} 
                    text={
                      <Text style={{ fontSize: '12px', color: '#666666' }}>
                        {isConnected ? t('realtime.connected') : t('realtime.disconnected')}
                      </Text>
                    } 
                  />
                </div>
              </>
            )}
          </div>
        </Sider>

        {/* Main Content */}
        <Content style={{ padding: '24px', background: '#f0f2f5' }}>
          <div style={{ maxWidth: '1200px', margin: '0 auto' }}>
            {/* Upload Tab */}
            {activeTab === 'upload' && (
              <Card 
                title={
                  <Space>
                    <Upload size={20} />
                    {t('upload.title')}
                  </Space>
                }
                style={{ borderRadius: '12px' }}
              >
                <FileUpload
                  onFileSelected={setUploadedFile}
                  onVideoInfo={handleVideoInfoChange}
                />
                
                {uploadedFile && (
                  <div style={{ marginTop: '24px' }}>
                    <VideoPreview
                      file={uploadedFile}
                      ref={videoRef}
                      onVideoInfo={handleVideoInfoChange}
                    />
                  </div>
                )}
              </Card>
            )}

            {/* Settings Tab */}
            {activeTab === 'settings' && (
              <Card 
                title={
                  <Space>
                    <Settings size={20} />
                    {t('settings.title')}
                  </Space>
                }
                style={{ borderRadius: '12px' }}
              >
                <OrganizedSettingsPanel
                  settings={jobSettings}
                  onSettingsChange={setJobSettings}
                  showAdvanced={showAdvancedSettings}
                  onToggleAdvanced={setShowAdvancedSettings}
                />
              </Card>
            )}

            {/* Trimming Tab */}
            {activeTab === 'trimming' && (
              <Card 
                title={
                  <Space>
                    <Scissors size={20} />
                    {t('trimming.title')}
                  </Space>
                }
                style={{ borderRadius: '12px' }}
              >
                <VideoTrimmingPanel
                  settings={trimmingSettings}
                  onSettingsChange={setTrimmingSettings}
                  videoDuration={videoDuration}
                  videoRef={videoRef}
                />
              </Card>
            )}

            {/* Processing Tab */}
            {activeTab === 'processing' && (
              <Space direction="vertical" size="large" style={{ width: '100%' }}>
                <Card 
                  title={
                    <Space>
                      <Play size={20} />
                      {t('processing.title')}
                    </Space>
                  }
                  style={{ borderRadius: '12px' }}
                  extra={
                    <Button
                      type="primary"
                      icon={<Sparkles size={16} />}
                      onClick={handleStartTranslation}
                      disabled={!uploadedFile || isProcessing}
                      style={{
                        background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                        border: 'none',
                        borderRadius: '8px'
                      }}
                    >
                      {t('buttons.start')}
                    </Button>
                  }
                >
                  <ProgressBar
                    progress={progress}
                    stage={currentStage}
                    error={error}
                    isPaused={isPaused}
                  />
                </Card>

                {currentJob && (
                  <>
                    <Card title={t('realtime.title')} style={{ borderRadius: '12px' }}>
                      <RealTimeUpdates
                        job={currentJob}
                        onProgress={setProgress}
                        onStageChange={setCurrentStage}
                        onError={setError}
                      />
                    </Card>

                    {timelineData && (
                      <Card title={t('timeline.title')} style={{ borderRadius: '12px' }}>
                        <WaveformTimeline
                          timelineData={timelineData}
                          currentTime={0}
                          onTimeChange={() => {}}
                        />
                      </Card>
                    )}
                  </>
                )}

                {/* Download Section */}
                {currentJob?.status === 'completed' && (
                  <Card 
                    title={
                      <Space>
                        <Download size={20} />
                        {t('results.title')}
                      </Space>
                    }
                    style={{ borderRadius: '12px' }}
                  >
                    <DownloadSection
                      job={currentJob}
                      includeSubtitle={includeSubtitle}
                      onToggleSubtitle={setIncludeSubtitle}
                    />
                  </Card>
                )}
              </Space>
            )}
          </div>
        </Content>
      </Layout>
    </Layout>
  );
};