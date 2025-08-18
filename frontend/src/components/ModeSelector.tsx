import React, { useState, useEffect } from 'react';

export interface ModeConfig {
  processingMode: 'enhanced_offline' | 'online';
  
  // ASR Configuration
  asrModel: 'whisper-base' | 'whisper-medium' | 'thonburian' | 'whisper-medium-en';
  
  // Translation Configuration
  translationProvider: 'nllb-local' | 'openrouter-free' | 'gemini' | 'openai' | 'openrouter';
  translationModel?: string;
  
  // TTS Configuration
  ttsProvider: 'edge-tts' | 'edge-rvc' | 'google-cloud';
  ttsVoice?: string;
  
  // RVC Configuration
  enableRVC: boolean;
  rvcModelPath?: string;
  
  // Translation & Adaptation (Online Mode)
  enableAdaptiveTranslation: boolean;
  contentType: 'general' | 'movie' | 'documentary' | 'news' | 'conversation';
  toneStyle: 'formal' | 'natural' | 'casual' | 'dramatic';
  preserveSpeakerStyle: boolean;
  enableLocalization: boolean;
  enableCulturalAdaptation: boolean;
  
  // Multi-speaker TTS
  enableMultiSpeakerTTS: boolean;
  
  // Output Configuration
  subtitleBurnIn: boolean;
  audioMixing: boolean;
}

interface ModeSelectorProps {
  config: ModeConfig;
  onConfigChange: (config: ModeConfig) => void;
  openrouterModels?: any[];
}

