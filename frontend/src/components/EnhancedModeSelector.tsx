import React, { useState, useEffect } from 'react';

export interface WorkflowMode {
  id: 'enhanced_offline' | 'online';
  name: string;
  description: string;
  features: string[];
  recommended_for: string[];
  requirements: string[];
  color: string;
  icon: string;
}

export interface ModeConfiguration {
  // Mode selection
  processingMode: 'enhanced_offline' | 'online';
  
  // ASR Configuration
  asrModel: string;
  enableThaiASR: boolean;
  
  // Translation Configuration (Offline)
  offlineTranslationEngine: 'nllb-local' | 'openrouter-free';
  
  // Translation Configuration (Online)
  onlineTranslationProvider: 'gemini' | 'openai' | 'openrouter';
  enableAdaptiveTranslation: boolean;
  contentType: string;
  toneStyle: string;
  
  // TTS Configuration
  ttsProvider: string;
  enableMultiSpeakerTTS: boolean;
  enableRVCCloning: boolean;
  
  // Output Configuration
  enableAudioSeparation: boolean;
  subtitleBurnIn: boolean;
  audioMixing: boolean;
}

interface EnhancedModeSelectorProps {
  config: ModeConfiguration;
  onChange: (config: ModeConfiguration) => void;
  className?: string;
}

const WORKFLOW_MODES: WorkflowMode[] = [
  {
    id: 'enhanced_offline',
    name: 'Enhanced Offline Mode',
    description: 'การประมวลผลแบบออฟไลน์ด้วยเทคโนโลยีล่าสุด',
    features: [
      'ประมวลผลในเครื่องโดยไม่ต้องใช้อินเทอร์เน็ต',
      'NLLB-200 สำหรับการแปลภาษาท้องถิ่น',
      'Edge TTS + RVC Voice Cloning',
      'Thonburian Whisper สำหรับภาษาไทย',
      'ไม่มีค่าใช้จ่าย API'
    ],
    recommended_for: [
      'การใช้งานส่วนตัว',
      'ข้อมูลที่เป็นความลับ',
      'พื้นที่จำกัดอินเทอร์เน็ต',
      'การประมวลผลขนาดใหญ่'
    ],
    requirements: [
      'RAM อย่างน้อย 8GB',
      'พื้นที่จัดเก็บ 10GB+',
      'GPU (แนะนำ) สำหรับความเร็ว'
    ],
    color: 'blue',
    icon: '🔒'
  },
  {
    id: 'online',
    name: 'Online Mode',
    description: 'บริการคลาวด์พรีเมียมสำหรับคุณภาพสูงสุด',
    features: [
      'Gemini AI / GPT-4 สำหรับการแปลที่ฉลาด',
      'Google Cloud TTS เสียงธรรมชาติ',
      'Cultural Adaptation อัตโนมัติ',
      'Multi-speaker TTS ขั้นสูง',
      'คุณภาพระดับมืออาชีพ'
    ],
    recommended_for: [
      'งานพากย์เสียงมืออาชีพ',
      'เนื้อหาสำหรับการตลาด',
      'การแปลที่ต้องการความแม่นยำสูง',
      'โปรเจ็กต์สำคัญ'
    ],
    requirements: [
      'API Keys (Gemini/OpenAI)',
      'อินเทอร์เน็ตเสถียร',
      'งบประมาณสำหรับ API'
    ],
    color: 'green',
    icon: '☁️'
  }
];

const ASR_MODELS = [
  { id: 'whisper-base', name: 'Whisper Base (เร็ว)', description: 'รวดเร็ว แต่แม่นยำปานกลาง' },
  { id: 'whisper-medium', name: 'Whisper Medium (สมดุล)', description: 'สมดุลระหว่างความเร็วและความแม่นยำ' },
  { id: 'thonburian', name: 'Thonburian Whisper (ไทย)', description: 'เหมาะสำหรับภาษาไทยโดยเฉพาะ' },
  { id: 'whisper-large', name: 'Whisper Large (แม่นยำ)', description: 'แม่นยำสูงสุด แต่ช้า' }
];

const CONTENT_TYPES = [
  { id: 'general', name: 'ทั่วไป', description: 'เนื้อหาทั่วไป' },
  { id: 'movie', name: 'ภาพยนตร์', description: 'หนัง ละคร' },
  { id: 'documentary', name: 'สารคดี', description: 'สารคดี การศึกษา' },
  { id: 'news', name: 'ข่าว', description: 'ข่าวสาร รายงาน' },
  { id: 'conversation', name: 'บทสนทนา', description: 'การสนทนา สัมภาษณ์' }
];

