import React, { useState, useRef, useEffect, useCallback } from 'react';

interface VideoTrimmerProps {
  enableTrimming: boolean;
  setEnableTrimming: (enable: boolean) => void;
  startTime: string;
  setStartTime: (time: string) => void;
  endTime: string;
  setEndTime: (time: string) => void;
  colors: any;
  borders: any;
  radius: any;
  inputStyle: any;
  labelStyle: any;
  // Enhanced props for video trimmer
  videoUrl?: string | null;
  videoDuration?: number;
  onSeekTo?: (time: number) => void;
  videoRef?: React.RefObject<HTMLVideoElement>;
}

const VideoTrimmer: React.FC<VideoTrimmerProps> = ({
  enableTrimming,
  setEnableTrimming,
  startTime,
  setStartTime,
  endTime,
  setEndTime,
  colors,
  borders,
  radius,
  inputStyle,
  labelStyle,
  videoUrl,
  videoDuration = 0,
  onSeekTo,
  videoRef
}) => {
  const [currentTime, setCurrentTime] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [trimStartPercent, setTrimStartPercent] = useState(0);
  const [trimEndPercent, setTrimEndPercent] = useState(100);
  const [isDragging, setIsDragging] = useState(false);
  const [dragType, setDragType] = useState<'start' | 'end' | null>(null);
  
  const timelineRef = useRef<HTMLDivElement>(null);
  const startHandleRef = useRef<HTMLDivElement>(null);
  const endHandleRef = useRef<HTMLDivElement>(null);

  // Convert time string to seconds
  const timeStringToSeconds = useCallback((timeStr: string): number => {
    const parts = timeStr.split(':').map(Number);
    if (parts.length === 3 && parts[0] !== undefined && parts[1] !== undefined && parts[2] !== undefined) {
      return parts[0] * 3600 + parts[1] * 60 + parts[2];
    }
    return 0;
  }, []);

  // Convert seconds to time string
  const secondsToTimeString = useCallback((seconds: number): string => {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = Math.floor(seconds % 60);
    return `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  }, []);

  // Update percentages when time strings change
  useEffect(() => {
    if (videoDuration > 0) {
      const startSeconds = timeStringToSeconds(startTime);
      const endSeconds = timeStringToSeconds(endTime);
      setTrimStartPercent((startSeconds / videoDuration) * 100);
      setTrimEndPercent((endSeconds / videoDuration) * 100);
    }
  }, [startTime, endTime, videoDuration, timeStringToSeconds]);

  // Monitor video current time
  useEffect(() => {
    if (videoRef?.current) {
      const video = videoRef.current;
      const handleTimeUpdate = () => setCurrentTime(video.currentTime);
      const handlePlay = () => setIsPlaying(true);
      const handlePause = () => setIsPlaying(false);
      
      video.addEventListener('timeupdate', handleTimeUpdate);
      video.addEventListener('play', handlePlay);
      video.addEventListener('pause', handlePause);
      
      return () => {
        video.removeEventListener('timeupdate', handleTimeUpdate);
        video.removeEventListener('play', handlePlay);
        video.removeEventListener('pause', handlePause);
      };
    }
    return undefined;
  }, [videoRef]);

  // Handle mouse events for dragging
  const handleMouseDown = useCallback((e: React.MouseEvent, type: 'start' | 'end') => {
    e.preventDefault();
    setIsDragging(true);
    setDragType(type);
  }, []);

  const handleMouseMove = useCallback((e: React.MouseEvent) => {
    if (!isDragging || !timelineRef.current) return;
    
    const rect = timelineRef.current.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const percent = Math.max(0, Math.min(100, (x / rect.width) * 100));
    
    if (dragType === 'start') {
      const newStartPercent = Math.min(percent, trimEndPercent - 5);
      setTrimStartPercent(newStartPercent);
      const newStartTime = (newStartPercent / 100) * videoDuration;
      setStartTime(secondsToTimeString(newStartTime));
    } else if (dragType === 'end') {
      const newEndPercent = Math.max(percent, trimStartPercent + 5);
      setTrimEndPercent(newEndPercent);
      const newEndTime = (newEndPercent / 100) * videoDuration;
      setEndTime(secondsToTimeString(newEndTime));
    }
  }, [isDragging, dragType, trimStartPercent, trimEndPercent, videoDuration, setStartTime, setEndTime, secondsToTimeString]);

  const handleMouseUp = useCallback(() => {
    setIsDragging(false);
    setDragType(null);
  }, []);

  // Add global mouse event listeners
  useEffect(() => {
    if (isDragging) {
      document.addEventListener('mousemove', handleMouseMove as any);
      document.addEventListener('mouseup', handleMouseUp);
      return () => {
        document.removeEventListener('mousemove', handleMouseMove as any);
        document.removeEventListener('mouseup', handleMouseUp);
      };
    }
  }, [isDragging, handleMouseMove, handleMouseUp]);

  // Seek to specific time
  const seekToTime = useCallback((time: number) => {
    if (videoRef?.current) {
      videoRef.current.currentTime = time;
      setCurrentTime(time);
      if (onSeekTo) onSeekTo(time);
    }
  }, [onSeekTo, videoRef]);

  // Play from trim start
  const playFromTrimStart = useCallback(() => {
    const startSeconds = timeStringToSeconds(startTime);
    seekToTime(startSeconds);
    if (videoRef?.current) {
      videoRef.current.play();
      setIsPlaying(true);
    }
  }, [startTime, seekToTime, timeStringToSeconds, videoRef]);

  // Play trim selection
  const playTrimSelection = useCallback(() => {
    const startSeconds = timeStringToSeconds(startTime);
    const endSeconds = timeStringToSeconds(endTime);
    
    seekToTime(startSeconds);
    
    if (videoRef?.current) {
      videoRef.current.play();
      setIsPlaying(true);
      
      // Stop at end time
      const checkTime = () => {
        if (videoRef.current && videoRef.current.currentTime >= endSeconds) {
          videoRef.current.pause();
          setIsPlaying(false);
        } else if (isPlaying) {
          requestAnimationFrame(checkTime);
        }
      };
      requestAnimationFrame(checkTime);
    }
  }, [startTime, endTime, seekToTime, timeStringToSeconds, isPlaying, videoRef]);

  // Handle timeline click
  const handleTimelineClick = useCallback((e: React.MouseEvent) => {
    if (timelineRef.current && videoDuration > 0) {
      const rect = timelineRef.current.getBoundingClientRect();
      const percent = ((e.clientX - rect.left) / rect.width) * 100;
      const time = (percent / 100) * videoDuration;
      seekToTime(time);
    }
  }, [videoDuration, seekToTime]);



  // Quick trim buttons
  const quickTrimButtons = [
    {
      label: '30 วินาที',
      action: () => {
        setStartTime('00:00:00');
        setEndTime('00:00:30');
      }
    },
    {
      label: '1 นาที',
      action: () => {
        setStartTime('00:00:00');
        setEndTime('00:01:00');
      }
    },
    {
      label: '5 นาที',
      action: () => {
        setStartTime('00:00:00');
        setEndTime('00:05:00');
      }
    },
    {
      label: 'กลาง (1 นาที)',
      action: () => {
        const midPoint = videoDuration / 2;
        const start = Math.max(0, midPoint - 30);
        const end = Math.min(videoDuration, midPoint + 30);
        setStartTime(secondsToTimeString(start));
        setEndTime(secondsToTimeString(end));
      }
    },
    {
      label: 'สุดท้าย (1 นาที)',
      action: () => {
        const end = videoDuration;
        const start = Math.max(0, end - 60);
        setStartTime(secondsToTimeString(start));
        setEndTime(secondsToTimeString(end));
      }
    },
    {
      label: 'วิดีโอเต็ม',
      action: () => {
        setStartTime('00:00:00');
        setEndTime(secondsToTimeString(videoDuration));
      }
    }
  ];

  return (
    <div style={{ marginBottom: '1.5rem' }}>
      <div style={{ 
        display: 'flex', 
        alignItems: 'center', 
        gap: '0.5rem', 
        marginBottom: '0.5rem',
        background: 'rgba(139, 92, 246, 0.05)',
        padding: '0.75rem',
        borderRadius: radius.sm,
        border: '1px solid rgba(139, 92, 246, 0.2)',
      }}>
        <input 
          type="checkbox" 
          checked={enableTrimming}
          onChange={(e) => setEnableTrimming(e.target.checked)}
          style={{ width: '1.2rem', height: '1.2rem', accentColor: colors.secondary }}
        />
        <label style={{ fontWeight: '500' }}>
          ✂️ ตัดวิดีโอก่อนแปล
        </label>
      </div>
      
      {enableTrimming && (
        <div style={{
          padding: '1rem',
          background: 'rgba(139, 92, 246, 0.05)',
          borderRadius: radius.sm,
          marginTop: '0.5rem',
          marginBottom: '0.5rem'
        }}>
          {/* Enhanced Timeline Slider (only if video is loaded) */}
          {videoUrl && videoDuration > 0 && (
            <div style={{ marginBottom: '1rem' }}>
              <h5 style={{
                fontSize: '0.95rem',
                fontWeight: '600',
                marginBottom: '0.75rem',
                color: '#1e293b'
              }}>
                🎬 ลากวางเพื่อตัดวิดีโอ
              </h5>
              
              {/* Control Buttons */}
              <div style={{
                display: 'flex',
                gap: '0.5rem',
                marginBottom: '0.75rem',
                justifyContent: 'center',
                flexWrap: 'wrap'
              }}>
                <button
                  type="button"
                  onClick={playFromTrimStart}
                  style={{
                    padding: '0.4rem 0.8rem',
                    border: '1px solid #ef4444',
                    borderRadius: '6px',
                    background: 'white',
                    color: '#ef4444',
                    cursor: 'pointer',
                    fontSize: '0.8rem',
                    fontWeight: '500'
                  }}
                >
                  ▶️ เล่นจากจุดเริ่ม
                </button>
                
                <button
                  type="button"
                  onClick={playTrimSelection}
                  style={{
                    padding: '0.4rem 0.8rem',
                    border: '1px solid #10b981',
                    borderRadius: '6px',
                    background: 'white',
                    color: '#10b981',
                    cursor: 'pointer',
                    fontSize: '0.8rem',
                    fontWeight: '500'
                  }}
                >
                  ▶️ เล่นช่วงที่ตัด
                </button>
              </div>

              {/* Timeline Slider */}
              <div
                ref={timelineRef}
                onClick={handleTimelineClick}
                style={{
                  position: 'relative',
                  height: '50px',
                  background: '#e2e8f0',
                  borderRadius: '8px',
                  cursor: 'pointer',
                  marginBottom: '0.5rem'
                }}
              >
                {/* Progress Bar */}
                <div style={{
                  position: 'absolute',
                  top: '0',
                  left: '0',
                  height: '100%',
                  background: 'linear-gradient(90deg, #3b82f6, #8b5cf6)',
                  borderRadius: '8px',
                  width: `${(currentTime / videoDuration) * 100}%`,
                  transition: isDragging ? 'none' : 'width 0.1s ease',
                  opacity: 0.7
                }} />
                
                {/* Trim Selection Area */}
                <div style={{
                  position: 'absolute',
                  top: '10px',
                  left: `${trimStartPercent}%`,
                  width: `${trimEndPercent - trimStartPercent}%`,
                  height: '30px',
                  background: 'rgba(139, 92, 246, 0.3)',
                  border: '2px solid #8b5cf6',
                  borderRadius: '4px'
                }} />
                
                {/* Start Handle */}
                <div
                  ref={startHandleRef}
                  onMouseDown={(e) => handleMouseDown(e, 'start')}
                  style={{
                    position: 'absolute',
                    top: '5px',
                    left: `${trimStartPercent}%`,
                    width: '15px',
                    height: '40px',
                    background: '#ef4444',
                    borderRadius: '7px',
                    cursor: 'ew-resize',
                    transform: 'translateX(-50%)',
                    zIndex: 10,
                    boxShadow: '0 2px 8px rgba(0,0,0,0.3)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    color: 'white',
                    fontSize: '0.7rem',
                    fontWeight: 'bold',
                    userSelect: 'none'
                  }}
                >
                  ◀
                </div>
                
                {/* End Handle */}
                <div
                  ref={endHandleRef}
                  onMouseDown={(e) => handleMouseDown(e, 'end')}
                  style={{
                    position: 'absolute',
                    top: '5px',
                    left: `${trimEndPercent}%`,
                    width: '15px',
                    height: '40px',
                    background: '#10b981',
                    borderRadius: '7px',
                    cursor: 'ew-resize',
                    transform: 'translateX(-50%)',
                    zIndex: 10,
                    boxShadow: '0 2px 8px rgba(0,0,0,0.3)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    color: 'white',
                    fontSize: '0.7rem',
                    fontWeight: 'bold',
                    userSelect: 'none'
                  }}
                >
                  ▶
                </div>
                
                {/* Current Time Indicator */}
                <div
                  style={{
                    position: 'absolute',
                    top: '-2px',
                    left: `${(currentTime / videoDuration) * 100}%`,
                    width: '3px',
                    height: '54px',
                    background: '#f59e0b',
                    transform: 'translateX(-50%)',
                    zIndex: 5,
                    boxShadow: '0 2px 4px rgba(0,0,0,0.3)'
                  }}
                />
              </div>
              
              {/* Time Display */}
              <div style={{
                display: 'flex',
                justifyContent: 'space-between',
                fontSize: '0.8rem',
                color: '#64748b',
                marginBottom: '0.5rem'
              }}>
                <span style={{ color: '#ef4444', fontWeight: '600' }}>
                  🔴 เริ่ม: {startTime}
                </span>
                <span style={{ color: '#f59e0b', fontWeight: '600' }}>
                  ⏱️ ปัจจุบัน: {secondsToTimeString(currentTime)}
                </span>
                <span style={{ color: '#10b981', fontWeight: '600' }}>
                  🟢 สิ้นสุด: {endTime}
                </span>
              </div>
              
              {/* Duration Info */}
              <div style={{
                textAlign: 'center',
                fontSize: '0.75rem',
                color: '#8b5cf6',
                fontWeight: '600',
                marginBottom: '0.75rem'
              }}>
                ⏱️ ความยาวที่เลือก: {secondsToTimeString(timeStringToSeconds(endTime) - timeStringToSeconds(startTime))} / {secondsToTimeString(videoDuration)}
              </div>

              {/* Quick Trim Buttons */}
              <div style={{ marginBottom: '0.75rem' }}>
                <p style={{ fontSize: '0.8rem', color: '#64748b', marginBottom: '0.5rem' }}>
                  ⚡ ตัดเร็ว:
                </p>
                <div style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(100px, 1fr))',
                  gap: '0.4rem'
                }}>
                  {quickTrimButtons.map((button, index) => (
                    <button
                      key={index}
                      type="button"
                      onClick={button.action}
                      style={{
                        padding: '0.4rem 0.6rem',
                        border: '1px solid #8b5cf6',
                        borderRadius: '6px',
                        fontSize: '0.75rem',
                        background: 'white',
                        color: '#8b5cf6',
                        cursor: 'pointer',
                        transition: 'all 0.2s ease',
                        fontWeight: '500'
                      }}
                      onMouseEnter={(e) => {
                        e.currentTarget.style.background = '#8b5cf6';
                        e.currentTarget.style.color = 'white';
                      }}
                      onMouseLeave={(e) => {
                        e.currentTarget.style.background = 'white';
                        e.currentTarget.style.color = '#8b5cf6';
                      }}
                    >
                      {button.label}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* Manual Time Input */}
          <div style={{
            display: 'grid',
            gridTemplateColumns: '1fr 1fr',
            gap: '1rem',
            marginBottom: '0.5rem'
          }}>
            <div>
              <label style={labelStyle}>🔴 เวลาเริ่มต้น (HH:MM:SS)</label>
              <input
                type="text"
                value={startTime}
                onChange={(e) => setStartTime(e.target.value)}
                placeholder="00:00:00"
                pattern="[0-9]{2}:[0-9]{2}:[0-9]{2}"
                style={{
                  ...inputStyle,
                  background: 'white',
                  border: '2px solid #ef4444'
                }}
              />
            </div>
            <div>
              <label style={labelStyle}>🟢 เวลาสิ้นสุด (HH:MM:SS)</label>
              <input
                type="text"
                value={endTime}
                onChange={(e) => setEndTime(e.target.value)}
                placeholder="00:10:00"
                pattern="[0-9]{2}:[0-9]{2}:[0-9]{2}"
                style={{
                  ...inputStyle,
                  background: 'white',
                  border: '2px solid #10b981'
                }}
              />
            </div>
          </div>

          {/* Instructions */}
          <div style={{
            fontSize: '0.8rem',
            color: colors.muted,
            background: 'rgba(139, 92, 246, 0.1)',
            padding: '0.75rem',
            borderRadius: '6px'
          }}>
            <strong>💡 วิธีใช้:</strong><br/>
            • ลากจุดแดง (เริ่ม) และจุดเขียว (สิ้นสุด) บน timeline<br/>
            • คลิกที่ timeline เพื่อเลื่อนวิดีโอ<br/>
            • ใช้ปุ่ม "เล่นช่วงที่ตัด" เพื่อดูตัวอย่าง<br/>
            • ใช้ปุ่มตัดเร็วสำหรับช่วงเวลาที่ใช้บ่อย
          </div>
        </div>
      )}
    </div>
  );
};

export default VideoTrimmer;
