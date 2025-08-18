import React, { useState, useEffect } from 'react'

// CSS for custom slider
const sliderStyles = `
  .slider {
    -webkit-appearance: none;
    appearance: none;
    height: 8px;
    border-radius: 4px;
    outline: none;
    transition: all 0.2s ease;
  }
  
  .slider::-webkit-slider-thumb {
    -webkit-appearance: none;
    appearance: none;
    width: 20px;
    height: 20px;
    border-radius: 50%;
    background: #3b82f6;
    cursor: pointer;
    border: 2px solid #ffffff;
    box-shadow: 0 2px 4px rgba(0,0,0,0.2);
  }
  
  .slider::-moz-range-thumb {
    width: 20px;
    height: 20px;
    border-radius: 50%;
    background: #3b82f6;
    cursor: pointer;
    border: 2px solid #ffffff;
    box-shadow: 0 2px 4px rgba(0,0,0,0.2);
  }
  
  .slider:hover::-webkit-slider-thumb {
    background: #2563eb;
    transform: scale(1.1);
  }
  
  .slider:hover::-moz-range-thumb {
    background: #2563eb;
    transform: scale(1.1);
  }
`

interface TranslationSettingsProps {
  onSettingsChange?: (settings: Record<string, unknown>) => void
  targetLanguage?: string
  onTargetLanguageChange?: (language: string) => void
  apiKey?: string
  onApiKeyChange?: (key: string) => void
  backend?: string
  onBackendChange?: (backend: string) => void
}