const ModeSelector: React.FC<ModeSelectorProps> = ({ config, onConfigChange, openrouterModels = [] }) => {
  const [activeTab, setActiveTab] = useState<'basic' | 'advanced'>('basic');

  const updateConfig = (updates: Partial<ModeConfig>) => {
    onConfigChange({ ...config, ...updates });
  };

  // Free OpenRouter models for Enhanced Offline mode
  const freeModels = [
    { id: 'mistralai/mistral-7b-instruct:free', name: 'Mistral 7B Instruct (Free)' },
    { id: 'meta-llama/llama-3-8b-instruct:free', name: 'Llama 3 8B Instruct (Free)' },
    { id: 'huggingfaceh4/zephyr-7b-beta:free', name: 'Zephyr 7B Beta (Free)' },
    { id: 'openchat/openchat-7b:free', name: 'OpenChat 7B (Free)' },
    { id: 'nousresearch/nous-capybara-7b:free', name: 'Nous Capybara 7B (Free)' }
  ];

  return (
    <div className="bg-white rounded-xl shadow-lg p-6 mb-6">
      <div className="flex items-center mb-6">
        <div className="w-3 h-8 bg-gradient-to-b from-blue-500 to-purple-600 rounded-full mr-4"></div>
        <h2 className="text-2xl font-bold text-gray-800">🎛️ Mode Selection</h2>
      </div>

      {/* Mode Toggle */}
      <div className="mb-6">
        <div className="flex bg-gray-100 p-1 rounded-lg">
          <button
            className={`flex-1 py-3 px-4 rounded-md font-semibold transition-all ${
              config.processingMode === 'enhanced_offline'
                ? 'bg-blue-500 text-white shadow-md'
                : 'text-gray-600 hover:text-gray-800'
            }`}
            onClick={() => updateConfig({ processingMode: 'enhanced_offline' })}
          >
            💻 Enhanced Offline
          </button>
          <button
            className={`flex-1 py-3 px-4 rounded-md font-semibold transition-all ${
              config.processingMode === 'online'
                ? 'bg-green-500 text-white shadow-md'
                : 'text-gray-600 hover:text-gray-800'
            }`}
            onClick={() => updateConfig({ processingMode: 'online' })}
          >
            ☁️ Online Mode
          </button>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="flex mb-6 border-b">
        <button
          className={`py-2 px-4 font-semibold ${
            activeTab === 'basic'
              ? 'border-b-2 border-blue-500 text-blue-600'
              : 'text-gray-600 hover:text-gray-800'
          }`}
          onClick={() => setActiveTab('basic')}
        >
          ⚙️ Basic Settings
        </button>
        <button
          className={`py-2 px-4 font-semibold ${
            activeTab === 'advanced'
              ? 'border-b-2 border-blue-500 text-blue-600'
              : 'text-gray-600 hover:text-gray-800'
          }`}
          onClick={() => setActiveTab('advanced')}
        >
          🔧 Advanced Settings
        </button>
      </div>

      {activeTab === 'basic' && (
        <div className="space-y-6">
          {/* ASR Model Selection */}
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-2">
              🎤 Speech Recognition (ASR) Model
            </label>
            <select
              className="w-full p-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              value={config.asrModel}
              onChange={(e) => updateConfig({ asrModel: e.target.value as any })}
            >
              <option value="whisper-base">Whisper Base (Fast)</option>
              <option value="whisper-medium">Whisper Medium (Balanced)</option>
              <option value="thonburian">Thonburian Whisper (Thai Optimized)</option>
              <option value="whisper-medium-en">Whisper Medium English (English Only)</option>
            </select>
          </div>

          {/* Translation Provider */}
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-2">
              🌐 Translation Provider
            </label>
            {config.processingMode === 'enhanced_offline' ? (
              <select
                className="w-full p-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                value={config.translationProvider}
                onChange={(e) => updateConfig({ translationProvider: e.target.value as any })}
              >
                <option value="nllb-local">NLLB-200 (Local, Free)</option>
                <option value="openrouter-free">OpenRouter (Free Models)</option>
              </select>
            ) : (
              <select
                className="w-full p-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500"
                value={config.translationProvider}
                onChange={(e) => updateConfig({ translationProvider: e.target.value as any })}
              >
                <option value="gemini">Google Gemini</option>
                <option value="openai">OpenAI GPT</option>
                <option value="openrouter">OpenRouter (Premium Models)</option>
              </select>
            )}
          </div>

          {/* Translation Model (for OpenRouter) */}
          {(config.translationProvider === 'openrouter-free' || config.translationProvider === 'openrouter') && (
            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">
                🤖 Translation Model
              </label>
              <select
                className="w-full p-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500"
                value={config.translationModel || ''}
                onChange={(e) => updateConfig({ translationModel: e.target.value })}
              >
                <option value="">Select a model...</option>
                {config.translationProvider === 'openrouter-free' 
                  ? freeModels.map((model) => (
                      <option key={model.id} value={model.id}>{model.name}</option>
                    ))
                  : openrouterModels.map((model: any) => (
                      <option key={model.id} value={model.id}>{model.name}</option>
                    ))
                }
              </select>
            </div>
          )}

          {/* TTS Provider */}
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-2">
              🎵 Text-to-Speech (TTS) Provider
            </label>
            {config.processingMode === 'enhanced_offline' ? (
              <select
                className="w-full p-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                value={config.ttsProvider}
                onChange={(e) => updateConfig({ ttsProvider: e.target.value as any })}
              >
                <option value="edge-tts">Microsoft Edge TTS</option>
                <option value="edge-rvc">Edge TTS + RVC Voice Clone</option>
              </select>
            ) : (
              <select
                className="w-full p-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500"
                value={config.ttsProvider}
                onChange={(e) => updateConfig({ ttsProvider: e.target.value as any })}
              >
                <option value="google-cloud">Google Cloud TTS</option>
                <option value="edge-tts">Microsoft Edge TTS</option>
              </select>
            )}
          </div>

          {/* Voice Selection */}
          {config.ttsProvider !== 'edge-rvc' && (
            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">
                🗣️ Voice Selection
              </label>
              <select
                className="w-full p-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500"
                value={config.ttsVoice || ''}
                onChange={(e) => updateConfig({ ttsVoice: e.target.value })}
              >
                <option value="">Auto Select Voice</option>
                {config.ttsProvider === 'google-cloud' ? (
                  <>
                    <option value="th-TH-Standard-A">Thai Female (Standard)</option>
                    <option value="th-TH-Standard-B">Thai Male (Standard)</option>
                    <option value="th-TH-Wavenet-A">Thai Female (Wavenet)</option>
                    <option value="th-TH-Wavenet-B">Thai Male (Wavenet)</option>
                    <option value="lo-LA-Standard-A">Lao Female (Standard)</option>
                    <option value="lo-LA-Standard-B">Lao Male (Standard)</option>
                  </>
                ) : (
                  <>
                    <option value="th-TH-NiwatNeural">Thai Male (Niwat)</option>
                    <option value="th-TH-PremwadeeNeural">Thai Female (Premwadee)</option>
                    <option value="lo-LA-ChanthavongNeural">Lao Male (Chanthavong)</option>
                    <option value="lo-LA-KeomanyNeural">Lao Female (Keomany)</option>
                    <option value="en-US-JennyNeural">English Female (Jenny)</option>
                    <option value="en-US-GuyNeural">English Male (Guy)</option>
                  </>
                )}
              </select>
            </div>
          )}
        </div>
      )}

      {activeTab === 'advanced' && (
        <div className="space-y-6">
          {/* Translation & Adaptation (Online Mode only) */}
          {config.processingMode === 'online' && (
            <div className="p-4 bg-green-50 rounded-lg border border-green-200">
              <div className="flex items-center mb-3">
                <input
                  type="checkbox"
                  id="enableAdaptiveTranslation"
                  className="mr-2 h-4 w-4 text-green-600 focus:ring-green-500 border-gray-300 rounded"
                  checked={config.enableAdaptiveTranslation}
                  onChange={(e) => updateConfig({ enableAdaptiveTranslation: e.target.checked })}
                />
                <label htmlFor="enableAdaptiveTranslation" className="text-sm font-semibold text-gray-700">
                  🧠 Enable AI Translation & Adaptation
                </label>
              </div>
              
              {config.enableAdaptiveTranslation && (
                <div className="mt-3 space-y-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      🎬 Content Type
                    </label>
                    <select
                      className="w-full p-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-green-500"
                      value={config.contentType}
                      onChange={(e) => updateConfig({ contentType: e.target.value as any })}
                    >
                      <option value="general">General Content</option>
                      <option value="movie">Movie/Drama</option>
                      <option value="documentary">Documentary</option>
                      <option value="news">News</option>
                      <option value="conversation">Casual Conversation</option>
                    </select>
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      🎭 Tone & Style
                    </label>
                    <select
                      className="w-full p-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-green-500"
                      value={config.toneStyle}
                      onChange={(e) => updateConfig({ toneStyle: e.target.value as any })}
                    >
                      <option value="natural">Natural</option>
                      <option value="formal">Formal</option>
                      <option value="casual">Casual</option>
                      <option value="dramatic">Dramatic</option>
                    </select>
                  </div>
                  
                  <div className="space-y-2">
                    <div className="flex items-center">
                      <input
                        type="checkbox"
                        id="preserveSpeakerStyle"
                        className="mr-2 h-4 w-4 text-green-600 focus:ring-green-500 border-gray-300 rounded"
                        checked={config.preserveSpeakerStyle}
                        onChange={(e) => updateConfig({ preserveSpeakerStyle: e.target.checked })}
                      />
                      <label htmlFor="preserveSpeakerStyle" className="text-sm text-gray-700">
                        🗣️ Preserve Speaker Characteristics
                      </label>
                    </div>
                    
                    <div className="flex items-center">
                      <input
                        type="checkbox"
                        id="enableLocalization"
                        className="mr-2 h-4 w-4 text-green-600 focus:ring-green-500 border-gray-300 rounded"
                        checked={config.enableLocalization}
                        onChange={(e) => updateConfig({ enableLocalization: e.target.checked })}
                      />
                      <label htmlFor="enableLocalization" className="text-sm text-gray-700">
                        🌍 Enable Localization
                      </label>
                    </div>
                    
                    <div className="flex items-center">
                      <input
                        type="checkbox"
                        id="enableCulturalAdaptation"
                        className="mr-2 h-4 w-4 text-green-600 focus:ring-green-500 border-gray-300 rounded"
                        checked={config.enableCulturalAdaptation}
                        onChange={(e) => updateConfig({ enableCulturalAdaptation: e.target.checked })}
                      />
                      <label htmlFor="enableCulturalAdaptation" className="text-sm text-gray-700">
                        🏛️ Cultural Adaptation
                      </label>
                    </div>
                  </div>
                  
                  <p className="text-xs text-gray-500">
                    AI will analyze context, adapt expressions culturally, and maintain natural conversation flow
                  </p>
                </div>
              )}
            </div>
          )}

          {/* Multi-Speaker TTS System */}
          <div className="p-4 bg-purple-50 rounded-lg border border-purple-200">
            <div className="flex items-center mb-3">
              <input
                type="checkbox"
                id="enableMultiSpeakerTTS"
                className="mr-2 h-4 w-4 text-purple-600 focus:ring-purple-500 border-gray-300 rounded"
                checked={config.enableMultiSpeakerTTS}
                onChange={(e) => updateConfig({ enableMultiSpeakerTTS: e.target.checked })}
              />
              <label htmlFor="enableMultiSpeakerTTS" className="text-sm font-semibold text-gray-700">
                🎭 Enable Multi-Speaker TTS with Natural Timing
              </label>
            </div>
            
            {config.enableMultiSpeakerTTS && (
              <div className="mt-3 space-y-2">
                <p className="text-sm text-gray-600">
                  • Automatic speaker diarization and gender detection
                </p>
                <p className="text-sm text-gray-600">
                  • Natural speech speed without time-stretching
                </p>
                <p className="text-sm text-gray-600">
                  • Individual voice mapping per speaker
                </p>
                <p className="text-sm text-gray-600">
                  • Timeline-based audio positioning
                </p>
              </div>
            )}
          </div>

          {/* RVC Voice Cloning (Enhanced Offline only) */}
          {config.processingMode === 'enhanced_offline' && (
            <div className="p-4 bg-yellow-50 rounded-lg border border-yellow-200">
              <div className="flex items-center mb-3">
                <input
                  type="checkbox"
                  id="enableRVC"
                  className="mr-2 h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                  checked={config.enableRVC}
                  onChange={(e) => updateConfig({ enableRVC: e.target.checked })}
                />
                <label htmlFor="enableRVC" className="text-sm font-semibold text-gray-700">
                  🎭 Enable RVC Voice Cloning
                </label>
              </div>
              
              {config.enableRVC && (
                <div className="mt-3">
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    RVC Model Path or URL
                  </label>
                  <input
                    type="text"
                    className="w-full p-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-yellow-500"
                    placeholder="https://huggingface.co/model-name or /local/path/to/model.pth"
                    value={config.rvcModelPath || ''}
                    onChange={(e) => updateConfig({ rvcModelPath: e.target.value })}
                  />
                  <p className="text-xs text-gray-500 mt-1">
                    Support HuggingFace links, GitHub releases, or local file paths
                  </p>
                </div>
              )}
            </div>
          )}

          {/* Output Configuration */}
          <div className="p-4 bg-blue-50 rounded-lg border border-blue-200">
            <h4 className="text-sm font-semibold text-gray-700 mb-3">📤 Output Settings</h4>
            
            <div className="space-y-3">
              <div className="flex items-center">
                <input
                  type="checkbox"
                  id="subtitleBurnIn"
                  className="mr-2 h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                  checked={config.subtitleBurnIn}
                  onChange={(e) => updateConfig({ subtitleBurnIn: e.target.checked })}
                />
                <label htmlFor="subtitleBurnIn" className="text-sm text-gray-700">
                  📝 Burn-in Subtitles to Video
                </label>
              </div>
              
              <div className="flex items-center">
                <input
                  type="checkbox"
                  id="audioMixing"
                  className="mr-2 h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                  checked={config.audioMixing}
                  onChange={(e) => updateConfig({ audioMixing: e.target.checked })}
                />
                <label htmlFor="audioMixing" className="text-sm text-gray-700">
                  🎚️ Mix with Original Background Music
                </label>
              </div>
            </div>
          </div>

          {/* Cost Estimation (Online Mode only) */}
          {config.processingMode === 'online' && (
            <div className="p-4 bg-green-50 rounded-lg border border-green-200">
              <h4 className="text-sm font-semibold text-gray-700 mb-2">💰 Estimated Cost</h4>
              <p className="text-sm text-gray-600">
                Estimated cost: <span className="font-bold text-green-600">$0.05 - $0.15</span> per minute
              </p>
              <p className="text-xs text-gray-500 mt-1">
                Actual cost depends on video length, speech density, and selected providers
              </p>
            </div>
          )}
        </div>
      )}

      {/* Mode Description */}
      <div className="mt-6 p-4 bg-gray-50 rounded-lg">
        <h4 className="text-sm font-semibold text-gray-700 mb-2">
          {config.processingMode === 'enhanced_offline' ? '💻 Enhanced Offline Mode' : '☁️ Online Mode'}
        </h4>
        <p className="text-sm text-gray-600">
          {config.processingMode === 'enhanced_offline' 
            ? 'Process videos locally with optional free API calls. Fast, private, and cost-effective with flexible model choices.'
            : 'Use premium cloud services for highest quality translation and natural-sounding voices. Requires internet connection and API costs.'
          }
        </p>
      </div>
    </div>
  );
};

export default ModeSelector;