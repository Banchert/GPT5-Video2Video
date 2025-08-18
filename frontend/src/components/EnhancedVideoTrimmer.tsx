import React, { useState, useRef, useEffect, useCallback } from 'react';
import { Button, Card, Space, Slider, Typography, Row, Col, Divider } from 'antd';
import { 
  PlayCircleOutlined, 
  PauseCircleOutlined, 
  ScissorOutlined,
  ReloadOutlined,
  FastForwardOutlined,
  FastBackwardOutlined
} from '@ant-design/icons';
import { useTranslation } from '../hooks/useTranslation';

const { Title, Text } = Typography;

interface EnhancedVideoTrimmerProps {
  videoFile: File | null;
  videoUrl: string | null;
  onTrimSettingsChange: (settings: {
    enabled: boolean;
    startTime: number;
    endTime: number;
    duration: number;
  }) => void;
}

export const EnhancedVideoTrimmer: React.FC<EnhancedVideoTrimmerProps> = ({
  videoFile,
  videoUrl,
  onTrimSettingsChange
}) => {
  const { t } = useTranslation();
  const videoRef = useRef<HTMLVideoElement>(null);
  
  // Video states
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [volume, setVolume] = useState(1);
  
  // Trimming states
  const [trimEnabled, setTrimEnabled] = useState(false);
  const [trimRange, setTrimRange] = useState<[number, number]>([0, 100]);
  const [startTime, setStartTime] = useState(0);
  const [endTime, setEndTime] = useState(0);
  
  // UI states
  const [isVideoLoaded, setIsVideoLoaded] = useState(false);
  const [playbackRate, setPlaybackRate] = useState(1);

  // Format time helper
  const formatTime = useCallback((seconds: number): string => {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = Math.floor(seconds % 60);
    
    if (hours > 0) {
      return `${hours}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    }
    return `${minutes}:${secs.toString().padStart(2, '0')}`;
  }, []);

  // Video event handlers
  const handleVideoLoad = useCallback(() => {
    if (videoRef.current) {
      const videoDuration = videoRef.current.duration;
      setDuration(videoDuration);
      setEndTime(videoDuration);
      setTrimRange([0, 100]);
      setIsVideoLoaded(true);
      
      // Notify parent component
      onTrimSettingsChange({
        enabled: trimEnabled,
        startTime: 0,
        endTime: videoDuration,
        duration: videoDuration
      });
    }
  }, [trimEnabled, onTrimSettingsChange]);

  const handleTimeUpdate = useCallback(() => {
    if (videoRef.current) {
      setCurrentTime(videoRef.current.currentTime);
      
      // Auto-pause at trim end time if trimming is enabled
      if (trimEnabled && videoRef.current.currentTime >= endTime) {
        videoRef.current.pause();
        setIsPlaying(false);
      }
    }
  }, [trimEnabled, endTime]);

  // Playback controls
  const togglePlayPause = useCallback(() => {
    if (videoRef.current) {
      if (isPlaying) {
        videoRef.current.pause();
      } else {
        // If at end of trim range, seek to start
        if (trimEnabled && currentTime >= endTime) {
          videoRef.current.currentTime = startTime;
        }
        videoRef.current.play();
      }
      setIsPlaying(!isPlaying);
    }
  }, [isPlaying, trimEnabled, currentTime, endTime, startTime]);

  const seekTo = useCallback((time: number) => {
    if (videoRef.current) {
      videoRef.current.currentTime = Math.max(0, Math.min(time, duration));
      setCurrentTime(time);
    }
  }, [duration]);

  const seekToTrimStart = useCallback(() => {
    seekTo(startTime);
  }, [seekTo, startTime]);

  const seekToTrimEnd = useCallback(() => {
    seekTo(endTime);
  }, [seekTo, endTime]);

  const playTrimmedSection = useCallback(() => {
    if (videoRef.current) {
      videoRef.current.currentTime = startTime;
      videoRef.current.play();
      setIsPlaying(true);
    }
  }, [startTime]);

  // Trim range handlers
  const handleTrimRangeChange = useCallback((value: [number, number]) => {
    setTrimRange(value);
    const newStartTime = (value[0] / 100) * duration;
    const newEndTime = (value[1] / 100) * duration;
    setStartTime(newStartTime);
    setEndTime(newEndTime);
    
    onTrimSettingsChange({
      enabled: trimEnabled,
      startTime: newStartTime,
      endTime: newEndTime,
      duration: newEndTime - newStartTime
    });
  }, [duration, trimEnabled, onTrimSettingsChange]);

  const handleTrimToggle = useCallback((enabled: boolean) => {
    setTrimEnabled(enabled);
    onTrimSettingsChange({
      enabled,
      startTime,
      endTime,
      duration: endTime - startTime
    });
  }, [startTime, endTime, onTrimSettingsChange]);

  // Quick trim presets
  const quickTrimPresets = [
    { label: '30s', seconds: 30 },
    { label: '1min', seconds: 60 },
    { label: '2min', seconds: 120 },
    { label: '5min', seconds: 300 },
  ];

  const applyQuickTrim = useCallback((seconds: number) => {
    const newEndTime = Math.min(startTime + seconds, duration);
    const newTrimRange: [number, number] = [
      (startTime / duration) * 100,
      (newEndTime / duration) * 100
    ];
    setTrimRange(newTrimRange);
    setEndTime(newEndTime);
    
    onTrimSettingsChange({
      enabled: trimEnabled,
      startTime,
      endTime: newEndTime,
      duration: newEndTime - startTime
    });
  }, [startTime, duration, trimEnabled, onTrimSettingsChange]);

  const resetTrim = useCallback(() => {
    setTrimRange([0, 100]);
    setStartTime(0);
    setEndTime(duration);
    
    onTrimSettingsChange({
      enabled: trimEnabled,
      startTime: 0,
      endTime: duration,
      duration: duration
    });
  }, [duration, trimEnabled, onTrimSettingsChange]);

  // Progress percentage for timeline
  const progressPercent = duration > 0 ? (currentTime / duration) * 100 : 0;

  useEffect(() => {
    const video = videoRef.current;
    if (video) {
      video.addEventListener('loadedmetadata', handleVideoLoad);
      video.addEventListener('timeupdate', handleTimeUpdate);
      video.addEventListener('play', () => setIsPlaying(true));
      video.addEventListener('pause', () => setIsPlaying(false));
      
      return () => {
        video.removeEventListener('loadedmetadata', handleVideoLoad);
        video.removeEventListener('timeupdate', handleTimeUpdate);
        video.removeEventListener('play', () => setIsPlaying(true));
        video.removeEventListener('pause', () => setIsPlaying(false));
      };
    }
  }, [handleVideoLoad, handleTimeUpdate]);

  if (!videoUrl) {
    return (
      <Card className="text-center p-8">
        <ScissorOutlined className="text-4xl text-gray-400 mb-4" />
        <Title level={4} className="text-gray-500">
          {t('trimming.title')}
        </Title>
        <Text className="text-gray-400">
          กรุณาอัปโหลดวิดีโอก่อนเพื่อใช้ฟีเจอร์ตัดวิดีโอ
        </Text>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      {/* Video Player */}
      <Card>
        <div className="relative">
          <video
            ref={videoRef}
            src={videoUrl}
            className="w-full max-h-96 rounded-lg bg-black"
            onClick={togglePlayPause}
            style={{ aspectRatio: '16/9', objectFit: 'contain' }}
          />
          
          {/* Video Overlay Controls */}
          <div className="absolute inset-0 flex items-center justify-center opacity-0 hover:opacity-100 transition-opacity bg-black bg-opacity-20 rounded-lg">
            <Button
              type="text"
              size="large"
              icon={isPlaying ? <PauseCircleOutlined /> : <PlayCircleOutlined />}
              onClick={togglePlayPause}
              className="text-white text-4xl border-none shadow-lg"
            />
          </div>
          
          {/* Video Info Overlay */}
          <div className="absolute bottom-4 left-4 bg-black bg-opacity-60 text-white px-3 py-1 rounded text-sm">
            {formatTime(currentTime)} / {formatTime(duration)}
            {trimEnabled && (
              <span className="ml-2 text-yellow-300">
                (ตัด: {formatTime(endTime - startTime)})
              </span>
            )}
          </div>
        </div>
      </Card>

      {/* Playback Controls */}
      <Card title="🎮 ควบคุมการเล่น">
        <Row gutter={[16, 16]} align="middle">
          <Col span={12}>
            <Space size="middle">
              <Button
                icon={<FastBackwardOutlined />}
                onClick={() => seekTo(currentTime - 10)}
                disabled={!isVideoLoaded}
              >
                -10s
              </Button>
              
              <Button
                type="primary"
                size="large"
                icon={isPlaying ? <PauseCircleOutlined /> : <PlayCircleOutlined />}
                onClick={togglePlayPause}
                disabled={!isVideoLoaded}
              >
                {isPlaying ? 'หยุด' : 'เล่น'}
              </Button>
              
              <Button
                icon={<FastForwardOutlined />}
                onClick={() => seekTo(currentTime + 10)}
                disabled={!isVideoLoaded}
              >
                +10s
              </Button>
            </Space>
          </Col>
          
          <Col span={12}>
            <div>
              <Text strong>ความเร็ว: </Text>
              <Space>
                {[0.5, 0.75, 1, 1.25, 1.5, 2].map(rate => (
                  <Button
                    key={rate}
                    size="small"
                    type={playbackRate === rate ? 'primary' : 'default'}
                    onClick={() => {
                      setPlaybackRate(rate);
                      if (videoRef.current) {
                        videoRef.current.playbackRate = rate;
                      }
                    }}
                  >
                    {rate}x
                  </Button>
                ))}
              </Space>
            </div>
          </Col>
        </Row>
      </Card>

      {/* Timeline Scrubber */}
      <Card title="⏱️ Timeline">
        <div className="space-y-4">
          <div className="relative">
            <Slider
              value={progressPercent}
              onChange={(value) => seekTo((value / 100) * duration)}
              disabled={!isVideoLoaded}
              tooltip={{ formatter: (value) => formatTime((value! / 100) * duration) }}
              className="mb-2"
            />
            <div className="flex justify-between text-xs text-gray-500">
              <span>0:00</span>
              <span>{formatTime(duration)}</span>
            </div>
          </div>
        </div>
      </Card>

      {/* Trimming Controls */}
      <Card 
        title={
          <div className="flex items-center justify-between">
            <span>✂️ การตัดวิดีโอ</span>
            <Button
              type={trimEnabled ? 'primary' : 'default'}
              icon={<ScissorOutlined />}
              onClick={() => handleTrimToggle(!trimEnabled)}
              disabled={!isVideoLoaded}
            >
              {trimEnabled ? 'ปิดการตัด' : 'เปิดการตัด'}
            </Button>
          </div>
        }
      >
        {trimEnabled && isVideoLoaded && (
          <div className="space-y-4">
            {/* Trim Range Slider */}
            <div>
              <Text strong className="block mb-2">เลือกช่วงที่ต้องการตัด:</Text>
              <Slider
                range
                value={trimRange}
                onChange={handleTrimRangeChange}
                tooltip={{
                  formatter: (value) => formatTime((value! / 100) * duration)
                }}
                className="mb-4"
              />
              
              <div className="flex justify-between text-sm">
                <span className="text-red-500">
                  🔴 เริ่ม: {formatTime(startTime)}
                </span>
                <span className="text-blue-500">
                  📏 ความยาว: {formatTime(endTime - startTime)}
                </span>
                <span className="text-green-500">
                  🟢 สิ้นสุด: {formatTime(endTime)}
                </span>
              </div>
            </div>

            <Divider />

            {/* Trim Controls */}
            <Row gutter={[16, 16]}>
              <Col span={12}>
                <Space direction="vertical" className="w-full">
                  <Text strong>🎯 ควบคุมการตัด:</Text>
                  <Space wrap>
                    <Button onClick={seekToTrimStart} size="small">
                      ไปจุดเริ่ม
                    </Button>
                    <Button onClick={seekToTrimEnd} size="small">
                      ไปจุดสิ้นสุด
                    </Button>
                    <Button 
                      type="primary" 
                      onClick={playTrimmedSection}
                      icon={<PlayCircleOutlined />}
                    >
                      เล่นช่วงที่ตัด
                    </Button>
                  </Space>
                </Space>
              </Col>
              
              <Col span={12}>
                <Space direction="vertical" className="w-full">
                  <Text strong>⚡ ตัดเร็ว:</Text>
                  <Space wrap>
                    {quickTrimPresets.map(preset => (
                      <Button
                        key={preset.seconds}
                        size="small"
                        onClick={() => applyQuickTrim(preset.seconds)}
                      >
                        {preset.label}
                      </Button>
                    ))}
                    <Button 
                      icon={<ReloadOutlined />}
                      onClick={resetTrim}
                      size="small"
                    >
                      รีเซ็ต
                    </Button>
                  </Space>
                </Space>
              </Col>
            </Row>

            {/* Trim Summary */}
            <div className="bg-blue-50 p-4 rounded-lg">
              <Text strong className="text-blue-800">📋 สรุปการตัด:</Text>
              <div className="mt-2 space-y-1 text-sm">
                <div>• วิดีโอต้นฉบับ: {formatTime(duration)}</div>
                <div>• ช่วงที่เลือก: {formatTime(startTime)} - {formatTime(endTime)}</div>
                <div>• ความยาวหลังตัด: <span className="font-semibold text-blue-600">{formatTime(endTime - startTime)}</span></div>
                <div>• ประหยัดเวลา: {formatTime(duration - (endTime - startTime))} ({Math.round(((duration - (endTime - startTime)) / duration) * 100)}%)</div>
              </div>
            </div>
          </div>
        )}

        {!trimEnabled && isVideoLoaded && (
          <div className="text-center py-8 text-gray-500">
            <ScissorOutlined className="text-3xl mb-2" />
            <div>คลิก "เปิดการตัด" เพื่อเริ่มตัดวิดีโอ</div>
          </div>
        )}
      </Card>
    </div>
  );
};

export default EnhancedVideoTrimmer;
