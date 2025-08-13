import { useState, useRef, useCallback, useEffect } from 'react';

export default function App() {
  const [url, setUrl] = useState('');
  const [target, setTarget] = useState('th');
  const [backend, setBackend] = useState('openai');
  const [apiKey, setApiKey] = useState('');
  const [rememberApiKey, setRememberApiKey] = useState(true);
  const [enableAudioSeparation, setEnableAudioSeparation] = useState(true);
  const [enableDiarization] = useState(false);
  const [forceDirect] = useState(false);
  const [demucsModel] = useState('htdemucs');
  const [musicLevel] = useState('-18');
  const [processingMode, setProcessingMode] = useState('online');
  const [openaiModel] = useState('gpt-4o-mini');
  const [geminiModel] = useState('gemini-pro');
  const [openrouterModel] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [progress, setProgress] = useState(0);
  const [currentStage, setCurrentStage] = useState('รอการเริ่มต้น...');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [jobResult, setJobResult] = useState<any>(null);
  const [showVideoPlayer, setShowVideoPlayer] = useState(false);
  const [isDragging, setIsDragging] = useState(false);

  const fileInputRef = useRef<HTMLInputElement>(null);

  // Load saved settings
  useEffect(() => {
    const savedApiKey = localStorage.getItem('gpt5_api_key');
    if (savedApiKey) {
      setApiKey(savedApiKey);
      setRememberApiKey(true);
    }
  }, []);

  // Handle file selection
  const handleFileSelect = useCallback((file: File) => {
    setSelectedFile(file);
  }, []);

  const handleDragOver = useCallback((e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  }, []);

  const handleDrop = useCallback((e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
    const files = e.dataTransfer.files;
    if (files && files.length > 0) {
      const file = files[0];
      setSelectedFile(file);
      // Clear URL if a file is dropped
      setUrl('');
    }
  }, []);

  // Handle form submission
  const handleSubmit = useCallback(async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!url.trim() && !selectedFile) {
      alert('กรุณาใส่ URL หรือเลือกไฟล์');
      return;
    }

    if (backend !== 'offline' && !apiKey.trim()) {
      alert('กรุณาใส่ API Key');
      return;
    }

    // Save API key if remember is checked
    if (rememberApiKey && apiKey) {
      localStorage.setItem('gpt5_api_key', apiKey);
    } else {
      localStorage.removeItem('gpt5_api_key');
    }

    setIsProcessing(true);
    setProgress(0);
    setCurrentStage('เริ่มต้น');

    try {
      const formData = new FormData();
      if (selectedFile) {
        formData.append('file', selectedFile);
        console.log('Sending file:', selectedFile.name, selectedFile.type, selectedFile.size);
      } else if (url.trim()) {
        formData.append('url', url.trim());
        console.log('Sending URL:', url.trim());
      } else {
        throw new Error('กรุณาใส่ URL หรือเลือกไฟล์');
      }
      
      formData.append('target_language', target);
      formData.append('translation_backend', backend);
      formData.append('backend', backend); // alias for compatibility
      formData.append('api_key', apiKey);
      formData.append('processing_mode', processingMode);
      formData.append('enable_audio_separation', enableAudioSeparation.toString());
      formData.append('demucs_model', demucsModel);
      formData.append('music_level', musicLevel);
      formData.append('diarization', enableDiarization.toString());
      formData.append('force_direct', forceDirect.toString());
      
      if (backend === 'openai') formData.append('openai_model', openaiModel);
      if (backend === 'gemini') formData.append('gemini_model', geminiModel);
      if (backend === 'openrouter') formData.append('openrouter_model', openrouterModel);

      console.log('Sending form data to backend...');
                    const response = await fetch('http://127.0.0.1:8001/submit', {
        method: 'POST',
        body: formData
      });

      if (!response.ok) {
        const errorText = await response.text();
        console.error('Backend error response:', errorText);
        try {
          const errorData = JSON.parse(errorText);
          throw new Error(`Backend Error: ${errorData.error || errorData.detail || 'Unknown error'}`);
        } catch {
          throw new Error(`HTTP ${response.status}: ${response.statusText}\nDetails: ${errorText}`);
        }
      }

      const result = await response.json();
      const jobId = result.job_id;
      
      if (!jobId) {
        throw new Error('No job ID received from server');
      }
      
      console.log('Job submitted successfully:', jobId);
      
      // Use HTTP polling instead of WebSocket for better reliability
      const pollInterval = setInterval(async () => {
        try {
          const statusResponse = await fetch(`http://127.0.0.1:8001/status/${jobId}`);
          
          if (!statusResponse.ok) {
            console.error('Status check failed:', statusResponse.status);
            return;
          }
          
          const statusData = await statusResponse.json();
          console.log('Status update:', statusData);
          
          // Map Backend stages to progress percentage and Thai display text
          const stageMap = {
            'start': { progress: 10, text: 'เริ่มต้นการประมวลผล' },
            'prepare': { progress: 15, text: 'เตรียมไฟล์อินพุต' },
            'validate': { progress: 20, text: 'ตรวจสอบไฟล์' },
            'audio_extract': { progress: 25, text: 'แยกเสียงออกจากวิดีโอ' },
            'separation': { progress: 30, text: 'แยกเสียงพูดจากเพลงพื้นหลัง' },
            'diarization': { progress: 35, text: 'วิเคราะห์ผู้พูดและเสียง' },
            'asr': { progress: 45, text: 'รู้จำเสียงพูดและตรวจจับภาษา' },
            'rebalance': { progress: 55, text: 'ปรับสมดุลส่วนย่อย' },
            'translation': { progress: 65, text: 'แปลภาษา' },
            'mode': { progress: 50, text: 'เลือกโหมดการแปล' },
            'tts_edge_start': { progress: 75, text: 'เริ่มสังเคราะห์เสียงพากย์' },
            'tts': { progress: 80, text: 'สังเคราะห์เสียงพากย์' },
            'mux': { progress: 90, text: 'รวมเสียงกับวิดีโอ' },
            'done': { progress: 100, text: 'เสร็จสิ้น' },
            'completed': { progress: 100, text: 'เสร็จสิ้น' },
            'failed': { progress: 0, text: 'เกิดข้อผิดพลาด' },
            'error': { progress: 0, text: 'เกิดข้อผิดพลาด' }
          };
          
          const stage = statusData.status || statusData.stage || 'unknown';
          const stageInfo = (stageMap as any)[stage] || { 
            progress: statusData.progress || 0, 
            text: statusData.detail || stage || 'กำลังประมวลผล...' 
          };
          
          // Update progress
          setProgress(stageInfo.progress);
          setCurrentStage(stageInfo.text);
          
          // Check for completion or error
          if (stage === 'completed' || stage === 'done') {
            setIsProcessing(false);
            setProgress(100);
            setCurrentStage('เสร็จสิ้น - พร้อมดาวน์โหลด');
            
            const resultData = { 
              ...statusData, 
              job_id: jobId,
              result: statusData.output_path || statusData.result
            };
            setJobResult(resultData);
            setShowVideoPlayer(true);
            
            if (statusData.output_path) {
              setCurrentStage(`เสร็จสิ้น - ไฟล์: ${statusData.output_path}`);
            }
            
            clearInterval(pollInterval);
            
          } else if (stage === 'failed' || stage === 'error') {
            setIsProcessing(false);
            const errorMsg = statusData.error || statusData.detail || 'เกิดข้อผิดพลาดไม่ทราบสาเหตุ';
            setCurrentStage(`เกิดข้อผิดพลาด: ${errorMsg}`);
            clearInterval(pollInterval);
          }
          
        } catch (error) {
          console.error('Status polling error:', error);
          // Don't stop polling on single error, might be temporary
        }
      }, 2000); // Poll every 2 seconds
      
      // Clean up polling after 10 minutes max
      setTimeout(() => {
        clearInterval(pollInterval);
        if (isProcessing) {
          setIsProcessing(false);
          setCurrentStage('หมดเวลา - กรุณาลองใหม่อีกครั้ง');
        }
      }, 600000);

    } catch (error) {
      setIsProcessing(false);
      setProgress(0);
      setCurrentStage(`เกิดข้อผิดพลาด: ${error}`);
      console.error('Submit error:', error);
      alert(`เกิดข้อผิดพลาด: ${error}`);
    }
  }, [url, selectedFile, backend, apiKey, target, processingMode, enableAudioSeparation, demucsModel, musicLevel, enableDiarization, forceDirect, openaiModel, geminiModel, openrouterModel, rememberApiKey]);

  return (
    <>
      <style>{`
        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.5; }
        }
      `}</style>
      <div style={{
        fontFamily: 'Inter, "Noto Sans Thai", system-ui, sans-serif',
        background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
        minHeight: '100vh',
      color: '#334155',
      lineHeight: '1.6'
    }}>
      <div style={{
        maxWidth: '1200px',
        margin: '0 auto',
        padding: '2rem'
      }}>
        {/* Header */}
        <div style={{
          textAlign: 'center',
          marginBottom: '3rem',
          color: 'white'
        }}>
          <h1 style={{
            fontSize: '3rem',
            fontWeight: '700',
            marginBottom: '1rem',
            background: 'linear-gradient(45deg, #fff, #e0e7ff)',
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent',
            backgroundClip: 'text'
          }}>
            🎬 GPT5 Video Translate
          </h1>
          <p style={{
            fontSize: '1.2rem',
            opacity: '0.9',
            maxWidth: '600px',
            margin: '0 auto'
          }}>
            ระบบแปลวิดีโอและสร้างเสียงพากย์อัตโนมัติด้วย AI ใช้งานง่าย ได้ผลลัพธ์คุณภาพสูง
          </p>
        </div>

        {/* Main Grid - Copy from Backend */}
        <div style={{
          display: 'grid',
          gridTemplateColumns: '1fr 1fr',
          gap: '2rem',
          marginBottom: '2rem'
        }}>
          {/* Input Form Card */}
          <div style={{
            background: 'rgba(255, 255, 255, 0.95)',
            backdropFilter: 'blur(20px)',
            borderRadius: '20px',
            padding: '2rem',
            boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.25)',
            border: '1px solid rgba(255, 255, 255, 0.2)',
            transition: 'all 0.3s ease'
          }}>
            <h3 style={{
              fontSize: '1.5rem',
              fontWeight: '600',
              marginBottom: '1.5rem',
              color: '#1e293b',
              display: 'flex',
              alignItems: 'center',
              gap: '0.5rem'
            }}>
              📁 อัปโหลดวิดีโอ
            </h3>
            
            <form onSubmit={handleSubmit}>
              {/* URL Input */}
              <div style={{ marginBottom: '1.5rem' }}>
                <label style={{
                  display: 'block',
                  fontWeight: '500',
                  marginBottom: '0.5rem',
                  color: '#1e293b',
                  fontSize: '0.9rem'
                }}>
                  🔗 ลิงก์วิดีโอ (YouTube หรือลิงก์โดยตรง)
                </label>
                <input 
                  type="text"
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                  placeholder="https://youtube.com/watch?v=..."
                  style={{
                    width: '100%',
                    padding: '0.75rem 1rem',
                    border: '2px solid #e2e8f0',
                    borderRadius: '12px',
                    fontSize: '1rem',
                    transition: 'all 0.3s ease',
                    background: 'white'
                  }}
                />
              </div>

              {/* File Upload */}
              <div style={{ marginBottom: '1.5rem' }}>
                <label style={{
                  display: 'block',
                  fontWeight: '500',
                  marginBottom: '0.5rem',
                  color: '#1e293b',
                  fontSize: '0.9rem'
                }}>
                  📁 หรืออัปโหลดไฟล์วิดีโอ
                </label>
                <div 
                  onClick={() => fileInputRef.current?.click()}
                  onDragOver={handleDragOver}
                  onDragLeave={handleDragLeave}
                  onDrop={handleDrop}
                  style={{
                    border: isDragging ? '2px solid #10b981' : '2px dashed #cbd5e1',
                    borderRadius: '12px',
                    padding: '2rem',
                    textAlign: 'center',
                    cursor: 'pointer',
                    transition: 'all 0.3s ease',
                    background: isDragging ? 'rgba(16, 185, 129, 0.08)' : 'rgba(59, 130, 246, 0.05)'
                  }}
                >
                  <input 
                    ref={fileInputRef}
                    type="file" 
                    accept="video/*,audio/*" 
                    style={{ display: 'none' }}
                    onChange={(e) => e.target.files?.[0] && handleFileSelect(e.target.files[0])}
                  />
                  <div style={{ fontSize: '3rem', color: '#3b82f6', marginBottom: '1rem' }}>☁️</div>
                  <div>
                    <strong>{selectedFile ? `ไฟล์ที่เลือก: ${selectedFile.name}` : 'ลากไฟล์มาวาง หรือคลิกเพื่อเลือกไฟล์'}</strong><br/>
                    <small>รองรับ MP4, MOV, MKV, AVI และอื่นๆ</small>
                  </div>
                </div>
              </div>

              {/* Settings Row */}
              <div style={{
                display: 'grid',
                gridTemplateColumns: '1fr 1fr',
                gap: '1rem',
                marginBottom: '1.5rem'
              }}>
                <div>
                  <label style={{
                    display: 'block',
                    fontWeight: '500',
                    marginBottom: '0.5rem',
                    color: '#1e293b',
                    fontSize: '0.9rem'
                  }}>
                    🌍 ภาษาเป้าหมาย
                  </label>
                  <select 
                    value={target}
                    onChange={(e) => setTarget(e.target.value)}
                    style={{
                      width: '100%',
                      padding: '0.75rem 1rem',
                      border: '2px solid #e2e8f0',
                      borderRadius: '12px',
                      fontSize: '1rem',
                      transition: 'all 0.3s ease',
                      background: 'white'
                    }}
                  >
                    <option value="th">🇹🇭 ไทย (Thai)</option>
                    <option value="lo">🇱🇦 ลาว (Lao)</option>
                    <option value="en">🇺🇸 อังกฤษ (English)</option>
                    <option value="zh">🇨🇳 จีน (Chinese)</option>
                    <option value="ja">🇯🇵 ญี่ปุ่น (Japanese)</option>
                    <option value="es">🇪🇸 สเปน (Spanish)</option>
                    <option value="fr">🇫🇷 ฝรั่งเศส (French)</option>
                    <option value="de">🇩🇪 เยอรมัน (German)</option>
                    <option value="ko">🇰🇷 เกาหลี (Korean)</option>
                  </select>
                </div>

                <div>
                  <label style={{
                    display: 'block',
                    fontWeight: '500',
                    marginBottom: '0.5rem',
                    color: '#1e293b',
                    fontSize: '0.9rem'
                  }}>
                    🔑 API Key
                  </label>
                  <input 
                    type="password"
                    value={apiKey}
                    onChange={(e) => setApiKey(e.target.value)}
                    placeholder="sk-..."
                    style={{
                      width: '100%',
                      padding: '0.75rem 1rem',
                      border: '2px solid #e2e8f0',
                      borderRadius: '12px',
                      fontSize: '1rem',
                      transition: 'all 0.3s ease',
                      background: 'white'
                    }}
                  />
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginTop: '0.5rem' }}>
                    <input 
                      type="checkbox" 
                      checked={rememberApiKey}
                      onChange={(e) => setRememberApiKey(e.target.checked)}
                      style={{ width: '1.2rem', height: '1.2rem', accentColor: '#3b82f6' }}
                    />
                    <label style={{ fontSize: '0.9rem' }}>จำ API Key ไว้ใน Browser</label>
                  </div>
                </div>
              </div>

              {/* Backend Settings */}
              <div style={{
                display: 'grid',
                gridTemplateColumns: '1fr 1fr',
                gap: '1rem',
                marginBottom: '1.5rem'
              }}>
                <div>
                  <label style={{
                    display: 'block',
                    fontWeight: '500',
                    marginBottom: '0.5rem',
                    color: '#1e293b',
                    fontSize: '0.9rem'
                  }}>
                    ⚙️ โหมดการทำงาน
                  </label>
                  <select 
                    value={processingMode}
                    onChange={(e) => setProcessingMode(e.target.value)}
                    style={{
                      width: '100%',
                      padding: '0.75rem 1rem',
                      border: '2px solid #e2e8f0',
                      borderRadius: '12px',
                      fontSize: '1rem',
                      transition: 'all 0.3s ease',
                      background: 'white'
                    }}
                  >
                    <option value="offline">ออฟไลน์ (Offline)</option>
                    <option value="online">ออนไลน์ (Online)</option>
                  </select>
                </div>

                <div>
                  <label style={{
                    display: 'block',
                    fontWeight: '500',
                    marginBottom: '0.5rem',
                    color: '#1e293b',
                    fontSize: '0.9rem'
                  }}>
                    🤖 Backend การแปล
                  </label>
                  <select 
                    value={backend}
                    onChange={(e) => setBackend(e.target.value)}
                    style={{
                      width: '100%',
                      padding: '0.75rem 1rem',
                      border: '2px solid #e2e8f0',
                      borderRadius: '12px',
                      fontSize: '1rem',
                      transition: 'all 0.3s ease',
                      background: 'white'
                    }}
                  >
                    <option value="openai">OpenAI</option>
                    <option value="gemini">Gemini</option>
                    <option value="openrouter">OpenRouter</option>
                    <option value="offline">Offline (NLLB-200)</option>
                  </select>
                </div>
              </div>

              {/* Audio Separation */}
              <div style={{ marginBottom: '1.5rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
                  <input 
                    type="checkbox" 
                    checked={enableAudioSeparation}
                    onChange={(e) => setEnableAudioSeparation(e.target.checked)}
                    style={{ width: '1.2rem', height: '1.2rem', accentColor: '#3b82f6' }}
                  />
                  <label style={{ fontWeight: '500' }}>
                    🎵 แยกเสียงพูดจากเพลง (เก็บเพลงเดิม)
                  </label>
                </div>
                <small style={{ color: '#64748b', marginLeft: '1.5rem' }}>
                  ใช้ Demucs v4 แยกเสียงพูดออกจากเพลงพื้นหลัง เพื่อการแปลที่แม่นยำและเก็บเพลงเดิมไว้
                </small>
              </div>

              {/* Submit Button */}
              <button 
                type="submit"
                disabled={isProcessing}
                style={{
                  width: '100%',
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '0.5rem',
                  padding: '0.75rem 1.5rem',
                  border: 'none',
                  borderRadius: '12px',
                  fontSize: '1rem',
                  fontWeight: '500',
                  cursor: isProcessing ? 'not-allowed' : 'pointer',
                  transition: 'all 0.3s ease',
                  textDecoration: 'none',
                  justifyContent: 'center',
                  background: 'linear-gradient(135deg, #3b82f6, #8b5cf6)',
                  color: 'white',
                  boxShadow: '0 10px 25px -5px rgba(0, 0, 0, 0.1)',
                  opacity: isProcessing ? 0.6 : 1
                }}
              >
                {isProcessing ? (
                  <>
                    <span style={{
                      display: 'inline-block',
                      animation: 'spin 2s linear infinite',
                      marginRight: '0.5rem'
                    }}>⏳</span>
                    กำลังประมวลผล... ({Math.round(progress)}%)
                  </>
                ) : (
                  <>
                    🚀 เริ่มแปลเลย!
                  </>
                )}
              </button>
            </form>
          </div>

          {/* Status Panel Card */}
          <div style={{
            background: 'rgba(255, 255, 255, 0.95)',
            backdropFilter: 'blur(20px)',
            borderRadius: '20px',
            padding: '2rem',
            boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.25)',
            border: '1px solid rgba(255, 255, 255, 0.2)',
            transition: 'all 0.3s ease'
          }}>
            <h3 style={{
              fontSize: '1.5rem',
              fontWeight: '600',
              marginBottom: '1.5rem',
              color: '#1e293b',
              display: 'flex',
              alignItems: 'center',
              gap: '0.5rem'
            }}>
              📊 สถานะการประมวลผล
            </h3>
            
            {/* Progress Bar */}
            <div style={{ marginBottom: '1rem' }}>
              <div style={{
                width: '100%',
                height: '8px',
                background: '#e2e8f0',
                borderRadius: '4px',
                overflow: 'hidden',
                marginBottom: '0.5rem'
              }}>
                <div style={{
                  height: '100%',
                  background: 'linear-gradient(90deg, #3b82f6, #8b5cf6)',
                  borderRadius: '4px',
                  transition: 'width 0.5s ease',
                  width: `${progress}%`
                }} />
              </div>
              <div style={{
                fontSize: '0.9rem',
                color: '#64748b',
                textAlign: 'center',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center'
              }}>
                <span>{currentStage}</span>
                <span style={{ fontWeight: 'bold', color: '#3b82f6' }}>
                  {Math.round(progress)}%
                </span>
              </div>
            </div>

            {/* Status Display */}
            <div style={{
              background: '#1e293b',
              color: '#e2e8f0',
              padding: '1rem',
              borderRadius: '12px',
              fontFamily: 'Monaco, Menlo, monospace',
              fontSize: '0.9rem',
              minHeight: '120px',
              whiteSpace: 'pre-wrap',
              overflowY: 'auto',
              marginBottom: '1rem'
            }}>
              {isProcessing ? 'กำลังประมวลผล...' : 'พร้อมเริ่มการทำงาน'}
            </div>
            
            {/* TTS Logs Display */}
            {isProcessing && (
              <div style={{
                background: '#0f172a',
                color: '#94a3b8',
                padding: '1rem',
                borderRadius: '12px',
                fontFamily: 'Monaco, Menlo, monospace',
                fontSize: '0.8rem',
                maxHeight: '200px',
                overflowY: 'auto',
                marginBottom: '1rem'
              }}>
                <div style={{ color: '#60a5fa', marginBottom: '0.5rem', fontWeight: '600' }}>
                  📝 TTS Logs:
                </div>
                {jobResult?.logs ? jobResult.logs.map((msg: any, index: number) => {
                  try {
                    const data = typeof msg === 'string' ? JSON.parse(msg || '{}') : msg;
                    if (data.detail && (data.detail.includes('TTS') || data.detail.includes('tts'))) {
                      return (
                        <div key={index} style={{ marginBottom: '0.25rem', color: '#10b981' }}>
                          {data.detail}
                        </div>
                      );
                    }
                    return null;
                  } catch {
                    return null;
                  }
                }) : <div style={{ color: '#64748b' }}>ไม่มี logs</div>}
              </div>
            )}
                         </div>
             </div>

             {/* Video Player Section - Show when job is complete */}
             {showVideoPlayer && jobResult && (
               <div style={{
                 background: 'rgba(255, 255, 255, 0.95)',
                 backdropFilter: 'blur(20px)',
                 borderRadius: '20px',
                 padding: '2rem',
                 boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.25)',
                 border: '1px solid rgba(255, 255, 255, 0.2)',
                 transition: 'all 0.3s ease',
                 marginBottom: '2rem'
               }}>
                 <h3 style={{
                   fontSize: '1.5rem',
                   fontWeight: '600',
                   marginBottom: '1.5rem',
                   color: '#1e293b',
                   display: 'flex',
                   alignItems: 'center',
                   gap: '0.5rem'
                 }}>
                   🎬 วิดีโอที่แปลเสร็จแล้ว
                 </h3>
                 
                 {/* Video Player */}
                 <div style={{ marginBottom: '1rem' }}>
                   <video 
                     controls 
                     style={{
                       width: '100%',
                       maxHeight: '400px',
                       borderRadius: '12px',
                       backgroundColor: '#000'
                     }}
                   >
                     <source src={`http://127.0.0.1:8001/download/${jobResult.job_id}`} type="video/mp4" />
                     เบราว์เซอร์ของคุณไม่รองรับการแสดงวิดีโอ
                   </video>
                 </div>

                 {/* Download Buttons */}
                 <div style={{
                   display: 'grid',
                   gridTemplateColumns: '1fr 1fr',
                   gap: '1rem'
                 }}>
                   <a 
                     href={`http://127.0.0.1:8001/download/${jobResult.job_id}`}
                     download
                     style={{
                       display: 'inline-flex',
                       alignItems: 'center',
                       gap: '0.5rem',
                       padding: '0.75rem 1.5rem',
                       border: 'none',
                       borderRadius: '12px',
                       fontSize: '1rem',
                       fontWeight: '500',
                       cursor: 'pointer',
                       transition: 'all 0.3s ease',
                       textDecoration: 'none',
                       justifyContent: 'center',
                       background: 'linear-gradient(135deg, #10b981, #059669)',
                       color: 'white',
                       boxShadow: '0 10px 25px -5px rgba(0, 0, 0, 0.1)'
                     }}
                   >
                     📥 ดาวน์โหลดวิดีโอ
                   </a>
                   
                   <a 
                     href={`http://127.0.0.1:8001/artifacts/${jobResult.job_id}`}
                     download
                     style={{
                       display: 'inline-flex',
                       alignItems: 'center',
                       gap: '0.5rem',
                       padding: '0.75rem 1.5rem',
                       border: 'none',
                       borderRadius: '12px',
                       fontSize: '1rem',
                       fontWeight: '500',
                       cursor: 'pointer',
                       transition: 'all 0.3s ease',
                       textDecoration: 'none',
                       justifyContent: 'center',
                       background: 'linear-gradient(135deg, #8b5cf6, #7c3aed)',
                       color: 'white',
                       boxShadow: '0 10px 25px -5px rgba(0, 0, 0, 0.1)'
                     }}
                   >
                     📄 ดาวน์โหลดไฟล์เสริม
                   </a>
                 </div>
                 
                 {/* Reset Button */}
                 <button 
                   onClick={() => {
                     setShowVideoPlayer(false);
                     setJobResult(null);
                     setProgress(0);
                     setCurrentStage('รอการเริ่มต้น...');
                   }}
                   style={{
                     width: '100%',
                     display: 'inline-flex',
                     alignItems: 'center',
                     gap: '0.5rem',
                     padding: '0.75rem 1.5rem',
                     border: '2px solid #e2e8f0',
                     borderRadius: '12px',
                     fontSize: '1rem',
                     fontWeight: '500',
                     cursor: 'pointer',
                     transition: 'all 0.3s ease',
                     justifyContent: 'center',
                     background: 'white',
                     color: '#64748b',
                     marginTop: '1rem'
                   }}
                 >
                   🔄 เริ่มงานใหม่
                 </button>
               </div>
             )}

             {/* Transcript Preview */}
             <div style={{
          background: 'rgba(255, 255, 255, 0.95)',
          backdropFilter: 'blur(20px)',
          borderRadius: '20px',
          padding: '2rem',
          boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.25)',
          border: '1px solid rgba(255, 255, 255, 0.2)',
          transition: 'all 0.3s ease'
        }}>
          <h3 style={{
            fontSize: '1.5rem',
            fontWeight: '600',
            marginBottom: '1.5rem',
            color: '#1e293b',
            display: 'flex',
            alignItems: 'center',
            gap: '0.5rem'
          }}>
            📄 ตัวอย่างสคริปต์
          </h3>
          <div style={{
            background: '#f8fafc',
            border: '1px solid #e2e8f0',
            padding: '1rem',
            borderRadius: '12px',
            minHeight: '120px',
            whiteSpace: 'pre-wrap',
            overflowY: 'auto',
            fontSize: '0.9rem',
            lineHeight: '1.6',
            textAlign: 'center',
            color: '#64748b'
          }}>
            <div style={{ padding: '2rem' }}>
              <div style={{ fontSize: '3rem', marginBottom: '1rem', opacity: '0.5' }}>📄</div>
              <p>สคริปต์จะแสดงที่นี่เมื่อเริ่มประมวลผล</p>
            </div>
          </div>
        </div>
      </div>
      </div>
    </>
  );
}
