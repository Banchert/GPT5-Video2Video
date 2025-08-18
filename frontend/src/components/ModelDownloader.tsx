import { useState, useEffect } from 'react';

interface ModelDownloaderProps {
  backendBase: string;
}

interface ModelInfo {
  id: string;
  name: string;
  description: string;
  size: string;
  priority: 'high' | 'medium' | 'low';
  category: 'asr' | 'translation' | 'audio';
  status: 'downloaded' | 'not_downloaded' | 'downloading' | 'failed';
  size_mb: number;
}

export default function ModelDownloader({ backendBase }: ModelDownloaderProps) {
  const [isDownloading, setIsDownloading] = useState<Record<string, boolean>>({});
  const [downloadStatus, setDownloadStatus] = useState<Record<string, string>>({});
  const [isDownloadingAll, setIsDownloadingAll] = useState(false);
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [loading, setLoading] = useState(true);

  // Fetch model status from backend API
  const fetchModelStatus = async () => {
    try {
      setLoading(true);
      const response = await fetch(`${backendBase}/api/model/available-models`);
      const data = await response.json();
      
      // Map backend data to our interface with additional info
      const modelInfo: Record<string, Partial<ModelInfo>> = {
        'whisper-standard': {
          description: 'โมเดลถอดเสียงมาตรฐาน (ขนาดเล็ก ความเร็วสูง)',
          priority: 'medium',
          category: 'asr'
        },
        'thonburian-whisper': {
          description: 'โมเดลถอดเสียงภาษาไทยที่ปรับแต่งเฉพาะ (ความแม่นยำสูง)',
          priority: 'high',
          category: 'asr'
        },
        'whisper-base': {
          description: 'โมเดลถอดเสียงพื้นฐาน (ขนาดเล็ก ความแม่นยำปานกลาง)',
          priority: 'medium',
          category: 'asr'
        },
        'whisper-small': {
          description: 'โมเดลถอดเสียงขนาดเล็ก (สมดุลระหว่างความเร็วและความแม่นยำ)',
          priority: 'medium',
          category: 'asr'
        },
        'whisper-medium': {
          description: 'โมเดลถอดเสียงขนาดกลาง (ความแม่นยำสูง)',
          priority: 'low',
          category: 'asr'
        },
        'demucs': {
          description: 'โมเดลแยกเสียงดนตรีและเสียงพูด',
          priority: 'medium',
          category: 'audio'
        },
        'facebook/nllb-200-distilled-600M': {
          description: 'โมเดลแปลภาษา NLLB-200 ขนาด 600M (เร็ว ใช้ RAM น้อย)',
          priority: 'high',
          category: 'translation'
        },
        'facebook/nllb-200-1.3B': {
          description: 'โมเดลแปลภาษา NLLB-200 ขนาด 1.3B (ความแม่นยำสูง)',
          priority: 'medium',
          category: 'translation'
        }
      };

      const mappedModels: ModelInfo[] = data.models.map((model: any) => ({
        id: model.id,
        name: model.name,
        description: modelInfo[model.id]?.description || 'โมเดล AI สำหรับการประมวลผล',
        size: `~${model.size_mb}MB`,
        priority: modelInfo[model.id]?.priority || 'medium',
        category: modelInfo[model.id]?.category || 'asr',
        status: model.status,
        size_mb: model.size_mb
      }));

      setModels(mappedModels);
    } catch (error) {
      console.error('Failed to fetch model status:', error);
    } finally {
      setLoading(false);
    }
  };

  // Fetch model status on component mount
  useEffect(() => {
    fetchModelStatus();
  }, [backendBase]);

  const downloadModel = async (modelId: string) => {
    setIsDownloading(prev => ({ ...prev, [modelId]: true }));
    setDownloadStatus(prev => ({ ...prev, [modelId]: 'กำลังเริ่มต้นดาวน์โหลด...' }));

    try {
      const response = await fetch(`${backendBase}/api/model/download-model`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ model_id: modelId })
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      // Start polling for progress
      const progressCheckInterval = setInterval(async () => {
        try {
          const progressResponse = await fetch(`${backendBase}/api/model/model-download-status/${modelId}`);
          const progressData = await progressResponse.json();
          
          if (progressData.status === 'completed') {
            clearInterval(progressCheckInterval);
            setDownloadStatus(prev => ({ ...prev, [modelId]: '✅ ดาวน์โหลดเสร็จสิ้น!' }));
            setIsDownloading(prev => ({ ...prev, [modelId]: false }));
          } else if (progressData.status === 'downloading') {
            setDownloadStatus(prev => ({ 
              ...prev, 
              [modelId]: `⏳ กำลังดาวน์โหลด... ${progressData.progress || 0}%` 
            }));
          } else if (progressData.status === 'failed') {
            clearInterval(progressCheckInterval);
            setDownloadStatus(prev => ({ ...prev, [modelId]: `❌ ดาวน์โหลดไม่สำเร็จ: ${progressData.error || 'unknown error'}` }));
            setIsDownloading(prev => ({ ...prev, [modelId]: false }));
          }
        } catch (e) {
          console.error('Failed to check download progress:', e);
        }
      }, 1000);

      // Timeout after 10 minutes to prevent endless polling
      setTimeout(() => {
        clearInterval(progressCheckInterval);
        setIsDownloading(prev => ({ ...prev, [modelId]: false }));
        setDownloadStatus(prev => ({ 
          ...prev, 
          [modelId]: downloadStatus[modelId]?.includes('เสร็จสิ้น') 
            ? downloadStatus[modelId] 
            : '⏰ หมดเวลาการติดตามสถานะ - โปรดตรวจสอบระบบ' 
        }));
      }, 10 * 60 * 1000);

    } catch (error) {
      console.error('Error downloading model:', error);
      setDownloadStatus(prev => ({ ...prev, [modelId]: `❌ เกิดข้อผิดพลาด: ${error}` }));
      setIsDownloading(prev => ({ ...prev, [modelId]: false }));
    }
  };

  const downloadAllModels = async () => {
    setIsDownloadingAll(true);
    setDownloadStatus(prev => {
      const newStatus = { ...prev };
      models.forEach(model => {
        if (model.status !== 'downloaded') {
          newStatus[model.id] = '⏳ รอในคิว...';
        }
      });
      return newStatus;
    });

    // Download models sequentially to avoid overwhelming the system
    for (const model of models) {
      if (model.status !== 'downloaded' && !downloadStatus[model.id]?.includes('เสร็จสิ้น')) {
        await downloadModel(model.id);
        // Wait a bit between downloads
        await new Promise(resolve => setTimeout(resolve, 2000));
      }
    }

    setIsDownloadingAll(false);
  };

  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case 'high': return 'text-red-600 bg-red-50 border-red-200';
      case 'medium': return 'text-yellow-600 bg-yellow-50 border-yellow-200';
      case 'low': return 'text-green-600 bg-green-50 border-green-200';
      default: return 'text-gray-600 bg-gray-50 border-gray-200';
    }
  };

  const getPriorityText = (priority: string) => {
    switch (priority) {
      case 'high': return '🔥 สำคัญ';
      case 'medium': return '⚖️ ปานกลาง';
      case 'low': return '💡 เลือกได้';
      default: return '📋 ทั่วไป';
    }
  };

  // Helper function to get status badge
  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'downloaded':
        return <span className="text-xs px-2 py-1 rounded-full bg-green-100 text-green-800">✅ ดาวน์โหลดแล้ว</span>;
      case 'downloading':
        return <span className="text-xs px-2 py-1 rounded-full bg-blue-100 text-blue-800">⏳ กำลังดาวน์โหลด</span>;
      case 'failed':
        return <span className="text-xs px-2 py-1 rounded-full bg-red-100 text-red-800">❌ ล้มเหลว</span>;
      default:
        return <span className="text-xs px-2 py-1 rounded-full bg-gray-100 text-gray-800">⬇️ ยังไม่ได้ดาวน์โหลด</span>;
    }
  };

  // Group models by category
  const groupedModels = {
    asr: models.filter(m => m.category === 'asr'),
    translation: models.filter(m => m.category === 'translation'),
    audio: models.filter(m => m.category === 'audio')
  };

  if (loading) {
    return (
      <div className="model-downloader p-6 bg-white rounded-xl shadow-lg">
        <div className="text-center">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p>กำลังโหลดข้อมูลโมเดล...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="model-downloader p-6 bg-white rounded-xl shadow-lg">
      <div className="flex justify-between items-center mb-6">
        <h3 className="text-xl font-semibold text-gray-900">
          📦 ดาวน์โหลดโมเดลที่จำเป็น
        </h3>
        <div className="flex gap-2">
          <button
            onClick={fetchModelStatus}
            className="px-4 py-2 rounded-lg bg-gray-500 hover:bg-gray-600 text-white font-medium transition-all duration-200"
          >
            🔄 รีเฟรช
          </button>
          <button
            onClick={downloadAllModels}
            disabled={isDownloadingAll}
            className={`px-6 py-2 rounded-lg text-white font-medium transition-all duration-200 ${
              isDownloadingAll
                ? 'bg-gray-400 cursor-not-allowed'
                : 'bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 shadow-lg hover:shadow-xl'
            }`}
          >
            {isDownloadingAll ? '⏳ กำลังดาวน์โหลดทั้งหมด...' : '🚀 ดาวน์โหลดโมเดลทั้งหมด'}
          </button>
        </div>
      </div>
      
      {/* ASR Models */}
      <div className="mb-8">
        <h4 className="text-lg font-semibold text-gray-800 mb-4 flex items-center gap-2">
          🎤 โมเดลถอดเสียงภาษาไทย (Thai ASR Model)
        </h4>
        <div className="space-y-4">
          {groupedModels.asr.map(model => (
            <div key={model.id} className={`border rounded-lg p-4 transition-all duration-200 ${getPriorityColor(model.priority)}`}>
              <div className="flex justify-between items-start mb-3">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="font-semibold text-lg">{model.name}</span>
                    <span className={`text-xs px-2 py-1 rounded-full ${getPriorityColor(model.priority)}`}>
                      {getPriorityText(model.priority)}
                    </span>
                    {getStatusBadge(model.status)}
                  </div>
                  <span className="text-sm text-gray-600">({model.size})</span>
                </div>
                <button
                  onClick={() => downloadModel(model.id)}
                  disabled={isDownloading[model.id] || model.status === 'downloaded'}
                  className={`px-4 py-2 rounded-lg text-white font-medium transition-all duration-200 ${
                    isDownloading[model.id] || model.status === 'downloaded'
                      ? 'bg-gray-400 cursor-not-allowed'
                      : 'bg-blue-600 hover:bg-blue-700 shadow-md hover:shadow-lg'
                  }`}
                >
                  {model.status === 'downloaded' ? '✅ ดาวน์โหลดแล้ว' : 
                   isDownloading[model.id] ? '⏳ กำลังดาวน์โหลด...' : '⬇️ ดาวน์โหลด'}
                </button>
              </div>
              <p className="text-sm text-gray-700 mb-2">{model.description}</p>
              {downloadStatus[model.id] && (
                <div className={`text-sm p-2 rounded-md ${
                  downloadStatus[model.id].includes('เสร็จสิ้น') 
                    ? 'text-green-700 bg-green-100' 
                    : downloadStatus[model.id].includes('ไม่สำเร็จ') || downloadStatus[model.id].includes('ข้อผิดพลาด')
                      ? 'text-red-700 bg-red-100'
                      : 'text-blue-700 bg-blue-100'
                }`}>
                  {downloadStatus[model.id]}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Translation Models */}
      <div className="mb-8">
        <h4 className="text-lg font-semibold text-gray-800 mb-4 flex items-center gap-2">
          🌍 โมเดลแปลภาษา NLLB (Translation Models)
        </h4>
        <div className="space-y-4">
          {groupedModels.translation.map(model => (
            <div key={model.id} className={`border rounded-lg p-4 transition-all duration-200 ${getPriorityColor(model.priority)}`}>
              <div className="flex justify-between items-start mb-3">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="font-semibold text-lg">{model.name}</span>
                    <span className={`text-xs px-2 py-1 rounded-full ${getPriorityColor(model.priority)}`}>
                      {getPriorityText(model.priority)}
                    </span>
                    {getStatusBadge(model.status)}
                  </div>
                  <span className="text-sm text-gray-600">({model.size})</span>
                </div>
                <button
                  onClick={() => downloadModel(model.id)}
                  disabled={isDownloading[model.id] || model.status === 'downloaded'}
                  className={`px-4 py-2 rounded-lg text-white font-medium transition-all duration-200 ${
                    isDownloading[model.id] || model.status === 'downloaded'
                      ? 'bg-gray-400 cursor-not-allowed'
                      : 'bg-blue-600 hover:bg-blue-700 shadow-md hover:shadow-lg'
                  }`}
                >
                  {model.status === 'downloaded' ? '✅ ดาวน์โหลดแล้ว' : 
                   isDownloading[model.id] ? '⏳ กำลังดาวน์โหลด...' : '⬇️ ดาวน์โหลด'}
                </button>
              </div>
              <p className="text-sm text-gray-700 mb-2">{model.description}</p>
              {downloadStatus[model.id] && (
                <div className={`text-sm p-2 rounded-md ${
                  downloadStatus[model.id].includes('เสร็จสิ้น') 
                    ? 'text-green-700 bg-green-100' 
                    : downloadStatus[model.id].includes('ไม่สำเร็จ') || downloadStatus[model.id].includes('ข้อผิดพลาด')
                      ? 'text-red-700 bg-red-100'
                      : 'text-blue-700 bg-blue-100'
                }`}>
                  {downloadStatus[model.id]}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Audio Processing Models */}
      {groupedModels.audio.length > 0 && (
        <div className="mb-8">
          <h4 className="text-lg font-semibold text-gray-800 mb-4 flex items-center gap-2">
            🎵 โมเดลแยกเสียง (Audio Processing Models)
          </h4>
          <div className="space-y-4">
            {groupedModels.audio.map(model => (
              <div key={model.id} className={`border rounded-lg p-4 transition-all duration-200 ${getPriorityColor(model.priority)}`}>
                <div className="flex justify-between items-start mb-3">
                  <div className="flex-1">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="font-semibold text-lg">{model.name}</span>
                      <span className={`text-xs px-2 py-1 rounded-full ${getPriorityColor(model.priority)}`}>
                        {getPriorityText(model.priority)}
                      </span>
                      {getStatusBadge(model.status)}
                    </div>
                    <span className="text-sm text-gray-600">({model.size})</span>
                  </div>
                  <button
                    onClick={() => downloadModel(model.id)}
                    disabled={isDownloading[model.id] || model.status === 'downloaded'}
                    className={`px-4 py-2 rounded-lg text-white font-medium transition-all duration-200 ${
                      isDownloading[model.id] || model.status === 'downloaded'
                        ? 'bg-gray-400 cursor-not-allowed'
                        : 'bg-blue-600 hover:bg-blue-700 shadow-md hover:shadow-lg'
                    }`}
                  >
                    {model.status === 'downloaded' ? '✅ ดาวน์โหลดแล้ว' : 
                     isDownloading[model.id] ? '⏳ กำลังดาวน์โหลด...' : '⬇️ ดาวน์โหลด'}
                  </button>
                </div>
                <p className="text-sm text-gray-700 mb-2">{model.description}</p>
                {downloadStatus[model.id] && (
                  <div className={`text-sm p-2 rounded-md ${
                    downloadStatus[model.id].includes('เสร็จสิ้น') 
                      ? 'text-green-700 bg-green-100' 
                      : downloadStatus[model.id].includes('ไม่สำเร็จ') || downloadStatus[model.id].includes('ข้อผิดพลาด')
                        ? 'text-red-700 bg-red-100'
                        : 'text-blue-700 bg-blue-100'
                  }`}>
                    {downloadStatus[model.id]}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
      
      <div className="mt-6 p-4 bg-blue-50 rounded-lg border border-blue-200">
        <h4 className="font-medium text-blue-900 mb-2">💡 คำแนะนำการใช้งาน:</h4>
        <ul className="text-sm text-blue-800 space-y-1">
          <li>• <strong>Thonburian Whisper:</strong> แนะนำสำหรับการถอดเสียงภาษาไทย (ความแม่นยำสูงสุด)</li>
          <li>• <strong>Whisper Base/Small:</strong> เหมาะสำหรับการประมวลผลเร็วและประหยัดพื้นที่</li>
          <li>• <strong>NLLB-200:</strong> โมเดลแปลภาษาแบบ offline ที่ไม่ต้องใช้ API Key</li>
          <li>• <strong>Demucs:</strong> จำเป็นสำหรับการแยกเสียงดนตรีและเสียงพูด</li>
          <li>• สามารถดาวน์โหลดโมเดลทั้งหมดพร้อมกันได้ด้วยปุ่ม "ดาวน์โหลดโมเดลทั้งหมด"</li>
        </ul>
      </div>
    </div>
  );
}
