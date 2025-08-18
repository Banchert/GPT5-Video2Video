import React, { useState, useEffect } from 'react';
import { EnhancedOpenRouterSelector } from './EnhancedOpenRouterSelector';
import RVCManager from './RVCManager';
import SpeakerVoiceMapper from './SpeakerVoiceMapper';
import ThaiASRModelSelector from './ThaiASRModelSelector';
import TranslationModelSelector from './TranslationModelSelector';
import { SpeakerProfile, VoiceMapping } from '../types/video-translation';

interface RVCModel {
  name: string;
  path: string;
}

interface OrganizedSettingsPanelProps {
  onSettingsChange: (settings: Record<string, any>) => void;
  settings: Record<string, any>;
  apiKey?: string;
  onApiKeyChange?: (key: string) => void;
  speakers: SpeakerProfile[];
  voiceMappings: { [speakerId: string]: VoiceMapping };
  onVoiceMappingChange: (speakerId: string, mapping: VoiceMapping) => void;
  onVoiceMappingsUpdate: (mappings: { [speakerId: string]: VoiceMapping }) => void;
  backendBase: string;
}

export const OrganizedSettingsPanel: React.FC<OrganizedSettingsPanelProps> = ({
  onSettingsChange,
  settings,
  apiKey,
  onApiKeyChange,
  speakers,
  voiceMappings,
  onVoiceMappingChange,
  onVoiceMappingsUpdate,
  backendBase,
}) => {
  const [activeSection, setActiveSection] = useState<'basic' | 'advanced' | 'performance' | 'voice' | 'asr'>('basic');
  const [rvcModels, setRvcModels] = useState<RVCModel[]>([]);

  useEffect(() => {
    const fetchRvcModels = async () => {
      try {
        const response = await fetch('/api/rvc/status');
        if (response.ok) {
          const data = await response.json();
          setRvcModels(Object.values(data.models));
        }
      } catch (error) {
        console.error('Failed to fetch RVC models:', error);
      }
    };

    if (settings.tts_engine === 'victor') {
      fetchRvcModels();
    }
  }, [settings.tts_engine]);

  return (
    <div className="organized-settings">
      {/* Settings Navigation */}
      <div className="settings-nav">
        <button 
          className={`settings-nav-tab ${activeSection === 'basic' ? 'active' : ''}`}
          onClick={() => setActiveSection('basic')}
        >
          <span className="nav-icon">🌍</span>
          <span className="nav-label">Basic</span>
        </button>
        
        <button 
          className={`settings-nav-tab ${activeSection === 'advanced' ? 'active' : ''}`}
          onClick={() => setActiveSection('advanced')}
        >
          <span className="nav-icon">⚙️</span>
          <span className="nav-label">Advanced</span>
        </button>
        
        <button 
          className={`settings-nav-tab ${activeSection === 'performance' ? 'active' : ''}`}
          onClick={() => setActiveSection('performance')}
        >
          <span className="nav-icon">🚀</span>
          <span className="nav-label">Performance</span>
        </button>
        
        <button 
          className={`settings-nav-tab ${activeSection === 'voice' ? 'active' : ''}`}
          onClick={() => setActiveSection('voice')}
        >
          <span className="nav-icon">🎤</span>
          <span className="nav-label">Voice Over</span>
        </button>

        <button 
          className={`settings-nav-tab ${activeSection === 'asr' ? 'active' : ''}`}
          onClick={() => setActiveSection('asr')}
        >
          <span className="nav-icon">✍️</span>
          <span className="nav-label">Transcription</span>
        </button>
      </div>

      {/* Settings Content */}
      <div className="settings-content">
        {/* Basic Settings */}
        {activeSection === 'basic' && (
          <div className="settings-section">
            <h3 className="section-title">🌍 Basic Settings</h3>
            
            <div className="setting-group">
              <label className="setting-label">Source Language (Language in the video)</label>
              <select 
                value={settings.source_language}
                onChange={(e) => onSettingsChange({ source_language: e.target.value })}
                className="setting-select"
              >
                <option value="auto">🌐 Auto Detect</option>
                <option value="th">🇹🇭 Thai (ไทย)</option>
                <option value="lo">🇱🇦 Lao (ລາວ)</option>
                <option value="en">🇺🇸 English (ອັງກິດ)</option>
                <option value="zh">🇨🇳 Chinese (ຈີນ)</option>
                <option value="ja">🇯🇵 Japanese (ຍີ່ປຸ່ນ)</option>
                <option value="ko">🇰🇷 Korean (ເກົາຫຼີ)</option>
              </select>
            </div>
            
            <div className="setting-group">
              <label className="setting-label">Target Language (Language to translate to)</label>
              <select 
                value={settings.target_language}
                onChange={(e) => onSettingsChange({ target_language: e.target.value })}
                className="setting-select"
              >
                <option value="lo">🇱🇦 Lao (ລາວ) - Default</option>
                <option value="th">🇹🇭 Thai (ไทย)</option>
                <option value="en">🇺🇸 English (ອັງກິດ)</option>
                <option value="zh">🇨🇳 Chinese (ຈີນ)</option>
                <option value="ja">🇯🇵 Japanese (ຍີ່ປຸ່ນ)</option>
                <option value="ko">🇰🇷 Korean (ເກົາຫຼີ)</option>
                <option value="es">🇪🇸 Spanish (ສະເປນ)</option>
                <option value="fr">🇫🇷 French (ຝຣັ່ງ)</option>
                <option value="de">🇩🇪 German (ເຢຍລະມັນ)</option>
              </select>
            </div>

            <div className="setting-group">
              <label className="setting-label">Translation System</label>
              <select 
                value={settings.translation_backend}
                onChange={(e) => onSettingsChange({ translation_backend: e.target.value })}
                className="setting-select"
              >
                <option value="openai">OpenAI GPT-4</option>
                <option value="gemini">Google Gemini</option>
                <option value="openrouter">OpenRouter</option>
                <option value="offline">Offline (NLLB)</option>
              </select>
            </div>

            {settings.translation_backend === 'offline' && (
              <TranslationModelSelector
                selectedModel={settings.translation_model}
                onChange={(model) => onSettingsChange({ translation_model: model })}
                backendBase={backendBase}
              />
            )}

            {settings.translation_backend === 'openrouter' && (
              <EnhancedOpenRouterSelector
                apiKey={apiKey}
                onApiKeyChange={onApiKeyChange}
                onModelChange={(model) => onSettingsChange({ openrouterModel: model })}
              />
            )}

            {settings.translation_backend !== 'offline' && settings.translation_backend !== 'openrouter' && (
              <div className="setting-group">
                <label className="setting-label">API Key</label>
                <input
                  type="password"
                  value={apiKey || ''}
                  onChange={(e) => onApiKeyChange?.(e.target.value)}
                  placeholder="Enter API Key"
                  className="setting-input"
                />
              </div>
            )}
          </div>
        )}

        {/* Advanced Settings */}
        {activeSection === 'advanced' && (
          <div className="settings-section">
            <h3 className="section-title">⚙️ Advanced Settings</h3>
            
            <div className="setting-group">
              <label className="setting-label">
                <input
                  type="checkbox"
                  checked={settings.diarization === 'true'}
                  onChange={(e) => onSettingsChange({ diarization: String(e.target.checked) })}
                  className="setting-checkbox"
                />
                Separate multiple speakers (Speaker Diarization)
              </label>
              <p className="setting-description">
                Identify and separate the voices of multiple speakers in the video
              </p>
            </div>

            <div className="setting-group">
              <label className="setting-label">
                <input
                  type="checkbox"
                  checked={settings.enable_audio_separation === 'true'}
                  onChange={(e) => onSettingsChange({ enable_audio_separation: String(e.target.checked) })}
                  className="setting-checkbox"
                />
                Separate speech from music
              </label>
              <p className="setting-description">
                Use AI to separate speech from background music
              </p>
            </div>

            <div className="setting-group">
              <label className="setting-label">
                <input
                  type="checkbox"
                  checked={settings.preserve_timing === 'true'}
                  onChange={(e) => onSettingsChange({ preserve_timing: String(e.target.checked) })}
                  className="setting-checkbox"
                />
                Preserve Dubbing Time
              </label>
              <p className="setting-description">
                Keep the dubbing time synchronized with the original video
              </p>
            </div>
          </div>
        )}

        {/* Performance Settings */}
        {activeSection === 'performance' && (
          <div className="settings-section">
            <h3 className="section-title">🚀 Performance Settings</h3>
            
            <div className="setting-group">
              <label className="setting-label">
                <input
                  type="checkbox"
                  checked={settings.fast_mode === 'true'}
                  onChange={(e) => onSettingsChange({ fast_mode: String(e.target.checked) })}
                  className="setting-checkbox"
                />
                Fast Mode
              </label>
              <p className="setting-description">
                Reduce processing time by 50-70% by using a smaller model
              </p>
            </div>

            <div className="setting-group">
              <label className="setting-label">Quality</label>
              <select
                value={settings.quality}
                onChange={(e) => onSettingsChange({ quality: e.target.value })}
                className="setting-select"
              >
                <option value="fast">Fast - Fastest</option>
                <option value="balanced">Balanced - Fast and good quality</option>
                <option value="high">High - Highest quality</option>
              </select>
            </div>

            <div className="setting-group">
              <label className="setting-label">Processing Chunk Size (seconds)</label>
              <select
                value={settings.chunk_seconds}
                onChange={(e) => onSettingsChange({ chunk_seconds: Number(e.target.value) })}
                className="setting-select"
              >
                <option value={60}>60 seconds - Fastest</option>
                <option value={120}>120 seconds - Fast</option>
                <option value={300}>300 seconds - Normal</option>
                <option value={600}>600 seconds - Slow</option>
              </select>
            </div>
          </div>
        )}

        {/* Voice Settings */}
        {activeSection === 'voice' && (
          <div className="settings-section">
            <h3 className="section-title">🎤 Voice Over Settings</h3>
            
            <div className="setting-group">
              <label className="setting-label">TTS Engine</label>
              <select
                value={settings.tts_engine}
                onChange={(e) => onSettingsChange({ tts_engine: e.target.value })}
                className="setting-select"
              >
                <option value="edge_tts">Edge TTS (Microsoft)</option>
                <option value="gemini_tts">Gemini TTS (Google AI)</option>
                <option value="victor">TTS-VICTOR + RVC</option>
              </select>
            </div>

            <div className="setting-group">
              <label className="setting-label">Voice Type</label>
              <select
                value={settings.voice_type}
                onChange={(e) => onSettingsChange({ voice_type: e.target.value })}
                className="setting-select"
              >
                <option value="female">Female (ຜູ້ຍິງ)</option>
                <option value="male">Male (ຜູ້ຊາຍ)</option>
                <option value="multiple">Multiple (ຫຼາຍຄົນ)</option>
              </select>
            </div>

            <div className="setting-group">
              <label className="setting-label">Lao Voice Selection</label>
              <select
                value={settings.lao_voice || 'lo-LA-ChanthavongNeural'}
                onChange={(e) => onSettingsChange({ lao_voice: e.target.value })}
                className="setting-select"
              >
                <option value="lo-LA-ChanthavongNeural">🇱🇦 Chanthavong (ຈັນທະວົງ) - Male</option>
                <option value="lo-LA-KeomanyNeural">🇱🇦 Keomany (ເກົ່າມະນີ) - Female</option>
                <option value="lo-LA-ChanthavongNeural">🇱🇦 Chanthavong (ຈັນທະວົງ) - Male (Default)</option>
              </select>
              <p className="setting-description">
                Select the Lao voice for TTS. Chanthavong is recommended for general use.
              </p>
            </div>

            {settings.tts_engine === 'victor' && (
              <div className="setting-group">
                <label className="setting-label">RVC Model</label>
                <select
                  onChange={(e) => onSettingsChange({ rvc_model: e.target.value })}
                  className="setting-select"
                >
                  {rvcModels.map((model) => (
                    <option key={model.name} value={model.name}>
                      {model.name}
                    </option>
                  ))}
                </select>
              </div>
            )}

            {settings.voice_type === 'multiple' && (
              <div className="setting-group">
                <label className="setting-label">Assign Speaker Voices</label>
                <SpeakerVoiceMapper
                  speakers={speakers}
                  voiceMappings={voiceMappings}
                  ttsProvider={settings.tts_engine}
                  onVoiceMappingChange={onVoiceMappingChange}
                  onVoiceMappingsUpdate={onVoiceMappingsUpdate}
                />
              </div>
            )}
          </div>
        )}

        {/* ASR Settings */}
        {activeSection === 'asr' && (
          <div className="settings-section">
            <h3 className="section-title">✍️ Transcription Model Settings</h3>
            
            <div className="setting-group">
              <ThaiASRModelSelector
                selectedModel={settings.asr_model}
                onChange={(model) => onSettingsChange({ asr_model: model })}
                backendBase={backendBase}
              />
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
