import React, { useState } from 'react'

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

  return (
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
                    onSettingsChange?.({ enable_diarization: e.target.checked })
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
  )
}


