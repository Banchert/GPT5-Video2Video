import React, { useState, useEffect } from 'react';

interface ThaiASRModelSelectorProps {
  selectedModel: string;
  onChange: (model: string) => void;
  disabled?: boolean;
  backendBase: string;
}

const thaiASRModels = [
  { 
    id: 'whisper-standard', 
    name: 'Whisper Standard', 
    description: 'โมเดลถอดเสียง Whisper มาตรฐาน (รองรับหลายภาษา)',
    size: '~150MB'
  },
  { 
    id: 'thonburian-whisper', 
    name: 'Thonburian Whisper', 
    description: 'โมเดลถอดเสียงภาษาไทยที่ปรับแต่งเฉพาะ (ความแม่นยำสูง)',
    size: '~1.4GB'
  },
  { 
    id: 'whisper-base', 
    name: 'Whisper Base', 
    description: 'โมเดลถอดเสียงพื้นฐาน (ขนาดเล็ก ความแม่นยำปานกลาง)',
    size: '~140MB'
  },
  { 
    id: 'whisper-small', 
    name: 'Whisper Small', 
    description: 'โมเดลถอดเสียงขนาดเล็ก (สมดุลระหว่างความเร็วและความแม่นยำ)',
    size: '~240MB'
  },
  { 
    id: 'whisper-medium', 
    name: 'Whisper Medium', 
    description: 'โมเดลถอดเสียงขนาดกลาง (ความแม่นยำสูง)',
    size: '~770MB'
  }
];

type ModelStatus = 'not_downloaded' | 'downloading' | 'downloaded' | 'failed';

interface ModelState {
  status: ModelStatus;
  progress?: number;
}

export default function ThaiASRModelSelector({ selectedModel, onChange, disabled = false, backendBase }: ThaiASRModelSelectorProps) {
  const [modelStates, setModelStates] = useState<Record<string, ModelState>>({});

  const fetchModelStatuses = async () => {
    try {
      const response = await fetch(`${backendBase}/api/model/available-models`);
      const data = await response.json();
      const newStates: Record<string, ModelState> = {};
      data.models.forEach((model: any) => {
        newStates[model.id] = { status: model.status };
      });
      setModelStates(newStates);
    } catch (error) {
      console.error('Failed to fetch model statuses:', error);
    }
  };

  useEffect(() => {
    fetchModelStatuses();
  }, []);

  const downloadModel = async (modelId: string) => {
    setModelStates(prev => ({ ...prev, [modelId]: { status: 'downloading', progress: 0 } }));

    try {
      await fetch(`${backendBase}/api/model/download-model`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ model_id: modelId })
      });

      const progressInterval = setInterval(async () => {
        try {
          const res = await fetch(`${backendBase}/api/model/model-download-status/${modelId}`);
          const data = await res.json();
          if (data.status === 'completed') {
            clearInterval(progressInterval);
            setModelStates(prev => ({ ...prev, [modelId]: { status: 'downloaded' } }));
          } else if (data.status === 'downloading') {
            setModelStates(prev => ({ ...prev, [modelId]: { status: 'downloading', progress: data.progress } }));
          } else if (data.status === 'failed') {
            clearInterval(progressInterval);
            setModelStates(prev => ({ ...prev, [modelId]: { status: 'failed' } }));
          }
        } catch (e) {
          console.error('Progress check failed:', e);
        }
      }, 1000);
    } catch (error) {
      console.error('Download start failed:', error);
      setModelStates(prev => ({ ...prev, [modelId]: { status: 'failed' } }));
    }
  };

  const renderModelStatus = (modelId: string) => {
    const state = modelStates[modelId];
    if (!state || state.status === 'not_downloaded') {
      return (
        <button
          onClick={() => downloadModel(modelId)}
          className="text-xs bg-blue-500 text-white px-2 py-1 rounded hover:bg-blue-600"
          disabled={disabled}
        >
          ⬇️ ดาวน์โหลด
        </button>
      );
    }
    switch (state.status) {
      case 'downloading':
        return <span className="text-xs text-blue-600">⏳ กำลังดาวน์โหลด... {state.progress?.toFixed(0) || 0}%</span>;
      case 'downloaded':
        return <span className="text-xs text-green-600">✅ พร้อมใช้งาน</span>;
      case 'failed':
        return <span className="text-xs text-red-600">❌ ล้มเหลว</span>;
      default:
        return null;
    }
  };

  return (
    <div className="thai-asr-model-selector">
      <label className="block text-sm font-medium text-gray-700 mb-2">
        🎤 โมเดลถอดเสียงภาษาไทย (Thai ASR Model)
      </label>
      <div className="space-y-2">
        {thaiASRModels.map((model) => (
          <div
            key={model.id}
            className={`flex items-center justify-between p-3 border rounded-lg cursor-pointer transition-all ${
              selectedModel === model.id ? 'border-blue-500 bg-blue-50' : 'border-gray-300 bg-white'
            }`}
            onClick={() => !disabled && onChange(model.id)}
          >
            <div className="flex items-center">
              <input
                type="radio"
                id={model.id}
                name="thai-asr-model"
                value={model.id}
                checked={selectedModel === model.id}
                onChange={() => onChange(model.id)}
                disabled={disabled}
                className="h-4 w-4 text-blue-600 border-gray-300 focus:ring-blue-500"
              />
              <label htmlFor={model.id} className="ml-3 block text-sm font-medium text-gray-800">
                {model.name} <span className="text-gray-500">({model.size})</span>
              </label>
            </div>
            {renderModelStatus(model.id)}
          </div>
        ))}
      </div>
      <div className="mt-2 text-sm text-gray-600 bg-gray-50 p-2 rounded-md">
        <strong>💡 คำแนะนำ:</strong> {thaiASRModels.find(m => m.id === selectedModel)?.description || 
        'เลือกโมเดลถอดเสียงภาษาไทยที่เหมาะสมกับความต้องการของคุณ'}
      </div>
    </div>
  );
}
