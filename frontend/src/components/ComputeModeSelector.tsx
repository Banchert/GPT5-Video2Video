import React, { useState, useEffect } from 'react';

interface GPUInfo {
  id: number;
  name: string;
  memory: string;
  compute_capability: string;
  type: string;
  device_string: string;
}

interface DeviceInfo {
  available_devices: {
    cpu: boolean;
    cuda: boolean;
    mps: boolean;
    rocm: boolean;
  };
  device_info: {
    cpu?: {
      name: string;
      cores: number;
      available: boolean;
      type: string;
    };
    cuda?: {
      devices: Array<{
        id: number;
        name: string;
        memory: string;
        compute_capability: string;
        multiprocessors: number;
        available: boolean;
        type: string;
      }>;
      count: number;
      driver_version: string;
      available: boolean;
    };
    mps?: {
      name: string;
      available: boolean;
      type: string;
    };
    rocm?: {
      name: string;
      available: boolean;
      type: string;
    };
  };
  recommendations: Record<string, string>;
  gpu_list: GPUInfo[];
  memory_usage?: {
    allocated: string;
    reserved: string;
    total: string;
    free: string;
    usage_percent: string;
  };
}

interface ComputeModeSelectorProps {
  selectedMode: 'auto' | 'cpu' | 'gpu';
  onModeChange: (mode: 'auto' | 'cpu' | 'gpu') => void;
  selectedGPU?: number;
  onGPUChange?: (gpuId: number) => void;
  estimatedDuration?: number; // in minutes
  className?: string;
  showAdvanced?: boolean;
}

