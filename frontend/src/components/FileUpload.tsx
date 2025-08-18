import { forwardRef, useState, useRef, useEffect } from 'react'
import { VideoInfoDisplay } from './VideoInfoDisplay'

interface FileUploadProps {
  onFileUpload: (file: File) => void
  onUrlInput: (url: string) => void
  onVideoInfoChange?: (duration: number, size: number) => void
  isProcessing?: boolean
  onUrlProcessingStart?: (jobId: string, url: string) => void
}

export const FileUpload = forwardRef<HTMLInputElement, FileUploadProps>(
  ({ onFileUpload, onUrlInput, onVideoInfoChange, isProcessing, onUrlProcessingStart }, ref) => {
    const [videoUrl, setVideoUrl] = useState('');
    const [videoInfo, setVideoInfo] = useState<{
      duration: number;
      size: number;
      name: string;
    } | null>(null);
    const [isLongVideo, setIsLongVideo] = useState(false);
    const [isUrlProcessing, setIsUrlProcessing] = useState(false);
    const [urlProcessingStatus, setUrlProcessingStatus] = useState<string>('');
    const videoRef = useRef<HTMLVideoElement>(null);

    const handleFileUpload = (file: File) => {
      if (file && file.type.startsWith('video/')) {
        const isLong = file.size > 100 * 1024 * 1024; // 100MB
        setIsLongVideo(isLong);
        
        // สร้าง URL สำหรับวิดีโอ
        const url = URL.createObjectURL(file);
        setVideoInfo({
          duration: 0,
          size: file.size,
          name: file.name
        });
        
        // อัปโหลดไฟล์
        onFileUpload(file);
        
        // อัปเดตข้อมูลวิดีโอเมื่อโหลดเสร็จ
        if (videoRef.current) {
          videoRef.current.src = url;
        }
      }
    };

    const handleUrlProcessing = async (url: string) => {
      if (!url.trim()) return;
      
      // ตรวจสอบรูปแบบ URL ก่อน
      const urlPattern = /^https?:\/\/.+/i;
      if (!urlPattern.test(url.trim())) {
        setUrlProcessingStatus('❌ กรุณาใส่ URL ที่ถูกต้อง (ต้องขึ้นต้นด้วย http:// หรือ https://)');
        return;
      }
      
      setIsUrlProcessing(true);
      setUrlProcessingStatus('กำลังประมวลผล URL...');
      
      try {
        const formData = new FormData();
        formData.append('url', url.trim());
        formData.append('source_language', 'auto');
        formData.append('target_language', 'lo');
        formData.append('translation_backend', 'offline');
        formData.append('processing_mode', 'enhanced_offline');
        formData.append('tts_engine', 'edge_tts');
        formData.append('voice_type', 'female');
        formData.append('lao_voice', 'lo-LA-KeomanyNeural');
        
        const response = await fetch('/api/process-url', {
          method: 'POST',
          body: formData
        });
        
        if (response.ok) {
          const result = await response.json();
          setUrlProcessingStatus('✅ เริ่มต้นการแปลวิดีโอแล้ว...');
          
          // เรียก callback สำหรับการเริ่มต้นการประมวลผล URL
          if (onUrlProcessingStart && result.job_id) {
            onUrlProcessingStart(result.job_id, url);
          }
          
          // อัปเดตข้อมูลวิดีโอจาก URL
          if (result.input_info) {
            setVideoInfo({
              duration: result.input_info.duration || 0,
              size: result.input_info.file_size || 0,
              name: `Video from ${new URL(url).hostname}`
            });
            
            if (onVideoInfoChange) {
              onVideoInfoChange(result.input_info.duration || 0, result.input_info.file_size || 0);
            }
          }
          
          // เรียก callback สำหรับ URL input
          onUrlInput(url);
          
        } else {
          const errorData = await response.json();
          let errorMessage = errorData.error || 'ไม่สามารถประมวลผล URL ได้';
          
          // แปลง error message ให้เข้าใจง่ายขึ้น
          if (errorMessage.includes('Cannot parse data')) {
            errorMessage = '❌ ไม่สามารถเข้าถึงวิดีโอนี้ได้ (อาจเป็นวิดีโอส่วนตัวหรือลบแล้ว)';
          } else if (errorMessage.includes('Failed to retrieve file url')) {
            errorMessage = '❌ ไม่สามารถเข้าถึงไฟล์ Google Drive ได้ (ตรวจสอบสิทธิ์การเข้าถึง)';
          } else if (errorMessage.includes('404')) {
            errorMessage = '❌ ไม่พบไฟล์ที่ URL นี้';
          } else if (errorMessage.includes('403')) {
            errorMessage = '❌ ไม่มีสิทธิ์เข้าถึงวิดีโอนี้';
          }
          
          setUrlProcessingStatus(errorMessage);
        }
        
      } catch (error) {
        console.error('Error processing URL:', error);
        let errorMessage = 'เกิดข้อผิดพลาดในการเชื่อมต่อ';
        
        if (error instanceof TypeError && error.message.includes('fetch')) {
          errorMessage = '❌ ไม่สามารถเชื่อมต่อกับเซิร์ฟเวอร์ได้ (ตรวจสอบการเชื่อมต่ออินเทอร์เน็ต)';
        } else if (error instanceof Error) {
          errorMessage = `❌ เกิดข้อผิดพลาด: ${error.message}`;
        }
        
        setUrlProcessingStatus(errorMessage);
      } finally {
        setIsUrlProcessing(false);
        
        // Auto clear error status after 10 seconds
        setTimeout(() => {
          setUrlProcessingStatus('');
        }, 10000);
      }
    };

    const handleVideoLoad = () => {
      if (videoRef.current && videoInfo) {
        const duration = videoRef.current.duration;
        const newVideoInfo = { ...videoInfo, duration };
        setVideoInfo(newVideoInfo);
        
        if (onVideoInfoChange) {
          onVideoInfoChange(duration, newVideoInfo.size);
        }
      }
    };

    return (
      <div style={{ maxWidth: '800px', margin: '0 auto', padding: '0 1rem' }}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
          {/* URL Input */}
          <div>
            <label style={{ 
              display: 'block', 
              fontSize: '0.875rem', 
              fontWeight: '500', 
              color: '#374151', 
              marginBottom: '0.5rem' 
            }}>
              🎥 ลิงก์วิดีโอ YouTube, Facebook, หรือ URL อื่นๆ
            </label>
            <div style={{ position: 'relative' }}>
              <input
                type="text"
                placeholder="https://youtube.com/watch?v=... หรือ https://youtu.be/... หรือ https://example.com/video.mp4"
                style={{
                  width: '100%',
                  padding: '0.75rem',
                  paddingRight: '3rem',
                  border: '1px solid #d1d5db',
                  borderRadius: '0.5rem',
                  fontSize: '0.875rem',
                  outline: 'none',
                  transition: 'border-color 0.2s ease',
                  maxWidth: '100%',
                  boxSizing: 'border-box'
                }}
                value={videoUrl}
                onChange={(e) => {
                  const url = e.target.value.trim();
                  setVideoUrl(url);
                }}
                onKeyPress={(e) => {
                  if (e.key === 'Enter' && videoUrl.trim()) {
                    handleUrlProcessing(videoUrl.trim());
                  }
                }}
                disabled={isProcessing || isUrlProcessing}
                onFocus={(e) => e.target.style.borderColor = '#3b82f6'}
                onBlur={(e) => e.target.style.borderColor = '#d1d5db'}
              />
              {videoUrl && (
                <button
                  type="button"
                  onClick={() => {
                    setVideoUrl('');
                    setVideoInfo(null);
                    setUrlProcessingStatus('');
                  }}
                  style={{
                    position: 'absolute',
                    right: '0.5rem',
                    top: '50%',
                    transform: 'translateY(-50%)',
                    background: 'none',
                    border: 'none',
                    color: '#6b7280',
                    cursor: 'pointer',
                    fontSize: '1.25rem',
                    padding: '0.25rem'
                  }}
                  title="Clear URL"
                  disabled={isUrlProcessing}
                >
                  ×
                </button>
              )}
            </div>
            
            {/* URL Processing Button */}
            {videoUrl.trim() && (
              <button
                type="button"
                onClick={() => handleUrlProcessing(videoUrl.trim())}
                disabled={isProcessing || isUrlProcessing}
                className="url-processing-button"
                style={{
                  opacity: (isProcessing || isUrlProcessing) ? 0.6 : 1,
                  cursor: (isProcessing || isUrlProcessing) ? 'not-allowed' : 'pointer'
                }}
              >
                {isUrlProcessing ? '⏳ กำลังประมวลผล...' : '🎬 เริ่มแปลวิดีโอจาก URL'}
              </button>
            )}
            
            {/* Debug Info - แสดงสถานะปัจจุบัน */}
            {process.env.NODE_ENV === 'development' && (
              <div style={{ 
                fontSize: '0.7rem', 
                color: '#6b7280', 
                padding: '0.5rem', 
                background: '#f3f4f6', 
                borderRadius: '4px', 
                marginTop: '0.5rem' 
              }}>
                Debug: isProcessing={String(isProcessing)}, isUrlProcessing={String(isUrlProcessing)}, videoUrl="{videoUrl}"
              </div>
            )}
            
            {/* URL Processing Status */}
            {urlProcessingStatus && (
              <div className="url-processing-status">
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', justifyContent: 'space-between' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    {isUrlProcessing ? (
                      <div className="url-processing-spinner" />
                    ) : (
                      <span>📊</span>
                    )}
                    {urlProcessingStatus}
                  </div>
                  
                  {/* Reset Button for errors */}
                  {urlProcessingStatus.includes('❌') && !isUrlProcessing && (
                    <button
                      type="button"
                      onClick={() => {
                        setUrlProcessingStatus('');
                        setIsUrlProcessing(false);
                      }}
                      style={{
                        background: '#ef4444',
                        color: 'white',
                        border: 'none',
                        borderRadius: '4px',
                        padding: '0.25rem 0.5rem',
                        fontSize: '0.75rem',
                        cursor: 'pointer'
                      }}
                    >
                      ลองใหม่
                    </button>
                  )}
                </div>
              </div>
            )}
            
            <div style={{ fontSize: '0.75rem', color: '#6b7280', marginTop: '0.25rem', lineHeight: '1.4' }}>
              <div style={{ marginBottom: '0.25rem' }}>
                ✅ <strong>YouTube:</strong> youtube.com/watch?v=..., youtu.be/..., shorts, live
              </div>
              <div style={{ marginBottom: '0.25rem' }}>
                ✅ <strong>Facebook:</strong> facebook.com/.../videos/..., fb.com/watch
              </div>
              <div style={{ marginBottom: '0.25rem' }}>
                ✅ <strong>Google Drive:</strong> drive.google.com/file/... (ต้องตั้งค่าสิทธิ์ "Anyone with link")
              </div>
              <div style={{ marginBottom: '0.25rem' }}>
                ✅ <strong>Direct Video:</strong> .mp4, .avi, .mov, .mkv, .webm
              </div>
              <div style={{ fontSize: '0.7rem', color: '#9ca3af', marginTop: '0.5rem', fontStyle: 'italic' }}>
                💡 <strong>คำแนะนำ:</strong> YouTube URLs ทำงานได้ดีที่สุด, Facebook URLs อาจมีข้อจำกัด
              </div>
            </div>
          </div>

          {/* File Upload */}
          <div>
            <label style={{ 
              display: 'block', 
              fontSize: '0.875rem', 
              fontWeight: '500', 
              color: '#374151', 
              marginBottom: '0.5rem' 
            }}>
              อัปโหลดไฟล์วิดีโอ
            </label>
            <div style={{
              border: '2px dashed #cbd5e1',
              borderRadius: '0.75rem',
              padding: '2rem',
              textAlign: 'center',
              transition: 'border-color 0.2s ease',
              cursor: 'pointer',
              maxWidth: '100%',
              boxSizing: 'border-box'
            }}
            onMouseEnter={(e) => e.currentTarget.style.borderColor = '#60a5fa'}
            onMouseLeave={(e) => e.currentTarget.style.borderColor = '#cbd5e1'}
            onClick={() => ref && 'current' in ref && ref.current?.click()}
            >
              <input
                ref={ref}
                type="file"
                accept="video/*"
                style={{ display: 'none' }}
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) handleFileUpload(file);
                }}
                disabled={isProcessing}
              />
              <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '0.75rem' }}>
                <svg style={{ width: '3rem', height: '3rem', color: '#9ca3af' }} stroke="currentColor" fill="none" viewBox="0 0 48 48">
                  <path d="M28 8H12a4 4 0 00-4 4v20m32-12v8m0 0v8a4 4 0 01-4 4H12a4 4 0 01-4-4v-4m32-4l-3.172-3.172a4 4 0 00-5.656 0L28 28M8 32l9.172-9.172a4 4 0 015.656 0L28 28m0 0l4 4m4-24h8m-4-4v8m-12 4h.02" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" />
                </svg>
                <div style={{ color: '#4b5563', fontSize: '0.875rem' }}>
                  <span style={{ fontWeight: '500', color: '#2563eb', cursor: 'pointer' }}>
                    คลิกเพื่ออัปโหลด
                  </span>
                  {' '}หรือลากไฟล์มาวาง
                </div>
                <p style={{ fontSize: '0.75rem', color: '#6b7280', margin: 0 }}>
                  MP4, AVI, MOV, MKV ขนาดสูงสุด 2GB
                </p>
              </div>
            </div>
          </div>

          {/* Video Information */}
          {videoInfo && (
            <VideoInfoDisplay
              duration={videoInfo.duration}
              size={videoInfo.size}
              name={videoInfo.name}
              isLongVideo={isLongVideo}
            />
          )}
        </div>

        {/* Hidden video element for metadata */}
        <video
          ref={videoRef}
          className="hidden"
          onLoadedMetadata={handleVideoLoad}
          preload="metadata"
        />
      </div>
    )
  }
)
