import React, { useState } from 'react';

interface SettingsPanelProps {
  apiKey?: string;
  onApiKeyChange?: (key: string) => void;
  processingMode: 'online' | 'offline';
  onProcessingModeChange: (mode: 'online' | 'offline') => void;
  onSettingsChange?: (settings: Record<string, any>) => void;
}

export const SettingsPanel: React.FC<SettingsPanelProps> = ({
  apiKey,
  onApiKeyChange,
  processingMode,
  onProcessingModeChange,
  onSettingsChange
}) => {
  const [openaiKey, setOpenaiKey] = useState('');
  const [openrouterKey, setOpenrouterKey] = useState('');
  const [geminiKey, setGeminiKey] = useState('');
  const [selectedProvider, setSelectedProvider] = useState<'openai' | 'openrouter' | 'gemini'>('openai');

  const handleProviderChange = (provider: 'openai' | 'openrouter' | 'gemini') => {
    setSelectedProvider(provider);
    let keyToUse = '';
    
    switch (provider) {
      case 'openai':
        keyToUse = openaiKey;
        break;
      case 'openrouter':
        keyToUse = openrouterKey;
        break;
      case 'gemini':
        keyToUse = geminiKey;
        break;
    }
    
    onApiKeyChange?.(keyToUse);
    onSettingsChange?.({ translation_backend: provider });
  };

  const handleKeyChange = (key: string) => {
    switch (selectedProvider) {
      case 'openai':
        setOpenaiKey(key);
        break;
      case 'openrouter':
        setOpenrouterKey(key);
        break;
      case 'gemini':
        setGeminiKey(key);
        break;
    }
    onApiKeyChange?.(key);
  };

  const getCurrentKey = () => {
    switch (selectedProvider) {
      case 'openai':
        return openaiKey;
      case 'openrouter':
        return openrouterKey;
      case 'gemini':
        return geminiKey;
      default:
        return '';
    }
  };

  return (
    <div style={{
      background: 'white',
      borderRadius: '0.75rem',
      boxShadow: '0 10px 25px rgba(0,0,0,0.1)',
      padding: '1.5rem',
      marginBottom: '1.5rem'
    }}>
      <h2 style={{ 
        fontSize: '1.5rem', 
        fontWeight: '600', 
        marginBottom: '1.5rem',
        color: '#1f2937',
        margin: '0 0 1.5rem 0',
        display: 'flex',
        alignItems: 'center',
        gap: '0.5rem'
      }}>
        ⚙️ การตั้งค่าระบบ
      </h2>

      {/* Processing Mode Selection */}
      <div style={{ marginBottom: '2rem' }}>
        <h3 style={{ 
          fontSize: '1.125rem', 
          fontWeight: '600', 
          marginBottom: '1rem',
          color: '#374151',
          margin: '0 0 1rem 0'
        }}>
          🔄 โหมดการทำงาน
        </h3>
        <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '0.75rem' }}>
          <button
            onClick={() => onProcessingModeChange('online')}
            style={{
              flex: '1',
              padding: '0.75rem 1rem',
              borderRadius: '0.5rem',
              border: '2px solid',
              borderColor: processingMode === 'online' ? '#3b82f6' : '#e5e7eb',
              background: processingMode === 'online' ? '#3b82f6' : 'white',
              color: processingMode === 'online' ? 'white' : '#374151',
              cursor: 'pointer',
              transition: 'all 0.2s ease',
              fontWeight: '500',
              fontSize: '0.875rem'
            }}
          >
            🌐 Online (API)
          </button>
          <button
            onClick={() => onProcessingModeChange('offline')}
            style={{
              flex: '1',
              padding: '0.75rem 1rem',
              borderRadius: '0.5rem',
              border: '2px solid',
              borderColor: processingMode === 'offline' ? '#10b981' : '#e5e7eb',
              background: processingMode === 'offline' ? '#10b981' : 'white',
              color: processingMode === 'offline' ? 'white' : '#374151',
              cursor: 'pointer',
              transition: 'all 0.2s ease',
              fontWeight: '500',
              fontSize: '0.875rem'
            }}
          >
            💻 Offline (Local)
          </button>
        </div>
        <p style={{ 
          fontSize: '0.75rem', 
          color: '#6b7280', 
          margin: 0,
          padding: '0.5rem',
          background: '#f9fafb',
          borderRadius: '0.375rem'
        }}>
          {processingMode === 'online' 
            ? '🌐 ใช้ API ออนไลน์ (ต้องมี API Key) - คุณภาพสูง, รวดเร็ว'
            : '💻 ใช้โมเดลบนเครื่อง (ไม่ต้อง API Key) - ฟรี, ช้ากว่า, ต้องดาวน์โหลดโมเดล'
          }
        </p>
      </div>

      {/* API Provider Selection - Only show when online mode */}
      {processingMode === 'online' && (
        <div style={{ marginBottom: '2rem' }}>
          <h3 style={{ 
            fontSize: '1.125rem', 
            fontWeight: '600', 
            marginBottom: '1rem',
            color: '#374151',
            margin: '0 0 1rem 0'
          }}>
            🏢 เลือกผู้ให้บริการ API
          </h3>
          
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '0.5rem', marginBottom: '1rem' }}>
            <button
              onClick={() => handleProviderChange('openai')}
              style={{
                padding: '0.75rem',
                borderRadius: '0.5rem',
                border: '2px solid',
                borderColor: selectedProvider === 'openai' ? '#3b82f6' : '#e5e7eb',
                background: selectedProvider === 'openai' ? '#eff6ff' : 'white',
                color: selectedProvider === 'openai' ? '#1d4ed8' : '#374151',
                cursor: 'pointer',
                transition: 'all 0.2s ease',
                fontWeight: '500',
                fontSize: '0.875rem',
                textAlign: 'center'
              }}
            >
              🤖 OpenAI
            </button>
            <button
              onClick={() => handleProviderChange('openrouter')}
              style={{
                padding: '0.75rem',
                borderRadius: '0.5rem',
                border: '2px solid',
                borderColor: selectedProvider === 'openrouter' ? '#8b5cf6' : '#e5e7eb',
                background: selectedProvider === 'openrouter' ? '#f3e8ff' : 'white',
                color: selectedProvider === 'openrouter' ? '#7c3aed' : '#374151',
                cursor: 'pointer',
                transition: 'all 0.2s ease',
                fontWeight: '500',
                fontSize: '0.875rem',
                textAlign: 'center'
              }}
            >
              🔀 OpenRouter
            </button>
            <button
              onClick={() => handleProviderChange('gemini')}
              style={{
                padding: '0.75rem',
                borderRadius: '0.5rem',
                border: '2px solid',
                borderColor: selectedProvider === 'gemini' ? '#10b981' : '#e5e7eb',
                background: selectedProvider === 'gemini' ? '#ecfdf5' : 'white',
                color: selectedProvider === 'gemini' ? '#059669' : '#374151',
                cursor: 'pointer',
                transition: 'all 0.2s ease',
                fontWeight: '500',
                fontSize: '0.875rem',
                textAlign: 'center'
              }}
            >
              💎 Gemini
            </button>
          </div>

          {/* Provider Description */}
          <div style={{ 
            padding: '0.75rem',
            background: '#f9fafb',
            borderRadius: '0.5rem',
            marginBottom: '1rem'
          }}>
            <p style={{ fontSize: '0.75rem', color: '#374151', margin: 0 }}>
              {selectedProvider === 'openai' && '🤖 OpenAI: GPT-4, GPT-3.5 - คุณภาพสูง, แม่นยำ'}
              {selectedProvider === 'openrouter' && '🔀 OpenRouter: หลายโมเดล, ราคาถูก - Claude, Llama, Mistral'}
              {selectedProvider === 'gemini' && '💎 Google Gemini: ฟรี, รองรับ context ยาว - เหมาะสำหรับวิดีโอยาว'}
            </p>
          </div>
        </div>
      )}

      {/* API Key Input - Only show when online mode */}
      {processingMode === 'online' && (
        <div style={{ marginBottom: '1.5rem' }}>
          <h3 style={{ 
            fontSize: '1.125rem', 
            fontWeight: '600', 
            marginBottom: '1rem',
            color: '#374151',
            margin: '0 0 1rem 0'
          }}>
            🔑 API Key สำหรับ {selectedProvider.charAt(0).toUpperCase() + selectedProvider.slice(1)}
          </h3>
          
          <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
            <input
              type="password"
              placeholder={`ใส่ ${selectedProvider.toUpperCase()} API Key`}
              value={getCurrentKey()}
              onChange={(e) => handleKeyChange(e.target.value)}
              style={{
                flex: '1',
                minWidth: '250px',
                padding: '0.75rem',
                border: '2px solid #e5e7eb',
                borderRadius: '0.5rem',
                fontSize: '0.875rem',
                outline: 'none',
                transition: 'border-color 0.2s ease',
                background: '#fafafa'
              }}
              onFocus={(e) => {
                e.target.style.borderColor = '#3b82f6';
                e.target.style.background = 'white';
              }}
              onBlur={(e) => {
                e.target.style.borderColor = '#e5e7eb';
                e.target.style.background = '#fafafa';
              }}
            />
            <button
              onClick={() => handleKeyChange('')}
              style={{
                padding: '0.75rem 1rem',
                background: '#ef4444',
                color: 'white',
                border: 'none',
                borderRadius: '0.5rem',
                cursor: 'pointer',
                transition: 'background-color 0.2s ease',
                fontWeight: '500',
                fontSize: '0.875rem'
              }}
              onMouseEnter={(e) => e.currentTarget.style.background = '#dc2626'}
              onMouseLeave={(e) => e.currentTarget.style.background = '#ef4444'}
            >
              🗑️ ล้าง
            </button>
          </div>

          {/* API Key Help */}
          <div style={{ 
            marginTop: '0.75rem',
            padding: '0.75rem',
            background: '#fef3c7',
            border: '1px solid #f59e0b',
            borderRadius: '0.5rem'
          }}>
            <p style={{ fontSize: '0.75rem', color: '#92400e', margin: 0 }}>
              💡 <strong>วิธีรับ API Key:</strong>
            </p>
            <ul style={{ fontSize: '0.75rem', color: '#92400e', margin: '0.25rem 0 0 1rem', paddingLeft: '0' }}>
              {selectedProvider === 'openai' && (
                <li>• ไปที่ <a href="https://platform.openai.com/api-keys" target="_blank" rel="noopener noreferrer" style={{ color: '#1d4ed8' }}>OpenAI API Keys</a></li>
              )}
              {selectedProvider === 'openrouter' && (
                <li>• ไปที่ <a href="https://openrouter.ai/keys" target="_blank" rel="noopener noreferrer" style={{ color: '#7c3aed' }}>OpenRouter Keys</a></li>
              )}
              {selectedProvider === 'gemini' && (
                <li>• ไปที่ <a href="https://aistudio.google.com/app/apikey" target="_blank" rel="noopener noreferrer" style={{ color: '#059669' }}>Google AI Studio</a></li>
              )}
            </ul>
          </div>
        </div>
      )}

      {/* Offline Settings - Only show when offline mode */}
      {processingMode === 'offline' && (
        <div style={{ marginBottom: '1.5rem' }}>
          <h3 style={{ 
            fontSize: '1.125rem', 
            fontWeight: '600', 
            marginBottom: '1rem',
            color: '#374151',
            margin: '0 0 1rem 0'
          }}>
            💻 การตั้งค่าโหมดออฟไลน์
          </h3>
          
          <div style={{ 
            padding: '1rem',
            background: '#f0f9ff',
            border: '1px solid #0284c7',
            borderRadius: '0.5rem',
            marginBottom: '1rem'
          }}>
            <p style={{ fontSize: '0.875rem', color: '#0c4a6e', margin: '0 0 0.5rem 0', fontWeight: '500' }}>
              📦 สถานะโมเดลในเครื่อง:
            </p>
            <ul style={{ fontSize: '0.75rem', color: '#0c4a6e', margin: 0, paddingLeft: '1rem' }}>
              <li>🎯 ASR (Speech Recognition): Whisper Medium (ดาวน์โหลดอัตโนมัติ)</li>
              <li>🌐 Translation: Local LLM (ต้องดาวน์โหลดแยก)</li>
              <li>🎤 TTS (Text-to-Speech): Edge TTS (ใช้งานได้ทันที)</li>
            </ul>
          </div>

          <button
            style={{
              width: '100%',
              padding: '0.75rem',
              background: '#059669',
              color: 'white',
              border: 'none',
              borderRadius: '0.5rem',
              cursor: 'pointer',
              transition: 'background-color 0.2s ease',
              fontWeight: '500',
              fontSize: '0.875rem'
            }}
            onMouseEnter={(e) => e.currentTarget.style.background = '#047857'}
            onMouseLeave={(e) => e.currentTarget.style.background = '#059669'}
          >
            📥 ดาวน์โหลดโมเดลออฟไลน์
          </button>
        </div>
      )}

      {/* Status Indicator */}
      <div style={{ 
        padding: '0.75rem',
        background: processingMode === 'online' 
          ? (getCurrentKey() ? '#dcfce7' : '#fef2f2')
          : '#f0f9ff',
        border: `1px solid ${processingMode === 'online' 
          ? (getCurrentKey() ? '#16a34a' : '#ef4444')
          : '#0284c7'}`,
        borderRadius: '0.5rem',
        textAlign: 'center'
      }}>
        <p style={{ 
          fontSize: '0.875rem', 
          fontWeight: '500',
          color: processingMode === 'online' 
            ? (getCurrentKey() ? '#15803d' : '#dc2626')
            : '#0c4a6e',
          margin: 0 
        }}>
          {processingMode === 'online' 
            ? (getCurrentKey() ? '✅ พร้อมใช้งาน (Online)' : '⚠️ ต้องใส่ API Key')
            : '✅ พร้อมใช้งาน (Offline)'
          }
        </p>
      </div>
    </div>
  );
};