const TONE_STYLES = [
  { id: 'natural', name: 'ธรรมชาติ', description: 'โทนเสียงธรรมชาติ' },
  { id: 'formal', name: 'เป็นทางการ', description: 'โทนเสียงเป็นทางการ' },
  { id: 'casual', name: 'สบาย ๆ', description: 'โทนเสียงสบาย ๆ' },
  { id: 'dramatic', name: 'ดราม่า', description: 'โทนเสียงดราม่า' }
];

export default function EnhancedModeSelector({ config, onChange, className = '' }: EnhancedModeSelectorProps) {
  const [selectedMode, setSelectedMode] = useState<WorkflowMode>(
    WORKFLOW_MODES.find(m => m.id === config.processingMode) || WORKFLOW_MODES[0]
  );

  const handleModeChange = (mode: WorkflowMode) => {
    setSelectedMode(mode);
    const newConfig = { 
      ...config, 
      processingMode: mode.id,
      // Reset configuration based on mode
      ...(mode.id === 'enhanced_offline' ? {
        offlineTranslationEngine: 'nllb-local',
        ttsProvider: 'edge-tts',
        enableAdaptiveTranslation: false
      } : {
        onlineTranslationProvider: 'gemini',
        ttsProvider: 'google-cloud',
        enableAdaptiveTranslation: true
      })
    };
    onChange(newConfig as any);
  };

  const handleConfigChange = (key: keyof ModeConfiguration, value: any) => {
    onChange({ ...config, [key]: value });
  };

  return (
    <div className={`space-y-6 ${className}`}>
      {/* Mode Selection Cards */}
      <div className="grid md:grid-cols-2 gap-6">
        {WORKFLOW_MODES.map((mode) => (
          <div
            key={mode.id}
            className={`relative p-6 rounded-xl border-2 cursor-pointer transition-all duration-200 ${
              selectedMode.id === mode.id
                ? `border-${mode.color}-500 bg-${mode.color}-50 shadow-lg`
                : 'border-gray-200 hover:border-gray-300 hover:shadow-md'
            }`}
            onClick={() => handleModeChange(mode)}
          >
            <div className="flex items-start space-x-4">
              <div className="text-3xl">{mode.icon}</div>
              <div className="flex-1">
                <h3 className="text-lg font-semibold text-gray-900 mb-2">
                  {mode.name}
                </h3>
                <p className="text-sm text-gray-600 mb-4">
                  {mode.description}
                </p>
                
                {/* Features */}
                <div className="mb-4">
                  <h4 className="text-sm font-medium text-gray-700 mb-2">คุณสมบัติ:</h4>
                  <ul className="text-xs text-gray-600 space-y-1">
                    {mode.features.map((feature, idx) => (
                      <li key={idx} className="flex items-center">
                        <span className="w-1.5 h-1.5 bg-green-400 rounded-full mr-2"></span>
                        {feature}
                      </li>
                    ))}
                  </ul>
                </div>

                {/* Recommended for */}
                <div className="mb-4">
                  <h4 className="text-sm font-medium text-gray-700 mb-2">เหมาะสำหรับ:</h4>
                  <ul className="text-xs text-gray-600 space-y-1">
                    {mode.recommended_for.map((item, idx) => (
                      <li key={idx} className="flex items-center">
                        <span className="w-1.5 h-1.5 bg-blue-400 rounded-full mr-2"></span>
                        {item}
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>

            {selectedMode.id === mode.id && (
              <div className="absolute top-4 right-4">
                <div className={`w-6 h-6 bg-${mode.color}-500 rounded-full flex items-center justify-center`}>
                  <svg className="w-4 h-4 text-white" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                  </svg>
                </div>
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Mode-specific Configuration */}
      <div className="bg-gray-50 rounded-lg p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          การตั้งค่า {selectedMode.name}
        </h3>

        <div className="space-y-6">
          {/* ASR Configuration */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              โมเดล ASR (Speech Recognition)
            </label>
            <select
              value={config.asrModel}
              onChange={(e) => handleConfigChange('asrModel', e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              {ASR_MODELS.map((model) => (
                <option key={model.id} value={model.id}>
                  {model.name} - {model.description}
                </option>
              ))}
            </select>
          </div>

          {/* Offline Mode Configuration */}
          {selectedMode.id === 'enhanced_offline' && (
            <>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Translation Engine
                </label>
                <select
                  value={config.offlineTranslationEngine}
                  onChange={(e) => handleConfigChange('offlineTranslationEngine', e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="nllb-local">NLLB-200 (ประมวลผลในเครื่อง)</option>
                  <option value="openrouter-free">OpenRouter (โมเดลฟรี)</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  TTS Provider
                </label>
                <select
                  value={config.ttsProvider}
                  onChange={(e) => handleConfigChange('ttsProvider', e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="edge-tts">Microsoft Edge TTS</option>
                  <option value="edge-rvc">Edge TTS + RVC Voice Clone</option>
                  <option value="victor">TTS-VICTOR Enhanced</option>
                </select>
              </div>
            </>
          )}

          {/* Online Mode Configuration */}
          {selectedMode.id === 'online' && (
            <>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Translation Provider
                </label>
                <select
                  value={config.onlineTranslationProvider}
                  onChange={(e) => handleConfigChange('onlineTranslationProvider', e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-green-500"
                >
                  <option value="gemini">Google Gemini AI</option>
                  <option value="openai">OpenAI GPT</option>
                  <option value="openrouter">OpenRouter (Premium Models)</option>
                </select>
              </div>

              <div>
                <label className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    checked={config.enableAdaptiveTranslation}
                    onChange={(e) => handleConfigChange('enableAdaptiveTranslation', e.target.checked)}
                    className="rounded border-gray-300 text-green-600 focus:ring-green-500"
                  />
                  <span className="text-sm text-gray-700">เปิดใช้ AI Adaptive Translation</span>
                </label>
                <p className="text-xs text-gray-500 mt-1">ปรับแต่งการแปลตามบริบทและวัฒนธรรม</p>
              </div>

              {config.enableAdaptiveTranslation && (
                <>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      ประเภทเนื้อหา
                    </label>
                    <select
                      value={config.contentType}
                      onChange={(e) => handleConfigChange('contentType', e.target.value)}
                      className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-green-500"
                    >
                      {CONTENT_TYPES.map((type) => (
                        <option key={type.id} value={type.id}>
                          {type.name} - {type.description}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      โทนเสียง
                    </label>
                    <select
                      value={config.toneStyle}
                      onChange={(e) => handleConfigChange('toneStyle', e.target.value)}
                      className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-green-500"
                    >
                      {TONE_STYLES.map((style) => (
                        <option key={style.id} value={style.id}>
                          {style.name} - {style.description}
                        </option>
                      ))}
                    </select>
                  </div>
                </>
              )}

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  TTS Provider
                </label>
                <select
                  value={config.ttsProvider}
                  onChange={(e) => handleConfigChange('ttsProvider', e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-green-500"
                >
                  <option value="google-cloud">Google Cloud TTS</option>
                  <option value="edge-tts">Microsoft Edge TTS</option>
                  <option value="gemini-tts">Gemini AI TTS</option>
                </select>
              </div>
            </>
          )}

          {/* Common Advanced Options */}
          <div className="border-t pt-4">
            <h4 className="text-md font-medium text-gray-700 mb-3">ตัวเลือกขั้นสูง</h4>
            
            <div className="space-y-3">
              <label className="flex items-center space-x-2">
                <input
                  type="checkbox"
                  checked={config.enableMultiSpeakerTTS}
                  onChange={(e) => handleConfigChange('enableMultiSpeakerTTS', e.target.checked)}
                  className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                />
                <span className="text-sm text-gray-700">Multi-Speaker TTS (แยกเสียงตัวละคร)</span>
              </label>

              <label className="flex items-center space-x-2">
                <input
                  type="checkbox"
                  checked={config.enableAudioSeparation}
                  onChange={(e) => handleConfigChange('enableAudioSeparation', e.target.checked)}
                  className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                />
                <span className="text-sm text-gray-700">แยกเสียงประกอบและเสียงพูด</span>
              </label>

              <label className="flex items-center space-x-2">
                <input
                  type="checkbox"
                  checked={config.enableRVCCloning}
                  onChange={(e) => handleConfigChange('enableRVCCloning', e.target.checked)}
                  className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                />
                <span className="text-sm text-gray-700">RVC Voice Cloning</span>
              </label>

              <label className="flex items-center space-x-2">
                <input
                  type="checkbox"
                  checked={config.subtitleBurnIn}
                  onChange={(e) => handleConfigChange('subtitleBurnIn', e.target.checked)}
                  className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                />
                <span className="text-sm text-gray-700">เขียนซับไตเติลลงในวิดีโอ</span>
              </label>

              <label className="flex items-center space-x-2">
                <input
                  type="checkbox"
                  checked={config.audioMixing}
                  onChange={(e) => handleConfigChange('audioMixing', e.target.checked)}
                  className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                />
                <span className="text-sm text-gray-700">ผสมเสียงกับดนตรีต้นฉบับ</span>
              </label>
            </div>
          </div>
        </div>
      </div>

      {/* Mode Requirements Display */}
      <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
        <h4 className="text-sm font-medium text-yellow-800 mb-2">
          ข้อกำหนดสำหรับ {selectedMode.name}:
        </h4>
        <ul className="text-sm text-yellow-700 space-y-1">
          {selectedMode.requirements.map((req, idx) => (
            <li key={idx} className="flex items-center">
              <span className="w-1.5 h-1.5 bg-yellow-500 rounded-full mr-2"></span>
              {req}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}