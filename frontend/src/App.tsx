import React, { useState, useEffect, useRef } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import './App.css'

interface JobStatus {
  id: string
  status: 'pending' | 'processing' | 'completed' | 'failed'
  progress: number
  message: string
  output_path?: string
  working_dir?: string
  created_at: string
  file_size?: string
}

interface CleanupStatus {
  total_size: string
  temp_files: Array<{path: string, size: string, age_days: number}>
  output_files: Array<{path: string, size: string, age_days: number}>
}

export default function App() {
  // Main states
  const [url, setUrl] = useState('')
  const [target, setTarget] = useState('th')
  const [processingMode, setProcessingMode] = useState<'offline'|'online'>(
    (localStorage.getItem('gpt5_processing_mode') as 'offline'|'online') || 'offline'
  )
  const [enableAudioSeparation, setEnableAudioSeparation] = useState(
    localStorage.getItem('gpt5_enable_audio_sep') !== '0'
  )
  const [enableDiarization, setEnableDiarization] = useState(
    localStorage.getItem('gpt5_enable_diarization') !== '0'
  )
  const [backend, setBackend] = useState(
    localStorage.getItem('gpt5_backend') || 'openai'
  )
  const [forceDirect, setForceDirect] = useState(
    localStorage.getItem('gpt5_force_direct') === '1'
  )
  const [targetVoice, setTargetVoice] = useState(
    localStorage.getItem('gpt5_target_voice') || 'auto'
  )
  
  // UI states
  const [isProcessing, setIsProcessing] = useState(false)
  const [currentJob, setCurrentJob] = useState<JobStatus | null>(null)
  const [jobHistory, setJobHistory] = useState<JobStatus[]>([])
  const [showAdvanced, setShowAdvanced] = useState(false)
  const [showCleanupPanel, setShowCleanupPanel] = useState(false)
  const [cleanupStatus, setCleanupStatus] = useState<CleanupStatus | null>(null)
  const [activeTab, setActiveTab] = useState<'logs'|'artifacts'|'timeline'>('logs')
  const [logs, setLogs] = useState<string[]>([])
  const [artifacts, setArtifacts] = useState<{[key: string]: string}>({})
  const [timeline, setTimeline] = useState<any[]>([])
  
  // Refs
  const wsRef = useRef<WebSocket | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)

  // Save preferences to localStorage
  useEffect(() => {
    localStorage.setItem('gpt5_processing_mode', processingMode)
    localStorage.setItem('gpt5_enable_audio_sep', enableAudioSeparation ? '1' : '0')
    localStorage.setItem('gpt5_enable_diarization', enableDiarization ? '1' : '0')
    localStorage.setItem('gpt5_backend', backend)
    localStorage.setItem('gpt5_force_direct', forceDirect ? '1' : '0')
    localStorage.setItem('gpt5_target_voice', targetVoice)
  }, [processingMode, enableAudioSeparation, enableDiarization, backend, forceDirect, targetVoice])

  // WebSocket connection
  useEffect(() => {
    const ws = new WebSocket(`ws://${location.hostname}:8000/ws`)
    wsRef.current = ws

    ws.onopen = () => {
      console.log('WebSocket connected')
    }

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        if (data.type === 'progress') {
          setCurrentJob(prev => prev ? {...prev, progress: data.progress, message: data.message} : null)
        } else if (data.type === 'log') {
          setLogs(prev => [...prev, data.message])
        } else if (data.type === 'artifacts') {
          setArtifacts(data.artifacts)
        } else if (data.type === 'timeline') {
          setTimeline(data.timeline)
        } else if (data.type === 'job_complete') {
          setIsProcessing(false)
          setCurrentJob(prev => prev ? {...prev, status: 'completed', output_path: data.output_path} : null)
          // Add to history
          if (prev) {
            setJobHistory(prevHistory => [prev, ...prevHistory.slice(0, 9)]) // Keep last 10 jobs
          }
        } else if (data.type === 'job_failed') {
          setIsProcessing(false)
          setCurrentJob(prev => prev ? {...prev, status: 'failed', message: data.error} : null)
        }
      } catch (error) {
        console.error('Error parsing WebSocket message:', error)
      }
    }

    ws.onerror = (error) => {
      console.error('WebSocket error:', error)
    }

    ws.onclose = () => {
      console.log('WebSocket disconnected')
    }

    return () => {
      ws.close()
    }
  }, [])

  // Load cleanup status
  useEffect(() => {
    if (showCleanupPanel) {
      fetchCleanupStatus()
    }
  }, [showCleanupPanel])

  const fetchCleanupStatus = async () => {
    try {
      const response = await fetch('/cleanup/status')
      if (response.ok) {
        const status = await response.json()
        setCleanupStatus(status)
      }
    } catch (error) {
      console.error('Error fetching cleanup status:', error)
    }
  }

  const start = async (inputType: 'url' | 'file') => {
    if (isProcessing) return

    const formData = new FormData()
    
    if (inputType === 'url') {
      if (!url.trim()) {
        alert('กรุณาใส่ URL หรือเลือกไฟล์')
        return
      }
      formData.append('url', url.trim())
    } else {
      const file = fileInputRef.current?.files?.[0]
      if (!file) {
        alert('กรุณาเลือกไฟล์')
        return
      }
      formData.append('file', file)
    }

    formData.append('target_language', target)
    formData.append('processing_mode', processingMode)
    formData.append('enable_audio_separation', enableAudioSeparation ? 'true' : 'false')
    formData.append('enable_diarization', enableDiarization ? 'true' : 'false')
    formData.append('backend', backend)
    formData.append('force_direct', forceDirect ? 'true' : 'false')
    formData.append('target_voice', targetVoice)

    try {
      setIsProcessing(true)
      const response = await fetch('/submit', {
        method: 'POST',
        body: formData
      })

      if (response.ok) {
        const result = await response.json()
        setCurrentJob({
          id: result.job_id,
          status: 'pending',
          progress: 0,
          message: 'เริ่มงานแปล...',
          created_at: new Date().toISOString(),
          working_dir: result.working_dir
        })
        setLogs([])
        setArtifacts({})
        setTimeline([])
      } else {
        const error = await response.text()
        alert(`เกิดข้อผิดพลาด: ${error}`)
        setIsProcessing(false)
      }
    } catch (error) {
      console.error('Error:', error)
      alert('เกิดข้อผิดพลาดในการเชื่อมต่อ')
      setIsProcessing(false)
    }
  }

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (file) {
      setUrl('') // Clear URL when file is selected
    }
  }

  const handleUrlInput = (event: React.ChangeEvent<HTMLInputElement>) => {
    setUrl(event.target.value)
    // Clear file input when URL is entered
    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
  }

  const downloadResult = async () => {
    if (!currentJob?.output_path) return
    
    try {
      const response = await fetch(`/download/${currentJob.id}`)
      if (response.ok) {
        const blob = await response.blob()
        const url = window.URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = `translated_video_${target}.mp4`
        document.body.appendChild(a)
        a.click()
        window.URL.revokeObjectURL(url)
        document.body.removeChild(a)
      }
    } catch (error) {
      console.error('Download error:', error)
      alert('เกิดข้อผิดพลาดในการดาวน์โหลด')
    }
  }

  const openWorkingDir = () => {
    if (currentJob?.working_dir) {
      window.open(`file://${currentJob.working_dir}`, '_blank')
    }
  }

  const cleanupOldFiles = async (daysOld: number, includeOutputs: boolean, dryRun: boolean = false) => {
    try {
      const formData = new FormData()
      formData.append('days_old', daysOld.toString())
      formData.append('include_outputs', includeOutputs.toString())
      formData.append('dry_run', dryRun.toString())

      const response = await fetch('/cleanup/old-files', {
        method: 'POST',
        body: formData
      })

      if (response.ok) {
        const result = await response.json()
        if (dryRun) {
          alert(`จะลบไฟล์ ${result.files_to_delete.length} ไฟล์ (${result.total_size_to_free})`)
        } else {
          alert(`ลบไฟล์สำเร็จ: ${result.files_deleted.length} ไฟล์ (${result.size_freed})`)
          fetchCleanupStatus()
        }
      }
    } catch (error) {
      console.error('Cleanup error:', error)
      alert('เกิดข้อผิดพลาดในการทำความสะอาด')
    }
  }

  const retryJob = (job: JobStatus) => {
    // Copy settings from previous job
    setCurrentJob(job)
    setIsProcessing(false)
    // Could implement actual retry logic here
  }

  const copyJobSettings = (job: JobStatus) => {
    // Copy settings from previous job to current form
    // This would need backend support to retrieve job settings
    alert('คัดลอกการตั้งค่าจากงานก่อนหน้า')
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-purple-50">
      {/* Header */}
      <header className="bg-white/80 backdrop-blur-sm border-b border-slate-200 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center space-x-4">
              <h1 className="text-2xl font-bold bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
                🎬 GPT5 Video Translate
              </h1>
              <div className="text-sm text-slate-500">
                แปลวิดีโอด้วย AI แบบเรียลไทม์
              </div>
              {/* Endpoints display */}
              <div className="hidden md:flex items-center gap-2 ml-4 text-xs">
                <span className="px-2 py-1 rounded bg-slate-100 text-slate-700 border border-slate-200">
                  Frontend: {typeof window !== 'undefined' ? window.location.origin : 'http://localhost:5173'}
                </span>
                <span className="px-2 py-1 rounded bg-slate-100 text-slate-700 border border-slate-200">
                  Backend: {import.meta.env.VITE_BACKEND_URL || 'http://localhost:8000'}
                </span>
              </div>
            </div>
            
            {/* Mode Tabs */}
            <div className="flex items-center space-x-2">
              <button
                onClick={() => setProcessingMode('offline')}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                  processingMode === 'offline' 
                    ? 'bg-blue-600 text-white shadow-lg shadow-blue-200' 
                    : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                🔒 Offline
              </button>
              <button
                onClick={() => setProcessingMode('online')}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                  processingMode === 'online' 
                    ? 'bg-green-600 text-white shadow-lg shadow-green-200' 
                    : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                ☁️ Online
              </button>
            </div>

            {/* Cleanup Button */}
            <button
              onClick={() => setShowCleanupPanel(true)}
              className="px-4 py-2 bg-orange-500 text-white rounded-lg hover:bg-orange-600 transition-colors text-sm font-medium"
            >
              🧹 ทำความสะอาด
            </button>
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          
          {/* Left Sidebar */}
          <div className="lg:col-span-1 space-y-6">
            
            {/* Quick Translate Card */}
            <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6">
              <h3 className="text-lg font-semibold text-slate-800 mb-4 flex items-center">
                🚀 Quick Translate
              </h3>
              
              {/* Input Section */}
              <div className="space-y-4">
                {/* URL Input */}
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-2">
                    YouTube URL หรือไฟล์
                  </label>
                  <input
                    type="text"
                    value={url}
                    onChange={handleUrlInput}
                    placeholder="https://youtube.com/... หรือเลือกไฟล์"
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                </div>

                {/* File Upload */}
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-2">
                    หรืออัปโหลดไฟล์
                  </label>
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept="video/*"
                    onChange={handleFileSelect}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                </div>

                {/* Target Language */}
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-2">
                    ภาษาเป้าหมาย
                  </label>
                  <select 
                    value={target} 
                    onChange={e => setTarget(e.target.value)} 
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  >
                    <option value="th">🇹🇭 ไทย (Thai)</option>
                    <option value="en">🇺🇸 อังกฤษ (English)</option>
                    <option value="lo">🇱🇦 ลาว (Lao)</option>
                    <option value="zh">🇨🇳 จีน (Chinese)</option>
                    <option value="ja">🇯🇵 ญี่ปุ่น (Japanese)</option>
                    <option value="es">🇪🇸 สเปน (Spanish)</option>
                    <option value="fr">🇫🇷 ฝรั่งเศส (French)</option>
                    <option value="de">🇩🇪 เยอรมัน (German)</option>
                    <option value="ko">🇰🇷 เกาหลี (Korean)</option>
                  </select>
                </div>

                {/* Quick Start Button */}
                <button
                  onClick={() => start(url ? 'url' : 'file')}
                  disabled={isProcessing || (!url.trim() && !fileInputRef.current?.files?.length)}
                  className="w-full bg-gradient-to-r from-blue-600 to-purple-600 text-white py-3 px-4 rounded-lg font-medium hover:from-blue-700 hover:to-purple-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all shadow-lg hover:shadow-xl"
                >
                  {isProcessing ? 'กำลังประมวลผล...' : '🚀 เริ่มแปลเลย!'}
                </button>
              </div>
            </div>

            {/* Advanced Settings Panel */}
            <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold text-slate-800">
                  ⚙️ Advanced Settings
                </h3>
                <button
                  onClick={() => setShowAdvanced(!showAdvanced)}
                  className="text-sm text-blue-600 hover:text-blue-700 font-medium"
                >
                  {showAdvanced ? 'ซ่อน' : 'แสดง'}
                </button>
              </div>

              <AnimatePresence>
                {showAdvanced && (
                  <motion.div
                    initial={{ height: 0, opacity: 0 }}
                    animate={{ height: 'auto', opacity: 1 }}
                    exit={{ height: 0, opacity: 0 }}
                    transition={{ duration: 0.3 }}
                    className="space-y-4 overflow-hidden"
                  >
                    {/* Audio Separation */}
                    <label className="flex items-center gap-3 text-sm text-slate-700">
                      <input 
                        type="checkbox" 
                        checked={enableAudioSeparation}
                        onChange={e => setEnableAudioSeparation(e.target.checked)}
                        className="rounded text-blue-600"
                      />
                      🎼 แยกดนตรี (Demucs)
                    </label>

                    {/* Diarization */}
                    <label className="flex items-center gap-3 text-sm text-slate-700">
                      <input 
                        type="checkbox" 
                        checked={enableDiarization}
                        onChange={e => setEnableDiarization(e.target.checked)}
                        className="rounded text-blue-600"
                      />
                      🎭 แยกผู้พูด (Diarization)
                    </label>

                    {/* Backend Selection */}
                    <div>
                      <label className="block text-sm font-medium text-slate-700 mb-2">
                        Backend
                      </label>
                      <select 
                        value={backend} 
                        onChange={e => setBackend(e.target.value)} 
                        className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
                      >
                        <option value="openai">OpenAI GPT</option>
                        <option value="openrouter">OpenRouter</option>
                        <option value="gemini">Google Gemini</option>
                        <option value="nllb">Offline NLLB</option>
                      </select>
                    </div>

                    {/* Force Direct */}
                    <label className="flex items-center gap-3 text-sm text-slate-700">
                      <input 
                        type="checkbox" 
                        checked={forceDirect}
                        onChange={e => setForceDirect(e.target.checked)}
                        className="rounded text-blue-600"
                      />
                      🔗 Force Direct (ไม่ใช้ queue)
                    </label>

                    {/* Target Voice */}
                    <div>
                      <label className="block text-sm font-medium text-slate-700 mb-2">
                        เสียงเป้าหมาย
                      </label>
                      <select 
                        value={targetVoice} 
                        onChange={e => setTargetVoice(e.target.value)} 
                        className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
                      >
                        <option value="auto">🤖 Auto (เลือกอัตโนมัติ)</option>
                        <option value="male">👨 ชาย</option>
                        <option value="female">👩 หญิง</option>
                        <option value="child">👶 เด็ก</option>
                        <option value="elder">👴 ผู้สูงอายุ</option>
                        <option value="robot">🤖 หุ่นยนต์</option>
                        <option value="ghost">👻 ผี</option>
                      </select>
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>

            {/* Job History */}
            <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6">
              <h3 className="text-lg font-semibold text-slate-800 mb-4">
                📋 Job History
              </h3>
              
              <div className="space-y-3">
                {jobHistory.length === 0 ? (
                  <div className="text-sm text-slate-500 text-center py-4">
                    ยังไม่มีประวัติงาน
                  </div>
                ) : (
                  jobHistory.map((job, index) => (
                    <div key={index} className="p-3 bg-slate-50 rounded-lg border border-slate-200">
                      <div className="flex items-center justify-between mb-2">
                        <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                          job.status === 'completed' ? 'bg-green-100 text-green-800' :
                          job.status === 'failed' ? 'bg-red-100 text-red-800' :
                          'bg-yellow-100 text-yellow-800'
                        }`}>
                          {job.status === 'completed' ? '✅ สำเร็จ' :
                           job.status === 'failed' ? '❌ ล้มเหลว' :
                           '⏳ รอ'}
                        </span>
                        <span className="text-xs text-slate-500">
                          {new Date(job.created_at).toLocaleTimeString()}
                        </span>
                      </div>
                      
                      <div className="text-sm text-slate-700 mb-2">
                        {job.message}
                      </div>
                      
                      <div className="flex gap-2">
                        {job.status === 'completed' && (
                          <button
                            onClick={() => window.open(`file://${job.output_path}`, '_blank')}
                            className="text-xs bg-blue-100 text-blue-700 px-2 py-1 rounded hover:bg-blue-200"
                          >
                            📁 เปิดไฟล์
                          </button>
                        )}
                        <button
                          onClick={() => retryJob(job)}
                          className="text-xs bg-green-100 text-green-700 px-2 py-1 rounded hover:bg-green-200"
                        >
                          🔄 Retry
                        </button>
                        <button
                          onClick={() => copyJobSettings(job)}
                          className="text-xs bg-purple-100 text-purple-700 px-2 py-1 rounded hover:bg-purple-200"
                        >
                          📋 Copy
                        </button>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>

          {/* Main Content Area */}
          <div className="lg:col-span-3 space-y-6">
            
            {/* Current Job Status */}
            {currentJob && (
              <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-semibold text-slate-800">
                    📊 สถานะงานปัจจุบัน
                  </h3>
                  <span className={`px-3 py-1 rounded-full text-sm font-medium ${
                    currentJob.status === 'completed' ? 'bg-green-100 text-green-800' :
                    currentJob.status === 'failed' ? 'bg-red-100 text-red-800' :
                    'bg-blue-100 text-blue-800'
                  }`}>
                    {currentJob.status === 'completed' ? '✅ เสร็จสิ้น' :
                     currentJob.status === 'failed' ? '❌ ล้มเหลว' :
                     '⏳ กำลังประมวลผล'}
                  </span>
                </div>

                {/* Progress Bar */}
                {currentJob.status === 'processing' && (
                  <div className="mb-4">
                    <div className="flex justify-between text-sm text-slate-600 mb-2">
                      <span>ความคืบหน้า</span>
                      <span>{currentJob.progress}%</span>
                    </div>
                    <div className="w-full bg-slate-200 rounded-full h-2">
                      <div 
                        className="bg-gradient-to-r from-blue-500 to-purple-500 h-2 rounded-full transition-all duration-300"
                        style={{ width: `${currentJob.status === 'processing' ? currentJob.progress : 0}%` }}
                      ></div>
                    </div>
                  </div>
                )}

                {/* Status Message */}
                <div className="text-slate-700 mb-4">
                  {currentJob.message}
                </div>

                {/* Action Buttons */}
                <div className="flex gap-3">
                  {currentJob.status === 'completed' && (
                    <>
                      <button
                        onClick={downloadResult}
                        className="bg-green-600 text-white px-4 py-2 rounded-lg hover:bg-green-700 transition-colors font-medium"
                      >
                        📥 ดาวน์โหลดผลลัพธ์
                      </button>
                      <button
                        onClick={openWorkingDir}
                        className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition-colors font-medium"
                      >
                        📁 เปิดโฟลเดอร์งาน
                      </button>
                    </>
                  )}
                  
                  {currentJob.status === 'failed' && (
                    <button
                      onClick={() => retryJob(currentJob)}
                      className="bg-orange-600 text-white px-4 py-2 rounded-lg hover:bg-orange-700 transition-colors font-medium"
                    >
                      🔄 ลองใหม่
                    </button>
                  )}
                </div>
              </div>
            )}

            {/* Logs, Artifacts, and Timeline Dock */}
            {(isProcessing || currentJob) && (
              <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-semibold text-slate-800">
                    📋 ข้อมูลงาน
                  </h3>
                  
                  {/* Tab Navigation */}
                  <div className="flex space-x-1 bg-slate-100 rounded-lg p-1">
                    <button
                      onClick={() => setActiveTab('logs')}
                      className={`px-3 py-1 rounded-md text-sm font-medium transition-colors ${
                        activeTab === 'logs' 
                          ? 'bg-white text-slate-900 shadow-sm' 
                          : 'text-slate-600 hover:text-slate-900'
                      }`}
                    >
                      📝 Logs
                    </button>
                    <button
                      onClick={() => setActiveTab('artifacts')}
                      className={`px-3 py-1 rounded-md text-sm font-medium transition-colors ${
                        activeTab === 'artifacts' 
                          ? 'bg-white text-slate-900 shadow-sm' 
                          : 'text-slate-600 hover:text-slate-900'
                      }`}
                    >
                      📁 Artifacts
                    </button>
                    <button
                      onClick={() => setActiveTab('timeline')}
                      className={`px-3 py-1 rounded-md text-sm font-medium transition-colors ${
                        activeTab === 'timeline' 
                          ? 'bg-white text-slate-900 shadow-sm' 
                          : 'text-slate-600 hover:text-slate-900'
                      }`}
                    >
                      ⏰ Timeline
                    </button>
                  </div>
                </div>

                {/* Tab Content */}
                <div className="min-h-[300px]">
                  {activeTab === 'logs' && (
                    <div className="bg-slate-900 text-green-400 p-4 rounded-lg font-mono text-sm overflow-y-auto max-h-64">
                      {logs.length === 0 ? (
                        <div className="text-slate-500">รอข้อมูล logs...</div>
                      ) : (
                        logs.map((log, index) => (
                          <div key={index} className="mb-1">
                            <span className="text-slate-400">[{new Date().toLocaleTimeString()}]</span> {log}
                          </div>
                        ))
                      )}
                    </div>
                  )}

                  {activeTab === 'artifacts' && (
                    <div className="space-y-3">
                      {Object.keys(artifacts).length === 0 ? (
                        <div className="text-slate-500 text-center py-8">รอข้อมูล artifacts...</div>
                      ) : (
                        Object.entries(artifacts).map(([key, value]) => (
                          <div key={key} className="flex items-center justify-between p-3 bg-slate-50 rounded-lg">
                            <span className="font-medium text-slate-700">{key}</span>
                            <span className="text-sm text-slate-600">{value}</span>
                          </div>
                        ))
                      )}
                    </div>
                  )}

                  {activeTab === 'timeline' && (
                    <div className="space-y-3">
                      {timeline.length === 0 ? (
                        <div className="text-slate-500 text-center py-8">รอข้อมูล timeline...</div>
                      ) : (
                        timeline.map((segment, index) => (
                          <div key={index} className="p-3 bg-slate-50 rounded-lg border-l-4 border-blue-500">
                            <div className="flex items-center justify-between mb-2">
                              <span className="text-sm font-medium text-slate-700">
                                {segment.speaker_id || 'Unknown'}
                              </span>
                              <span className="text-xs text-slate-500">
                                {segment.start_time}s - {segment.end_time}s
                              </span>
                            </div>
                            <div className="text-sm text-slate-600 mb-1">
                              <strong>ต้นฉบับ:</strong> {segment.text_original}
                            </div>
                            <div className="text-sm text-slate-600">
                              <strong>แปล:</strong> {segment.text_translated}
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Welcome Message */}
            {!currentJob && !isProcessing && (
              <div className="bg-gradient-to-r from-blue-50 to-purple-50 rounded-2xl border border-blue-200 p-8 text-center">
                <div className="text-6xl mb-4">🎬</div>
                <h2 className="text-2xl font-bold text-slate-800 mb-4">
                  ยินดีต้อนรับสู่ GPT5 Video Translate
                </h2>
                <p className="text-slate-600 mb-6 max-w-2xl mx-auto">
                  แปลวิดีโอด้วย AI แบบเรียลไทม์ รองรับหลายภาษา และมีโหมด Offline/Online ให้เลือก
                </p>
                <div className="flex items-center justify-center space-x-4 text-sm text-slate-500">
                  <span>🔒 Offline Mode - ทำงานได้โดยไม่ต้องเชื่อมต่ออินเทอร์เน็ต</span>
                  <span>☁️ Online Mode - ใช้ AI แบบ Cloud สำหรับคุณภาพสูงสุด</span>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Cleanup Panel Modal */}
      <AnimatePresence>
        {showCleanupPanel && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50"
            onClick={() => setShowCleanupPanel(false)}
          >
            <motion.div
              initial={{ scale: 0.9, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.9, opacity: 0 }}
              className="bg-white rounded-2xl p-6 max-w-2xl w-full max-h-[80vh] overflow-y-auto"
              onClick={e => e.stopPropagation()}
            >
              <div className="flex items-center justify-between mb-6">
                <h3 className="text-xl font-semibold text-slate-800">
                  🧹 ทำความสะอาดไฟล์เก่า
                </h3>
                <button
                  onClick={() => setShowCleanupPanel(false)}
                  className="text-slate-400 hover:text-slate-600 text-2xl"
                >
                  ×
                </button>
              </div>

              {/* Storage Status */}
              {cleanupStatus && (
                <div className="mb-6 p-4 bg-slate-50 rounded-lg">
                  <h4 className="font-medium text-slate-800 mb-2">📊 สถานะพื้นที่จัดเก็บ</h4>
                  <div className="text-2xl font-bold text-blue-600 mb-2">
                    {cleanupStatus.total_size}
                  </div>
                  <div className="text-sm text-slate-600">
                    รวมไฟล์ชั่วคราวและผลลัพธ์ทั้งหมด
                  </div>
                </div>
              )}

              {/* Cleanup Options */}
              <div className="space-y-4 mb-6">
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-2">
                    ลบไฟล์ที่เก่ากว่า (วัน)
                  </label>
                  <select className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent">
                    <option value="1">1 วัน</option>
                    <option value="3">3 วัน</option>
                    <option value="7" selected>7 วัน</option>
                    <option value="14">14 วัน</option>
                    <option value="30">30 วัน</option>
                  </select>
                </div>

                <label className="flex items-center gap-3">
                  <input type="checkbox" className="rounded text-blue-600" />
                  <span className="text-sm text-slate-700">รวมไฟล์ผลลัพธ์ด้วย</span>
                </label>

                <label className="flex items-center gap-3">
                  <input type="checkbox" defaultChecked className="rounded text-blue-600" />
                  <span className="text-sm text-slate-700">ดูรายการไฟล์ที่จะลบก่อน (ไม่ลบจริง)</span>
                </label>
              </div>

              {/* Action Buttons */}
              <div className="flex gap-3">
                <button
                  onClick={() => cleanupOldFiles(7, false, true)}
                  className="flex-1 bg-blue-600 text-white py-2 px-4 rounded-lg hover:bg-blue-700 transition-colors font-medium"
                >
                  🔍 ดูรายการไฟล์
                </button>
                <button
                  onClick={() => cleanupOldFiles(7, false, false)}
                  className="flex-1 bg-red-600 text-white py-2 px-4 rounded-lg hover:bg-red-700 transition-colors font-medium"
                >
                  🗑️ ลบไฟล์เก่า
                </button>
              </div>

              {/* Old Files List */}
              {cleanupStatus && (
                <div className="mt-6">
                  <h4 className="font-medium text-slate-800 mb-3">📁 ไฟล์เก่า</h4>
                  
                  {/* Temporary Files */}
                  <div className="mb-4">
                    <h5 className="text-sm font-medium text-slate-600 mb-2">ไฟล์ชั่วคราว</h5>
                    <div className="space-y-2 max-h-32 overflow-y-auto">
                      {cleanupStatus.temp_files.map((file, index) => (
                        <div key={index} className="flex items-center justify-between text-sm p-2 bg-slate-50 rounded">
                          <span className="text-slate-700 truncate flex-1">{file.path}</span>
                          <span className="text-slate-500 ml-2">{file.size}</span>
                          <span className="text-slate-400 ml-2">{file.age_days} วัน</span>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Output Files */}
                  <div>
                    <h5 className="text-sm font-medium text-slate-600 mb-2">ไฟล์ผลลัพธ์</h5>
                    <div className="space-y-2 max-h-32 overflow-y-auto">
                      {cleanupStatus.output_files.map((file, index) => (
                        <div key={index} className="flex items-center justify-between text-sm p-2 bg-slate-50 rounded">
                          <span className="text-slate-700 truncate flex-1">{file.path}</span>
                          <span className="text-slate-500 ml-2">{file.size}</span>
                          <span className="text-slate-400 ml-2">{file.age_days} วัน</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
