import React, { useState, useEffect } from 'react';

interface TranslationModelSelectorProps {
  selectedModel: string;
  onChange: (model: string) => void;
  disabled?: boolean;
  backendBase: string;
}

const translationModels = [
  { 
    id: 'facebook/nllb-200-distilled-600M', 
    name: 'NLLB-200 Distilled 600M', 
    description: 'โมเดลแปลภาษาคุณภาพสูงจาก Meta (ขนาดเล็ก)',
    size: '~2.4GB'
  },
  { 
    id: 'facebook/nllb-200-1.3B', 
    name: 'NLLB-200 1.3B', 
    description: 'โมเดลแปลภาษาคุณภาพสูงจาก Meta (ขนาดกลาง)',
    size: '~5.2GB'
  },
];

type ModelStatus = 'not_downloaded' | 'downloading' | 'downloaded' | 'failed';

interface ModelState {
  status: ModelStatus;
  progress?: number;
}

export default function TranslationModelSelector({ selectedModel, onChange, disabled = false, backendBase }: TranslationModelSelectorProps) {
  const [modelStates, setModelStates] = useState<Record<string, ModelState>>({});

  const fetchModelStatuses = async () => {
    try {
      const response = await fetch(`${backendBase}/api/model/available-models`);
      const data = await response.json();
      const newStates: Record<string, ModelState> = {};
      data.models.forEach((model: any) => {
        if (translationModels.some(tm => tm.id === model.id)) {
          newStates[model.id] = { status: model.status };
        }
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
      // We use the same download endpoint, the backend can handle different model types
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
    <div className="translation-model-selector">
      <label className="block text-sm font-medium text-gray-700 mb-2">
        📦 โมเดลแปลภาษา Offline (Offline Translation Model)
      </label>
      <div className="space-y-2">
        {translationModels.map((model) => (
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
                name="translation-model"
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
        <strong>💡 คำแนะนำ:</strong> {translationModels.find(m => m.id === selectedModel)?.description || 
        'เลือกโมเดลแปลภาษาที่ต้องการ'}
      </div>
    </div>
  );
}