export default function ComputeModeSelector({ 
  selectedMode, 
  onModeChange,
  selectedGPU = 0,
  onGPUChange,
  estimatedDuration = 5,
  className = '',
  showAdvanced = true
}: ComputeModeSelectorProps) {
  const [deviceInfo, setDeviceInfo] = useState<DeviceInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isScanning, setIsScanning] = useState(false);
  const [showGPUDetails, setShowGPUDetails] = useState(false);

  // Fetch device information from backend
  useEffect(() => {
    fetchDeviceInfo();
  }, []);

  const fetchDeviceInfo = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const response = await fetch('/api/device-info');
      const data = await response.json();
      
      if (data.success) {
        setDeviceInfo(data.device_info);
      } else {
        setError(data.error || 'Failed to fetch device info');
      }
    } catch (err) {
      setError('Network error while fetching device info');
      console.error('Device info fetch error:', err);
    } finally {
      setLoading(false);
    }
  };

  const scanGPUs = async () => {
    try {
      setIsScanning(true);
      const response = await fetch('/api/scan-gpus');
      const data = await response.json();
      
      if (data.success) {
        setDeviceInfo(prev => ({
          ...prev!,
          gpu_list: data.gpu_list,
          device_info: data.device_info
        }));
      }
    } catch (err) {
      console.error('GPU scan error:', err);
    } finally {
      setIsScanning(false);
    }
  };

  const getPerformanceEstimate = (mode: 'cpu' | 'gpu'): string => {
    if (!estimatedDuration) return 'Unknown';
    
    const cpuRatio = 0.6; // 1 min audio = ~36 sec processing
    const gpuRatio = 0.15; // 1 min audio = ~9 sec processing
    
    const ratio = mode === 'cpu' ? cpuRatio : gpuRatio;
    const processingTime = estimatedDuration * ratio;
    
    if (processingTime < 1) {
      return `~${(processingTime * 60).toFixed(0)} sec`;
    }
    return `~${processingTime.toFixed(1)} min`;
  };

  const getModeRecommendation = (): string => {
    if (!deviceInfo) return '';
    
    if (estimatedDuration > 10 && deviceInfo.available_devices.cuda) {
      return 'GPU mode recommended for large files';
    } else if (estimatedDuration < 5) {
      return 'CPU mode sufficient for short files';
    }
    return 'Auto mode will choose optimal device';
  };

  const hasGPU = deviceInfo?.available_devices.cuda || 
                deviceInfo?.available_devices.mps ||
                deviceInfo?.available_devices.rocm;

  const getGPUCount = () => {
    if (deviceInfo?.device_info.cuda?.count) {
      return deviceInfo.device_info.cuda.count;
    }
    return deviceInfo?.gpu_list?.length || 0;
  };

  if (loading) {
    return (
      <div className={`space-y-4 ${className}`}>
        <div className="animate-pulse">
          <div className="h-4 bg-gray-200 rounded w-1/3 mb-4"></div>
          <div className="h-20 bg-gray-200 rounded"></div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className={`p-4 bg-yellow-50 border border-yellow-200 rounded-lg ${className}`}>
        <div className="flex items-center space-x-2 text-yellow-600">
          <span>⚠️</span>
          <span className="font-medium">Device detection unavailable</span>
        </div>
        <p className="text-yellow-600 text-sm mt-1">Using CPU mode as fallback</p>
        <button
          onClick={fetchDeviceInfo}
          className="mt-2 px-3 py-1 bg-yellow-100 text-yellow-700 rounded text-sm hover:bg-yellow-200"
        >
          🔄 Retry Detection
        </button>
      </div>
    );
  }

  return (
    <div className={`space-y-4 ${className}`}>
      <div>
        <div className="flex items-center justify-between mb-2">
          <label className="block text-sm font-medium text-gray-700">
            🔧 เลือกโหมดประมวลผล (Compute Mode)
          </label>
          <div className="flex items-center space-x-2">
            <button
              onClick={scanGPUs}
              disabled={isScanning}
              className="px-3 py-1 bg-blue-100 text-blue-700 rounded text-sm hover:bg-blue-200 disabled:opacity-50"
            >
              {isScanning ? '🔄 กำลังสแกน...' : '🔍 สแกน GPU'}
            </button>
            {showAdvanced && (
              <button
                onClick={() => setShowGPUDetails(!showGPUDetails)}
                className="px-3 py-1 bg-gray-100 text-gray-700 rounded text-sm hover:bg-gray-200"
              >
                {showGPUDetails ? '📋 ซ่อนรายละเอียด' : '📋 แสดงรายละเอียด'}
              </button>
            )}
          </div>
        </div>
        
        {/* Device Status Summary */}
        <div className="mb-4 p-3 bg-gray-50 rounded-lg">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
            <div>
              <span className="text-gray-600">CPU:</span>
              <span className="ml-2 font-medium text-green-600">✓ พร้อมใช้</span>
            </div>
            <div>
              <span className="text-gray-600">CUDA GPU:</span>
              <span className={`ml-2 font-medium ${deviceInfo?.available_devices.cuda ? 'text-green-600' : 'text-red-600'}`}>
                {deviceInfo?.available_devices.cuda ? `✓ ${getGPUCount()} GPU` : '✗ ไม่พบ'}
              </span>
            </div>
            <div>
              <span className="text-gray-600">Apple MPS:</span>
              <span className={`ml-2 font-medium ${deviceInfo?.available_devices.mps ? 'text-green-600' : 'text-gray-400'}`}>
                {deviceInfo?.available_devices.mps ? '✓ พร้อมใช้' : '✗ ไม่พบ'}
              </span>
            </div>
            <div>
              <span className="text-gray-600">AMD ROCm:</span>
              <span className={`ml-2 font-medium ${deviceInfo?.available_devices.rocm ? 'text-green-600' : 'text-gray-400'}`}>
                {deviceInfo?.available_devices.rocm ? '✓ พร้อมใช้' : '✗ ไม่พบ'}
              </span>
            </div>
          </div>
        </div>
        
        {/* Mode Selection Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          
          {/* Auto Mode */}
          <div
            className={`p-4 border-2 rounded-lg cursor-pointer transition-all ${
              selectedMode === 'auto'
                ? 'border-blue-500 bg-blue-50'
                : 'border-gray-200 hover:border-gray-300'
            }`}
            onClick={() => onModeChange('auto')}
          >
            <div className="flex items-center space-x-2">
              <div className="text-2xl">🤖</div>
              <div className="flex-1">
                <h4 className="font-medium text-gray-900">Auto</h4>
                <p className="text-sm text-gray-600">ระบบเลือกให้อัตโนมัติ</p>
              </div>
              {selectedMode === 'auto' && (
                <span className="text-blue-500">✓</span>
              )}
            </div>
            <div className="mt-2 text-xs text-gray-500">
              เหมาะสำหรับผู้ใช้ทั่วไป
            </div>
          </div>

          {/* CPU Mode */}
          <div
            className={`p-4 border-2 rounded-lg cursor-pointer transition-all ${
              selectedMode === 'cpu'
                ? 'border-green-500 bg-green-50'
                : 'border-gray-200 hover:border-gray-300'
            }`}
            onClick={() => onModeChange('cpu')}
          >
            <div className="flex items-center space-x-2">
              <div className="text-2xl">🖥️</div>
              <div className="flex-1">
                <h4 className="font-medium text-gray-900">CPU Mode</h4>
                <p className="text-sm text-gray-600">ใช้เครื่องปกติ</p>
              </div>
              {selectedMode === 'cpu' && (
                <span className="text-green-500">✓</span>
              )}
            </div>
            <div className="mt-2 text-xs text-gray-500">
              {deviceInfo?.device_info.cpu && (
                <>
                  {deviceInfo.device_info.cpu.name} ({deviceInfo.device_info.cpu.cores} cores)
                  <br />
                  ประมาณ: {getPerformanceEstimate('cpu')}
                </>
              )}
            </div>
          </div>

          {/* GPU Mode */}
          <div
            className={`p-4 border-2 rounded-lg transition-all ${
              hasGPU 
                ? `cursor-pointer ${
                    selectedMode === 'gpu'
                      ? 'border-purple-500 bg-purple-50'
                      : 'border-gray-200 hover:border-gray-300'
                  }`
                : 'border-gray-200 bg-gray-50 cursor-not-allowed opacity-50'
            }`}
            onClick={() => hasGPU && onModeChange('gpu')}
          >
            <div className="flex items-center space-x-2">
              <div className="text-2xl">⚡</div>
              <div className="flex-1">
                <h4 className="font-medium text-gray-900">GPU Mode</h4>
                <p className="text-sm text-gray-600">
                  {hasGPU ? `ใช้ GPU เร็วกว่า (${getGPUCount()} GPU)` : 'ไม่พร้อมใช้งาน'}
                </p>
              </div>
              {selectedMode === 'gpu' && hasGPU && (
                <span className="text-purple-500">✓</span>
              )}
            </div>
            <div className="mt-2 text-xs text-gray-500">
              {hasGPU ? (
                <>
                  {deviceInfo?.device_info.cuda?.devices?.[selectedGPU] && (
                    <>
                      {deviceInfo.device_info.cuda.devices[selectedGPU].name}
                      <br />
                      {deviceInfo.device_info.cuda.devices[selectedGPU].memory}
                      <br />
                      ประมาณ: {getPerformanceEstimate('gpu')}
                    </>
                  )}
                  {deviceInfo?.device_info.mps && (
                    <>
                      {deviceInfo.device_info.mps.name}
                      <br />
                      ประมาณ: {getPerformanceEstimate('gpu')}
                    </>
                  )}
                </>
              ) : (
                'ต้องติดตั้ง CUDA หรือ MPS'
              )}
            </div>
          </div>
        </div>

        {/* GPU Selection */}
        {selectedMode === 'gpu' && hasGPU && deviceInfo?.gpu_list && deviceInfo.gpu_list.length > 1 && onGPUChange && (
          <div className="mt-4 p-4 bg-purple-50 border border-purple-200 rounded-lg">
            <h5 className="text-sm font-medium text-purple-800 mb-3">
              🎯 เลือก GPU ที่ต้องการใช้:
            </h5>
            <div className="space-y-2">
              {deviceInfo.gpu_list.map((gpu, index) => (
                <div
                  key={gpu.id}
                  className={`p-3 border rounded-lg cursor-pointer transition-all ${
                    selectedGPU === gpu.id
                      ? 'border-purple-500 bg-purple-100'
                      : 'border-gray-200 hover:border-purple-300'
                  }`}
                  onClick={() => onGPUChange(gpu.id)}
                >
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="font-medium text-gray-900">
                        GPU {gpu.id}: {gpu.name}
                      </div>
                      <div className="text-sm text-gray-600">
                        {gpu.memory} • {gpu.type} • CC {gpu.compute_capability}
                      </div>
                    </div>
                    {selectedGPU === gpu.id && (
                      <span className="text-purple-500 font-bold">✓</span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* GPU Memory Usage */}
        {selectedMode === 'gpu' && deviceInfo?.memory_usage && (
          <div className="mt-4 p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
            <h5 className="text-sm font-medium text-yellow-800 mb-2">
              💾 การใช้งานหน่วยความจำ GPU:
            </h5>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-xs">
              <div>
                <span className="text-gray-600">ใช้งาน:</span>
                <span className="ml-1 font-medium">{deviceInfo.memory_usage.allocated}</span>
              </div>
              <div>
                <span className="text-gray-600">จอง:</span>
                <span className="ml-1 font-medium">{deviceInfo.memory_usage.reserved}</span>
              </div>
              <div>
                <span className="text-gray-600">ว่าง:</span>
                <span className="ml-1 font-medium">{deviceInfo.memory_usage.free}</span>
              </div>
              <div>
                <span className="text-gray-600">รวม:</span>
                <span className="ml-1 font-medium">{deviceInfo.memory_usage.total}</span>
              </div>
            </div>
            <div className="mt-2">
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div 
                  className="bg-yellow-500 h-2 rounded-full" 
                  style={{ width: deviceInfo.memory_usage.usage_percent }}
                ></div>
              </div>
              <div className="text-xs text-gray-600 mt-1">
                การใช้งาน: {deviceInfo.memory_usage.usage_percent}
              </div>
            </div>
          </div>
        )}

        {/* Detailed GPU Information */}
        {showGPUDetails && deviceInfo?.device_info && (
          <div className="mt-4 p-4 bg-gray-50 border border-gray-200 rounded-lg">
            <h5 className="text-sm font-medium text-gray-800 mb-3">
              🔍 รายละเอียดอุปกรณ์:
            </h5>
            
            {/* CPU Details */}
            <div className="mb-4">
              <h6 className="text-sm font-medium text-gray-700 mb-2">🖥️ CPU:</h6>
              <div className="text-xs text-gray-600 space-y-1">
                <div>ชื่อ: {deviceInfo.device_info.cpu?.name}</div>
                <div>จำนวนคอร์: {deviceInfo.device_info.cpu?.cores}</div>
                <div>ประเภท: {deviceInfo.device_info.cpu?.type}</div>
              </div>
            </div>

            {/* CUDA Details */}
            {deviceInfo.device_info.cuda && (
              <div className="mb-4">
                <h6 className="text-sm font-medium text-gray-700 mb-2">⚡ NVIDIA CUDA:</h6>
                <div className="text-xs text-gray-600 space-y-1">
                  <div>จำนวน GPU: {deviceInfo.device_info.cuda.count}</div>
                  <div>เวอร์ชัน CUDA: {deviceInfo.device_info.cuda.driver_version}</div>
                  {deviceInfo.device_info.cuda.devices.map((gpu, index) => (
                    <div key={index} className="ml-4 mt-2 p-2 bg-white rounded border">
                      <div>GPU {gpu.id}: {gpu.name}</div>
                      <div>หน่วยความจำ: {gpu.memory}</div>
                      <div>Compute Capability: {gpu.compute_capability}</div>
                      <div>Multiprocessors: {gpu.multiprocessors}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* MPS Details */}
            {deviceInfo.device_info.mps && (
              <div className="mb-4">
                <h6 className="text-sm font-medium text-gray-700 mb-2">🍎 Apple MPS:</h6>
                <div className="text-xs text-gray-600 space-y-1">
                  <div>ชื่อ: {deviceInfo.device_info.mps.name}</div>
                  <div>ประเภท: {deviceInfo.device_info.mps.type}</div>
                </div>
              </div>
            )}

            {/* ROCm Details */}
            {deviceInfo.device_info.rocm && (
              <div className="mb-4">
                <h6 className="text-sm font-medium text-gray-700 mb-2">🔴 AMD ROCm:</h6>
                <div className="text-xs text-gray-600 space-y-1">
                  <div>ชื่อ: {deviceInfo.device_info.rocm.name}</div>
                  <div>ประเภท: {deviceInfo.device_info.rocm.type}</div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Performance Comparison */}
        {hasGPU && estimatedDuration > 0 && (
          <div className="mt-4 p-3 bg-gray-50 rounded-lg">
            <h5 className="text-sm font-medium text-gray-700 mb-2">
              📊 เปรียบเทียบประสิทธิภาพ (ไฟล์ {estimatedDuration} นาที):
            </h5>
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div>
                <span className="text-gray-600">CPU:</span>
                <span className="ml-2 font-medium">{getPerformanceEstimate('cpu')}</span>
              </div>
              <div>
                <span className="text-gray-600">GPU:</span>
                <span className="ml-2 font-medium text-purple-600">
                  {getPerformanceEstimate('gpu')}
                  <span className="text-xs ml-1">
                    (~{(0.6/0.15).toFixed(0)}x เร็วกว่า)
                  </span>
                </span>
              </div>
            </div>
          </div>
        )}

        {/* Recommendations */}
        <div className="mt-3 p-3 bg-blue-50 border border-blue-200 rounded-lg">
          <h5 className="text-sm font-medium text-blue-800 mb-2">💡 คำแนะนำ:</h5>
          <div className="text-xs text-blue-700 space-y-1">
            <div>• {getModeRecommendation()}</div>
            {deviceInfo?.recommendations && Object.entries(deviceInfo.recommendations).map(([key, value]) => (
              <div key={key}>• {value}</div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

// Hook for managing compute mode state with GPU selection
export function useComputeMode(defaultMode: 'auto' | 'cpu' | 'gpu' = 'auto') {
  const [computeMode, setComputeMode] = useState<'auto' | 'cpu' | 'gpu'>(defaultMode);
  const [selectedGPU, setSelectedGPU] = useState<number>(0);
  const [deviceInfo, setDeviceInfo] = useState<DeviceInfo | null>(null);

  useEffect(() => {
    const fetchDeviceInfo = async () => {
      try {
        const response = await fetch('/api/device-info');
        const data = await response.json();
        if (data.success) {
          setDeviceInfo(data.device_info);
        }
      } catch (error) {
        console.error('Failed to fetch device info:', error);
      }
    };

    fetchDeviceInfo();
  }, []);

  const getOptimalDevice = () => {
    if (!deviceInfo) return 'cpu';
    
    if (computeMode === 'cpu') return 'cpu';
    if (computeMode === 'gpu') {
      if (deviceInfo.available_devices.cuda) {
        return selectedGPU > 0 ? `cuda:${selectedGPU}` : 'cuda';
      }
      if (deviceInfo.available_devices.mps) return 'mps';
      return 'cpu'; // fallback
    }
    
    // Auto mode
    return deviceInfo.available_devices.cuda ? 'cuda' : 
           deviceInfo.available_devices.mps ? 'mps' : 'cpu';
  };

  const setManualDevice = async (deviceType: string, gpuId: number = 0) => {
    try {
      const response = await fetch('/api/set-device', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          device_type: deviceType,
          gpu_id: gpuId
        })
      });
      
      const data = await response.json();
      if (data.success) {
        console.log(`Device set to: ${data.device}`);
      }
    } catch (error) {
      console.error('Failed to set device:', error);
    }
  };

  return {
    computeMode,
    setComputeMode,
    selectedGPU,
    setSelectedGPU,
    deviceInfo,
    optimalDevice: getOptimalDevice(),
    setManualDevice
  };
}
