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
  const [processingMode, setProcessingMode] = useState('offline');
  const [openaiModel] = useState('gpt-4o-mini');
  const [geminiModel] = useState('gemini-pro');
  const [openrouterModel] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [progress, setProgress] = useState(0);
  const [currentStage, setCurrentStage] = useState('รอการเริ่มต้น...');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [jobResult, setJobResult] = useState<any>(null);
  const [showVideoPlayer, setShowVideoPlayer] = useState(false);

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
      } else {
        formData.append('url', url);
      }
      
      formData.append('target_language', target);
      formData.append('translation_backend', backend);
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

      const response = await fetch('http://127.0.0.1:8000/submit', {
        method: 'POST',
        body: formData
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const result = await response.json();
      const jobId = result.job_id;
      
      if (!jobId) {
        throw new Error('No job ID received from server');
      }
      
      // Connect to WebSocket for real-time progress
      const ws = new WebSocket(`ws://127.0.0.1:8000/ws/${jobId}`);
      
      ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        
        // Update progress based on real Backend data
        
        // Map Backend stages to progress percentage and Thai display text
        const stageMap = {
          'queued': { progress: 5, text: 'รอเข้าคิว' },
          'start': { progress: 10, text: 'เริ่มต้นการประมวลผล' },
          'downloading': { progress: 15, text: 'ดาวน์โหลด/เตรียมไฟล์อินพุต' },
          'extracting': { progress: 25, text: 'แยกเสียงออกจากวิดีโอ' },
          'separating': { progress: 35, text: 'แยกเสียงพูดจากเพลงพื้นหลัง' },
          'diarization': { progress: 45, text: 'วิเคราะห์ผู้พูดและเสียง' },
          'transcribing': { progress: 55, text: 'รู้จำเสียงพูดและตรวจจับภาษา' },
          'rebalancing': { progress: 65, text: 'ปรับสมดุลส่วนย่อย' },
          'translating': { progress: 75, text: 'แปลภาษา' },
          'synthesizing': { progress: 85, text: 'สังเคราะห์เสียงพากย์' },
          'muxing': { progress: 95, text: 'รวมเสียงกับวิดีโอ' },
          'done': { progress: 100, text: 'เสร็จสิ้น' },
          'error': { progress: 0, text: 'เกิดข้อผิดพลาด' }
        };
        
        const stageInfo = stageMap[data.stage] || { progress: 0, text: data.stage || 'ไม่ทราบสถานะ' };
        
        // Use Thai text from mapping, fallback to detail or original stage
        const displayText = stageInfo.text || data.detail || data.stage || 'กำลังประมวลผล...';
        setCurrentStage(displayText);
        setProgress(stageInfo.progress);
        
        // Handle completion
        if (data.stage === 'done' || data.result) {
          setIsProcessing(false);
          setProgress(100);
          setCurrentStage('เสร็จสิ้น - พร้อมดาวน์โหลด');
          setJobResult(data);
          setShowVideoPlayer(true);
          ws.close();
          
          // Show download link or video player
          if (data.result) {
            setCurrentStage(`เสร็จสิ้น - ไฟล์: ${data.result}`);
          }
        }
        
        // Handle errors
        if (data.stage === 'error') {
          setIsProcessing(false);
          setCurrentStage('เกิดข้อผิดพลาด');
          ws.close();
        }
      };
      
      ws.onerror = () => {
        setIsProcessing(false);
        setCurrentStage('เกิดข้อผิดพลาดในการเชื่อมต่อ');
      };
      
      ws.onclose = () => {
        if (isProcessing) {
          setIsProcessing(false);
          setCurrentStage('การเชื่อมต่อถูกตัด');
        }
      };

    } catch (error) {
      setIsProcessing(false);
      alert(`เกิดข้อผิดพลาด: ${error}`);
    }
  }, [url, selectedFile, backend, apiKey, target, processingMode, enableAudioSeparation, demucsModel, musicLevel, enableDiarization, forceDirect, openaiModel, geminiModel, openrouterModel, rememberApiKey]);

  return (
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
                  style={{
                    border: '2px dashed #e2e8f0',
                    borderRadius: '12px',
                    padding: '2rem',
                    textAlign: 'center',
                    cursor: 'pointer',
                    transition: 'all 0.3s ease',
                    background: 'rgba(59, 130, 246, 0.05)'
                  }}
                >
                  <input 
                    ref={fileInputRef}
                    type="file" 
                    accept="video/*" 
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
                ▶️ เริ่มประมวลผล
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
                textAlign: 'center'
              }}>
                {currentStage}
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
                     <source src={`http://127.0.0.1:8000/download/${jobResult.job_id || 'unknown'}`} type="video/mp4" />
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
                     href={`http://127.0.0.1:8000/download/${jobResult.job_id || 'unknown'}`}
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
                     href={`http://127.0.0.1:8000/artifacts/${jobResult.job_id || 'unknown'}`}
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
  );
}