export const TranslationSettings: React.FC<TranslationSettingsProps> = ({ 
  onSettingsChange,
  targetLanguage = 'th',
  onTargetLanguageChange,
  apiKey,
  onApiKeyChange,
  backend = 'openai',
  onBackendChange
}) => {
  const [showAdvanced, setShowAdvanced] = useState(false)
  const [rememberApiKey, setRememberApiKey] = useState(true)
  const [enableDiarization, setEnableDiarization] = useState(false)
  const [forceDirect, setForceDirect] = useState(false)
  const [enableAudioSeparation, setEnableAudioSeparation] = useState(false)
  const [quality, setQuality] = useState<'fast' | 'balanced' | 'high'>('balanced')
  const [preserveTiming, setPreserveTiming] = useState(true)
  const [processingMode, setProcessingMode] = useState<'offline' | 'online'>('offline')
  // Autonomous Narration UI state (MVP)
  const [autoNarration, setAutoNarration] = useState(false)
  const [narrationStyle, setNarrationStyle] = useState('drama')
  const [characterMode, setCharacterMode] = useState<'auto' | 'manual'>('auto')
  const [narratorVoice, setNarratorVoice] = useState('')
  const [chunkSeconds, setChunkSeconds] = useState<number>(300)
  // RVC / TTS
  const [ttsEngine, setTtsEngine] = useState<'edge_tts' | 'victor' | 'gemini_tts'>('edge_tts')
  const [enableRvc, setEnableRvc] = useState(false)
  const [rvcModel, setRvcModel] = useState('')
  const [rvcTranspose, setRvcTranspose] = useState(0)
  const [rvcIndexRatio, setRvcIndexRatio] = useState(0.75)
  const [useCustomEdge, setUseCustomEdge] = useState(false)
  const [customEdgePath, setCustomEdgePath] = useState('')
  const [edgeMaxConcurrent, setEdgeMaxConcurrent] = useState(6)
  const [rvcModels, setRvcModels] = useState<string[]>([])
  const [rvcModelsLoading, setRvcModelsLoading] = useState(false)
  
  // ASR Settings
  const [asrModel, setAsrModel] = useState<'small' | 'medium' | 'large' | 'large-v2' | 'large-v3'>('medium')
  const [asrDevice, setAsrDevice] = useState<'auto' | 'cpu' | 'cuda'>('auto')
  const [beamSize, setBeamSize] = useState(5)
  const [vadFilter, setVadFilter] = useState(true)

  // Gemini TTS Settings
  const [geminiApiKey, setGeminiApiKey] = useState('')
  const [geminiVoiceType, setGeminiVoiceType] = useState<'female' | 'male' | 'multiple'>('female')
  const [geminiCharacterCount, setGeminiCharacterCount] = useState(2)
  const [geminiVoiceStyle, setGeminiVoiceStyle] = useState('natural')

  // Edge TTS Settings
  const [edgeVoice, setEdgeVoice] = useState('th-TH-NiwatNeural')
  const [edgeVoiceSpeed, setEdgeVoiceSpeed] = useState(1.0)
  const [edgeVoicePitch, setEdgeVoicePitch] = useState(0)
  const [edgeVoiceVolume, setEdgeVoiceVolume] = useState(100)
  
  const handleLanguageChange = (lang: string) => {
    onTargetLanguageChange?.(lang)
    onSettingsChange?.({ target_language: lang })
  }

  const handleBackendChange = (newBackend: string) => {
    onBackendChange?.(newBackend)
    onSettingsChange?.({ translation_backend: newBackend })
  }

  const handleApiKeyChange = (key: string) => {
    onApiKeyChange?.(key)
    if (rememberApiKey) {
      localStorage.setItem('gpt5_api_key', key)
    }
  }

  const handleRememberApiKeyChange = (remember: boolean) => {
    setRememberApiKey(remember)
    if (remember && apiKey) {
      localStorage.setItem('gpt5_api_key', apiKey)
    } else {
      localStorage.removeItem('gpt5_api_key')
    }
  }
  
  const handleGeminiApiKeyChange = (key: string) => {
    setGeminiApiKey(key)
    localStorage.setItem('gemini_api_key', key)
  }

  // โหลดรายการโมเดล RVC
  const loadRVCModels = async () => {
    setRvcModelsLoading(true)
    try {
      const response = await fetch('/api/rvc/status')
      if (response.ok) {
        const data = await response.json()
        const modelNames = Object.keys(data.models || {}).filter(
          name => data.models[name].complete
        )
        setRvcModels(modelNames)
      }
    } catch (error) {
      console.error('Error loading RVC models:', error)
    } finally {
      setRvcModelsLoading(false)
    }
  }

  // โหลดโมเดล RVC เมื่อเปิดใช้งาน RVC
  useEffect(() => {
    if (enableRvc) {
      loadRVCModels()
    }
  }, [enableRvc])
  
  // โหลด Gemini API Key จาก localStorage
  useEffect(() => {
    const savedGeminiKey = localStorage.getItem('gemini_api_key')
    if (savedGeminiKey) {
      setGeminiApiKey(savedGeminiKey)
    }
  }, [])

  return (
    <>
      <style>{sliderStyles}</style>
      <div className="space-y-6">
      {/* Header */}
      <div className="text-center">
        <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
          ⚙️ การตั้งค่าการแปลภาษา
        </h2>
        <p className="text-gray-600 dark:text-gray-400">
          ปรับแต่งการตั้งค่าการแปลภาษาและคุณภาพเสียง
        </p>
      </div>

      {/* Main Settings Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        
        {/* Left Column - Basic Settings */}
        <div className="space-y-6">
          
          {/* Target Language Selection */}
          <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-lg border border-gray-200 dark:border-gray-700">
            <div className="flex items-center mb-4">
              <div className="w-10 h-10 bg-blue-100 dark:bg-blue-900 rounded-lg flex items-center justify-center mr-3">
                <span className="text-blue-600 dark:text-blue-400 text-xl">🌍</span>
              </div>
              <div>
                <h3 className="text-lg font-semibold text-gray-900 dark:text-white">ภาษาเป้าหมาย</h3>
                <p className="text-sm text-gray-600 dark:text-gray-400">เลือกภาษาที่ต้องการแปล</p>
              </div>
            </div>
            
            <select 
              value={targetLanguage}
              onChange={(e) => handleLanguageChange(e.target.value)}
              className="w-full px-4 py-3 border-2 border-gray-200 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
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

          {/* Translation Backend */}
          <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-lg border border-gray-200 dark:border-gray-700">
            <div className="flex items-center mb-4">
              <div className="w-10 h-10 bg-green-100 dark:bg-green-900 rounded-lg flex items-center justify-center mr-3">
                <span className="text-green-600 dark:text-green-400 text-xl">🤖</span>
              </div>
              <div>
                <h3 className="text-lg font-semibold text-gray-900 dark:text-white">Translation Backend</h3>
                <p className="text-sm text-gray-600 dark:text-gray-400">เลือกระบบแปลภาษา</p>
              </div>
            </div>
            
            <select 
              value={backend}
              onChange={(e) => handleBackendChange(e.target.value)}
              className="w-full px-4 py-3 border-2 border-gray-200 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
            >
              <option value="openai">OpenAI GPT</option>
              <option value="openrouter">OpenRouter</option>
              <option value="gemini">Google Gemini</option>
              <option value="nllb">Offline NLLB</option>
            </select>
          </div>

          {/* ASR Model Settings */}
          <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-lg border border-gray-200 dark:border-gray-700">
            <div className="flex items-center mb-4">
              <div className="w-10 h-10 bg-purple-100 dark:bg-purple-900 rounded-lg flex items-center justify-center mr-3">
                <span className="text-purple-600 dark:text-purple-400 text-xl">🎤</span>
              </div>
              <div>
                <h3 className="text-lg font-semibold text-gray-900 dark:text-white">การถอดเสียง (ASR)</h3>
                <p className="text-sm text-gray-600 dark:text-gray-400">ตั้งค่าโมเดลสำหรับถอดเสียงเป็นข้อความ</p>
              </div>
            </div>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  โมเดล Whisper
                </label>
                <select 
                  value={asrModel}
                  onChange={(e) => {
                    const v = e.target.value as 'small' | 'medium' | 'large' | 'large-v2' | 'large-v3'
                    setAsrModel(v)
                    onSettingsChange?.({ asr_model: v })
                  }}
                  className="w-full px-3 py-2 border-2 border-purple-200 dark:border-purple-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:border-purple-500 focus:ring-purple-500"
                >
                  <option value="small">🚀 Small (เร็ว - ภาษาอังกฤษดี)</option>
                  <option value="medium">⚖️ Medium (สมดุล - แนะนำสำหรับไทย)</option>
                  <option value="large">🎯 Large (ช้าแต่แม่นยำ)</option>
                  <option value="large-v2">🏆 Large-v2 (ไทย/ลาว แม่นยำสูง)</option>
                  <option value="large-v3">💎 Large-v3 (ใหม่ล่าสุด)</option>
                </select>
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  อุปกรณ์ประมวลผล
                </label>
                <select 
                  value={asrDevice}
                  onChange={(e) => {
                    const v = e.target.value as 'auto' | 'cpu' | 'cuda'
                    setAsrDevice(v)
                    onSettingsChange?.({ asr_device: v })
                  }}
                  className="w-full px-3 py-2 border-2 border-purple-200 dark:border-purple-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:border-purple-500 focus:ring-purple-500"
                >
                  <option value="auto">🔄 อัตโนมัติ (GPU หากมี, ไม่งั้น CPU)</option>
                  <option value="cpu">💻 CPU เท่านั้น</option>
                  <option value="cuda">⚡ GPU (CUDA) บังคับ</option>
                </select>
              </div>
            </div>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Beam Size: {beamSize}
                </label>
                <input
                  type="range"
                  min={1} max={10} step={1}
                  value={beamSize}
                  onChange={(e) => {
                    const v = Number(e.target.value)
                    setBeamSize(v)
                    onSettingsChange?.({ beam_size: v })
                  }}
                  className="w-full h-2 bg-purple-200 rounded-lg appearance-none cursor-pointer slider"
                />
                <div className="flex justify-between text-xs text-gray-500 mt-1">
                  <span>เร็ว (1)</span>
                  <span>แม่นยำ (10)</span>
                </div>
              </div>
              
              <div className="flex items-center">
                <label className="flex items-center">
                  <input 
                    type="checkbox" 
                    checked={vadFilter}
                    onChange={(e) => {
                      setVadFilter(e.target.checked)
                      onSettingsChange?.({ vad_filter: e.target.checked })
                    }}
                    className="w-4 h-4 text-purple-600 bg-gray-100 border-gray-300 rounded focus:ring-purple-500"
                  />
                  <span className="ml-3 text-sm text-gray-700 dark:text-gray-300">
                    🔇 กรองเสียงเงียบ (VAD Filter)
                  </span>
                </label>
              </div>
            </div>
          </div>

          {/* API Key Configuration */}
          {backend !== 'nllb' && (
            <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-lg border border-gray-200 dark:border-gray-700">
              <div className="flex items-center mb-4">
                <div className="w-10 h-10 bg-purple-100 dark:bg-purple-900 rounded-lg flex items-center justify-center mr-3">
                  <span className="text-purple-600 dark:text-purple-400 text-xl">🔑</span>
                </div>
                <div>
                  <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
                    {backend === 'openai' ? 'OpenAI API Key' : 
                     backend === 'gemini' ? 'Google Gemini API Key' : 
                     'OpenRouter API Key'}
                  </h3>
                  <p className="text-sm text-gray-600 dark:text-gray-400">ใส่ API Key สำหรับการแปลภาษา</p>
                </div>
              </div>
              
              <input
                type="password"
                placeholder="ใส่ API Key ของคุณ"
                value={apiKey || ''}
                onChange={(e) => handleApiKeyChange(e.target.value)}
                className="w-full px-4 py-3 border-2 border-gray-200 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
              />
              
              <label className="flex items-center mt-3">
                <input 
                  type="checkbox" 
                  checked={rememberApiKey}
                  onChange={(e) => handleRememberApiKeyChange(e.target.checked)}
                  className="w-4 h-4 text-purple-600 bg-gray-100 border-gray-300 rounded focus:ring-purple-500 dark:focus:ring-purple-600 dark:ring-offset-gray-800 focus:ring-2 dark:bg-gray-700 dark:border-gray-600"
                />
                <span className="ml-2 text-sm text-gray-700 dark:text-gray-300">จำ API Key ไว้ใน Browser</span>
              </label>
            </div>
          )}
        </div>

        {/* Right Column - Advanced Settings */}
        <div className="space-y-6">
          
          {/* Quality Settings */}
          <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-lg border border-gray-200 dark:border-gray-700">
            <div className="flex items-center mb-4">
              <div className="w-10 h-10 bg-yellow-100 dark:bg-yellow-900 rounded-lg flex items-center justify-center mr-3">
                <span className="text-yellow-600 dark:text-yellow-400 text-xl">⭐</span>
              </div>
              <div>
                <h3 className="text-lg font-semibold text-gray-900 dark:text-white">คุณภาพการแปล</h3>
                <p className="text-sm text-gray-600 dark:text-gray-400">เลือกความสมดุลระหว่างความเร็วและคุณภาพ</p>
              </div>
            </div>
            
            <select 
              value={quality}
              onChange={(e) => {
                setQuality(e.target.value as 'fast' | 'balanced' | 'high')
                onSettingsChange?.({ quality: e.target.value })
              }}
              className="w-full px-4 py-3 border-2 border-gray-200 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-yellow-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
            >
              <option value="fast">🚀 เร็ว (Fast)</option>
              <option value="balanced">⚖️ สมดุล (Balanced)</option>
              <option value="high">🎯 สูง (High Quality)</option>
            </select>
            <div className="mt-4">
              <label className="block text-sm text-gray-700 dark:text-gray-300 mb-1">ความยาว Chunk (วินาที)</label>
              <input 
                type="number" 
                min={30} max={1200} step={10}
                value={chunkSeconds}
                onChange={(e) => {
                  const v = Math.max(30, Math.min(1200, Number(e.target.value) || 300))
                  setChunkSeconds(v)
                  onSettingsChange?.({ chunk_seconds: String(v) })
                }}
                className="w-full px-3 py-2 border-2 border-gray-200 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
              />
            </div>
          </div>

          {/* Feature Toggles */}
          <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-lg border border-gray-200 dark:border-gray-700">
            <div className="flex items-center mb-4">
              <div className="w-10 h-10 bg-indigo-100 dark:bg-indigo-900 rounded-lg flex items-center justify-center mr-3">
                <span className="text-indigo-600 dark:text-indigo-400 text-xl">⚡</span>
              </div>
              <div>
                <h3 className="text-lg font-semibold text-gray-900 dark:text-white">คุณสมบัติพิเศษ</h3>
                <p className="text-sm text-gray-600 dark:text-gray-400">เปิดใช้ฟีเจอร์เพิ่มเติม</p>
              </div>
            </div>
            
            <div className="space-y-4">
              {/* Autonomous Narration Toggle */}
              <label className="flex items-center">
                <input 
                  type="checkbox" 
                  checked={autoNarration}
                  onChange={(e) => {
                    setAutoNarration(e.target.checked)
                    onSettingsChange?.({ autonarration: e.target.checked })
                  }}
                  className="w-4 h-4 text-indigo-600 bg-gray-100 border-gray-300 rounded focus:ring-indigo-500 dark:focus:ring-indigo-600 dark:ring-offset-gray-800 focus:ring-2 dark:bg-gray-700 dark:border-gray-600"
                />
                <span className="ml-3 text-sm text-gray-700 dark:text-gray-300">โหมด Autonomous Narration</span>
              </label>

              {autoNarration && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm text-gray-700 dark:text-gray-300 mb-1">สไตล์การเล่าเรื่อง</label>
                    <select
                      value={narrationStyle}
                      onChange={(e) => {
                        setNarrationStyle(e.target.value)
                        onSettingsChange?.({ autonarration_style: e.target.value })
                      }}
                      className="w-full px-3 py-2 border-2 border-gray-200 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                    >
                      <option value="funny">ตลก (Funny)</option>
                      <option value="serious">จริงจัง (Serious)</option>
                      <option value="adventure">ผจญภัย (Adventure)</option>
                      <option value="documentary">สารคดี (Documentary)</option>
                      <option value="drama">ดราม่า (Drama)</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-sm text-gray-700 dark:text-gray-300 mb-1">โหมดตัวละคร</label>
                    <select
                      value={characterMode}
                      onChange={(e) => {
                        const v = (e.target.value as 'auto' | 'manual')
                        setCharacterMode(v)
                        onSettingsChange?.({ autonarration_character_mode: v })
                      }}
                      className="w-full px-3 py-2 border-2 border-gray-200 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                    >
                      <option value="auto">Auto</option>
                      <option value="manual">Manual</option>
                    </select>
                  </div>
                  <div className="md:col-span-2">
                    <label className="block text-sm text-gray-700 dark:text-gray-300 mb-1">เสียงผู้บรรยาย (Narrator Voice - ไม่ใส่ = อัตโนมัติ)</label>
                    <input
                      type="text"
                      placeholder="เช่น th-TH-NiwatNeural หรือ en-US-JennyNeural"
                      value={narratorVoice}
                      onChange={(e) => {
                        setNarratorVoice(e.target.value)
                        onSettingsChange?.({ autonarration_narrator_voice: e.target.value })
                      }}
                      className="w-full px-3 py-2 border-2 border-gray-200 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                    />
                  </div>
                </div>
              )}
              <label className="flex items-center">
                <input 
                  type="checkbox" 
                  checked={preserveTiming}
                  onChange={(e) => {
                    setPreserveTiming(e.target.checked)
                    onSettingsChange?.({ preserve_timing: e.target.checked })
                  }}
                  className="w-4 h-4 text-indigo-600 bg-gray-100 border-gray-300 rounded focus:ring-indigo-500 dark:focus:ring-indigo-600 dark:ring-offset-gray-800 focus:ring-2 dark:bg-gray-700 dark:border-gray-600"
                />
                <span className="ml-3 text-sm text-gray-700 dark:text-gray-300">รักษาจังหวะการพูด</span>
              </label>
              
              <label className="flex items-center">
                <input 
                  type="checkbox" 
                  checked={enableDiarization}
                  onChange={(e) => {
                    setEnableDiarization(e.target.checked)
                    // backend expects 'diarization' form field (string)
                    onSettingsChange?.({ diarization: e.target.checked })
                  }}
                  className="w-4 h-4 text-indigo-600 bg-gray-100 border-gray-300 rounded focus:ring-indigo-500 dark:focus:ring-indigo-600 dark:ring-offset-gray-800 focus:ring-2 dark:bg-gray-700 dark:border-gray-600"
                />
                <span className="ml-3 text-sm text-gray-700 dark:text-gray-300">เปิดใช้การแยกผู้พูด (Speaker Diarization)</span>
              </label>
              
              <label className="flex items-center">
                <input 
                  type="checkbox" 
                  checked={enableAudioSeparation}
                  onChange={(e) => {
                    setEnableAudioSeparation(e.target.checked)
                    onSettingsChange?.({ enable_audio_separation: e.target.checked })
                  }}
                  className="w-4 h-4 text-indigo-600 bg-gray-100 border-gray-300 rounded focus:ring-indigo-500 dark:focus:ring-indigo-600 dark:ring-offset-gray-800 focus:ring-2 dark:bg-gray-700 dark:border-gray-600"
                />
                <span className="ml-3 text-sm text-gray-700 dark:text-gray-300">แยกดนตรีและเสียงพูด (Demucs)</span>
              </label>
              
              <label className="flex items-center">
                <input 
                  type="checkbox" 
                  checked={forceDirect}
                  onChange={(e) => {
                    setForceDirect(e.target.checked)
                    onSettingsChange?.({ force_direct: e.target.checked })
                  }}
                  className="w-4 h-4 text-indigo-600 bg-gray-100 border-gray-300 rounded focus:ring-indigo-500 dark:focus:ring-indigo-600 dark:ring-offset-gray-800 focus:ring-2 dark:bg-gray-700 dark:border-gray-600"
                />
                <span className="ml-3 text-sm text-gray-700 dark:text-gray-300">บังคับรันแบบ Direct (ข้ามคิว Redis)</span>
              </label>
              {/* TTS Engine */}
              <div className="mt-4">
                <label className="block text-sm text-gray-700 dark:text-gray-300 mb-1">TTS Engine</label>
                <select
                  value={ttsEngine}
                  onChange={(e) => {
                    const v = (e.target.value as 'edge_tts' | 'victor')
                    setTtsEngine(v)
                    onSettingsChange?.({ tts_engine: v })
                  }}
                  className="w-full px-3 py-2 border-2 border-gray-200 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                >
                  <option value="victor">TTS-VICTOR (รองรับ RVC)</option>
                  <option value="edge_tts">Edge TTS</option>
                </select>
              </div>
              {/* Processing Mode */}
              <div className="mt-4">
                <label className="block text-sm text-gray-700 dark:text-gray-300 mb-1">โหมดประมวลผล</label>
                <select
                  value={processingMode}
                  onChange={(e) => {
                    const v = (e.target.value as 'offline' | 'online')
                    setProcessingMode(v)
                    onSettingsChange?.({ processing_mode: v })
                  }}
                  className="w-full px-3 py-2 border-2 border-gray-200 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                >
                  <option value="offline">ออฟไลน์ (ใช้ Edge TTS/TTS‑VICTOR)</option>
                  <option value="online">ออนไลน์ (ใช้ Gemini TTS)</option>
                </select>
              </div>
              {/* RVC Settings */}
              {ttsEngine === 'victor' && (
                <div className="mt-4 space-y-3">
                  <label className="flex items-center">
                    <input
                      type="checkbox"
                      checked={enableRvc}
                      onChange={(e) => {
                        setEnableRvc(e.target.checked)
                        onSettingsChange?.({ enable_rvc: e.target.checked })
                      }}
                      className="w-4 h-4 text-indigo-600 bg-gray-100 border-gray-300 rounded focus:ring-indigo-500 dark:focus:ring-indigo-600"
                    />
                    <span className="ml-3 text-sm text-gray-700 dark:text-gray-300">เปิดใช้ RVC Voice Conversion</span>
                  </label>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                    <div className="md:col-span-2">
                      <select
                        value={rvcModel}
                        onChange={(e) => {
                          setRvcModel(e.target.value)
                          onSettingsChange?.({ rvc_model: e.target.value })
                        }}
                        className="w-full px-3 py-2 border-2 border-gray-200 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                        disabled={rvcModelsLoading}
                      >
                        <option value="">เลือกโมเดล RVC...</option>
                        {rvcModels.map((model) => (
                          <option key={model} value={model}>
                            {model}
                          </option>
                        ))}
                      </select>
                      {rvcModelsLoading && (
                        <div className="text-sm text-gray-500 mt-1">กำลังโหลดโมเดล...</div>
                      )}
                      {!rvcModelsLoading && rvcModels.length === 0 && (
                        <div className="text-sm text-orange-500 mt-1">
                          ไม่พบโมเดล RVC ที่ใช้งานได้ 
                          <button
                            type="button"
                            onClick={loadRVCModels}
                            className="ml-2 text-blue-500 hover:text-blue-700 underline"
                          >
                            รีเฟรช
                          </button>
                        </div>
                      )}
                    </div>
                    <input
                      type="number"
                      value={rvcTranspose}
                      onChange={(e) => {
                        const v = Number(e.target.value) || 0
                        setRvcTranspose(v)
                        onSettingsChange?.({ rvc_transpose: String(v) })
                      }}
                      placeholder="Transpose"
                      className="w-full px-3 py-2 border-2 border-gray-200 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                    />
                    <div className="md:col-span-3">
                      <label className="block text-sm mb-1">RVC Index Ratio: {rvcIndexRatio.toFixed(2)}</label>
                      <input
                        type="range" min={0} max={1} step={0.05}
                        value={rvcIndexRatio}
                        onChange={(e) => {
                          const v = parseFloat(e.target.value)
                          setRvcIndexRatio(v)
                          onSettingsChange?.({ rvc_index_ratio: String(v) })
                        }}
                        className="w-full"
                      />
                    </div>
                  </div>
                </div>
              )}
              {/* Gemini TTS Settings */}
              {ttsEngine === 'gemini_tts' && (
                <div className="mt-4 space-y-4 p-4 bg-gradient-to-r from-yellow-50 to-orange-50 dark:from-yellow-900/20 dark:to-orange-900/20 rounded-lg border border-yellow-200 dark:border-yellow-700">
                  <h4 className="font-semibold text-yellow-800 dark:text-yellow-200 flex items-center">
                    🚀 Gemini TTS Settings
                  </h4>
                  
                  {/* Gemini API Key */}
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                      Gemini API Key
                    </label>
                    <input
                      type="password"
                      placeholder="ป้อน Gemini API Key ของคุณ"
                      value={geminiApiKey}
                      onChange={(e) => handleGeminiApiKeyChange(e.target.value)}
                      className="w-full px-3 py-2 border-2 border-yellow-300 dark:border-yellow-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:border-yellow-500 focus:ring-yellow-500"
                    />
                  </div>
                  
                  {/* Voice Type Selection */}
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                      ประเภทเสียง
                    </label>
                    <select
                      value={geminiVoiceType}
                      onChange={(e) => setGeminiVoiceType(e.target.value as 'female' | 'male' | 'multiple')}
                      className="w-full px-3 py-2 border-2 border-yellow-300 dark:border-yellow-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:border-yellow-500 focus:ring-yellow-500"
                    >
                      <option value="female">🎭 เสียงหญิง (สร้างเสียงหญิงหลายตัวละคร)</option>
                      <option value="male">🎭 เสียงชาย (สร้างเสียงชายหลายตัวละคร)</option>
                      <option value="multiple">🎭 หลายเสียง (สร้างเสียงหญิงและชายผสมกัน)</option>
                    </select>
                  </div>
                  
                  {/* Character Count for Multiple Voices */}
                  {geminiVoiceType === 'multiple' && (
                    <div>
                      <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                        จำนวนตัวละคร
                      </label>
                      <input
                        type="number"
                        min={2} max={10}
                        value={geminiCharacterCount}
                        onChange={(e) => setGeminiCharacterCount(Number(e.target.value))}
                        className="w-full px-3 py-2 border-2 border-yellow-300 dark:border-yellow-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:border-yellow-500 focus:ring-yellow-500"
                      />
                    </div>
                  )}
                  
                  {/* Voice Style */}
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                      สไตล์เสียง
                    </label>
                    <select
                      value={geminiVoiceStyle}
                      onChange={(e) => setGeminiVoiceStyle(e.target.value)}
                      className="w-full px-3 py-2 border-2 border-yellow-300 dark:border-yellow-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:border-yellow-500 focus:ring-yellow-500"
                    >
                      <option value="natural">🎵 เสียงธรรมชาติ</option>
                      <option value="dramatic">🎭 เสียงดราม่า</option>
                      <option value="friendly">😊 เสียงเป็นมิตร</option>
                      <option value="professional">💼 เสียงมืออาชีพ</option>
                      <option value="energetic">⚡ เสียงกระฉับกระเฉง</option>
                    </select>
                  </div>
                </div>
              )}
              
              {/* Edge TTS Settings */}
              {ttsEngine === 'edge_tts' && (
                <div className="mt-4 space-y-4 p-4 bg-gradient-to-r from-blue-50 to-indigo-50 dark:from-blue-900/20 dark:to-indigo-900/20 rounded-lg border border-blue-200 dark:border-blue-700">
                  <h4 className="font-semibold text-blue-800 dark:text-blue-200 flex items-center">
                    🎵 Edge TTS Settings
                  </h4>
                  
                  {/* Voice Selection */}
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                      เลือกเสียง
                    </label>
                    <select
                      value={edgeVoice}
                      onChange={(e) => setEdgeVoice(e.target.value)}
                      className="w-full px-3 py-2 border-2 border-blue-300 dark:border-blue-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:border-blue-500 focus:ring-blue-500"
                    >
                      <option value="th-TH-NiwatNeural">🇹🇭 นิววัฒน์ (ชาย)</option>
                      <option value="th-TH-AcharaNeural">🇹🇭 อัจฉรา (หญิง)</option>
                      <option value="th-TH-PremwadeeNeural">🇹🇭 เพร็มวดี (หญิง)</option>
                      <option value="lo-LA-ChanthavongNeural">🇱🇦 ຈັນທະວົງ (ลาว-ชาย)</option>
                      <option value="lo-LA-Standard-A">🇱🇦 ໂຄງມາດ (ลาว-มาตรฐาน)</option>
                      <option value="en-US-JennyNeural">🇺🇸 Jenny (หญิง)</option>
                      <option value="en-US-GuyNeural">🇺🇸 Guy (ชาย)</option>
                      <option value="ja-JP-NanamiNeural">🇯🇵 Nanami (หญิง)</option>
                      <option value="ko-KR-SunHiNeural">🇰🇷 SunHi (หญิง)</option>
                    </select>
                  </div>
                  
                  {/* Voice Speed */}
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                      ความเร็วเสียง: {edgeVoiceSpeed}x
                    </label>
                    <input
                      type="range"
                      min={0.5} max={2.0} step={0.1}
                      value={edgeVoiceSpeed}
                      onChange={(e) => setEdgeVoiceSpeed(Number(e.target.value))}
                      className="w-full h-2 bg-blue-200 rounded-lg appearance-none cursor-pointer slider"
                    />
                  </div>
                  
                  {/* Voice Pitch */}
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                      ระดับเสียง: {edgeVoicePitch > 0 ? '+' : ''}{edgeVoicePitch}
                    </label>
                    <input
                      type="range"
                      min={-50} max={50} step={1}
                      value={edgeVoicePitch}
                      onChange={(e) => setEdgeVoicePitch(Number(e.target.value))}
                      className="w-full h-2 bg-blue-200 rounded-lg appearance-none cursor-pointer slider"
                    />
                  </div>
                  
                  {/* Voice Volume */}
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                      ระดับเสียง: {edgeVoiceVolume}%
                    </label>
                    <input
                      type="range"
                      min={0} max={100} step={1}
                      value={edgeVoiceVolume}
                      onChange={(e) => setEdgeVoiceVolume(Number(e.target.value))}
                      className="w-full h-2 bg-blue-200 rounded-lg appearance-none cursor-pointer slider"
                    />
                  </div>
                  
                  {/* Custom Edge TTS */}
                  <div className="mt-4 space-y-3">
                    <label className="flex items-center">
                      <input
                        type="checkbox"
                        checked={useCustomEdge}
                        onChange={(e) => {
                          setUseCustomEdge(e.target.checked)
                          onSettingsChange?.({ use_custom_edge_tts: e.target.checked })
                        }}
                        className="w-4 h-4 text-blue-600 bg-gray-100 border-gray-300 rounded focus:ring-blue-500"
                      />
                      <span className="ml-3 text-sm">ใช้ Custom Edge TTS Project</span>
                    </label>
                    {useCustomEdge && (
                      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                        <div className="md:col-span-2">
                          <input
                            type="text"
                            placeholder="พาธโครงการ Custom Edge TTS"
                            value={customEdgePath}
                            onChange={(e) => {
                              setCustomEdgePath(e.target.value)
                              onSettingsChange?.({ custom_edge_tts_path: e.target.value })
                            }}
                            className="w-full px-3 py-2 border-2 border-gray-200 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                          />
                        </div>
                        <input
                          type="number"
                          min={1} max={12}
                          value={edgeMaxConcurrent}
                          onChange={(e) => {
                            const v = Math.max(1, Math.min(12, Number(e.target.value) || 6))
                            setEdgeMaxConcurrent(v)
                            onSettingsChange?.({ edge_tts_max_concurrent: String(v) })
                          }}
                          placeholder="Max Concurrent"
                          className="w-full px-3 py-2 border-2 border-gray-200 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                        />
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Advanced Settings Toggle */}
      <div className="text-center">
        <button
          onClick={() => setShowAdvanced(!showAdvanced)}
          className="inline-flex items-center px-6 py-3 border border-transparent text-base font-medium rounded-lg text-white bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition-all duration-200 shadow-lg hover:shadow-xl"
        >
          {showAdvanced ? 'ซ่อนการตั้งค่าขั้นสูง' : 'แสดงการตั้งค่าขั้นสูง'}
          <svg 
            className={`ml-2 w-5 h-5 transform transition-transform duration-200 ${showAdvanced ? 'rotate-180' : ''}`} 
            fill="none" 
            stroke="currentColor" 
            viewBox="0 0 24 24"
          >
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </button>
      </div>

      {/* Advanced Settings Panel */}
      {showAdvanced && (
        <div className="bg-gradient-to-r from-gray-50 to-blue-50 dark:from-gray-800 dark:to-blue-900 rounded-xl p-6 shadow-lg border border-gray-200 dark:border-gray-700">
          <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-4 text-center">
            🔧 การตั้งค่าขั้นสูง
          </h3>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-4">
              <h4 className="font-medium text-gray-900 dark:text-white">การตั้งค่าเสียง</h4>
              <div className="space-y-3">
                <label className="flex items-center">
                  <input type="checkbox" className="w-4 h-4 text-blue-600 rounded focus:ring-blue-500" />
                  <span className="ml-2 text-sm text-gray-700 dark:text-gray-300">ใช้เสียงที่เหมาะสมกับตัวละคร</span>
                </label>
                <label className="flex items-center">
                  <input type="checkbox" className="w-4 h-4 text-blue-600 rounded focus:ring-blue-500" />
                  <span className="ml-2 text-sm text-gray-700 dark:text-gray-300">ปรับความเร็วเสียงอัตโนมัติ</span>
                </label>
              </div>
            </div>
            
            <div className="space-y-4">
              <h4 className="font-medium text-gray-900 dark:text-white">การตั้งค่าการแปล</h4>
              <div className="space-y-3">
                <label className="flex items-center">
                  <input type="checkbox" className="w-4 h-4 text-blue-600 rounded focus:ring-blue-500" />
                  <span className="ml-2 text-sm text-gray-700 dark:text-gray-300">รักษาความหมายเดิม</span>
                </label>
                <label className="flex items-center">
                  <input type="checkbox" className="w-4 h-4 text-blue-600 rounded focus:ring-blue-500" />
                  <span className="ml-2 text-sm text-gray-700 dark:text-gray-300">แปลคำศัพท์เฉพาะ</span>
                </label>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Status Display */}
      <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-lg border border-gray-200 dark:border-gray-700">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white">สถานะระบบ</h3>
          <span className="px-3 py-1 bg-green-100 text-green-800 text-sm font-medium rounded-full dark:bg-green-900 dark:text-green-200">
            พร้อมใช้งาน
          </span>
        </div>
        
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-sm text-gray-600 dark:text-gray-400">Backend Status:</span>
            <span className="text-sm font-medium text-green-600 dark:text-green-400">✅ เชื่อมต่อสำเร็จ</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-sm text-gray-600 dark:text-gray-400">Translation Engine:</span>
            <span className="text-sm font-medium text-blue-600 dark:text-blue-400">🤖 {backend.toUpperCase()}</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-sm text-gray-600 dark:text-gray-400">Target Language:</span>
            <span className="text-sm font-medium text-purple-600 dark:text-purple-400">
              {targetLanguage === 'th' ? '🇹🇭 ไทย' : 
               targetLanguage === 'lo' ? '🇱🇦 ลาว' : 
               targetLanguage === 'en' ? '🇺🇸 English' : 
               targetLanguage === 'zh' ? '🇨🇳 中文' : 
               targetLanguage === 'ja' ? '🇯🇵 日本語' : 
               targetLanguage === 'ko' ? '🇰🇷 한국어' : 
               targetLanguage === 'es' ? '🇪🇸 Español' : 
               targetLanguage === 'fr' ? '🇫🇷 Français' : 
               targetLanguage === 'de' ? '🇩🇪 Deutsch' : targetLanguage}
            </span>
          </div>
        </div>
      </div>
    </div>
    </>
  )
}


