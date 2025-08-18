import React, { useState, useEffect } from 'react';
import { VideoTrimmingSettings } from '../types/video-translation';

interface VideoTrimmingPanelProps {
  settings: VideoTrimmingSettings;
  onSettingsChange: (settings: VideoTrimmingSettings) => void;
  videoDuration?: number; // in seconds
  isProcessing?: boolean;
}

export const VideoTrimmingPanel: React.FC<VideoTrimmingPanelProps> = ({
  settings,
  onSettingsChange,
  videoDuration = 0,
  isProcessing = false
}) => {
  const [localSettings, setLocalSettings] = useState<VideoTrimmingSettings>(settings);

  useEffect(() => {
    setLocalSettings(settings);
  }, [settings]);

  const handleSettingChange = (key: keyof VideoTrimmingSettings, value: any) => {
    const newSettings = { ...localSettings, [key]: value };
    setLocalSettings(newSettings);
    onSettingsChange(newSettings);
  };

  const formatTime = (seconds: number): string => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  const parseTimeInput = (timeString: string): number => {
    const parts = timeString.split(':').map(Number);
    if (parts.length === 2) {
      return parts[0] * 60 + parts[1];
    }
    return 0;
  };

  const handleTimeInputChange = (field: 'start_time' | 'end_time', value: string) => {
    const seconds = parseTimeInput(value);
    handleSettingChange(field, seconds);
  };

  return (
    <div className="bg-white rounded-lg shadow-md p-6 space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold text-gray-800">การตัดวิดีโอ</h3>
        <label className="flex items-center space-x-2">
          <input
            type="checkbox"
            checked={localSettings.trim_enabled}
            onChange={(e) => handleSettingChange('trim_enabled', e.target.checked)}
            disabled={isProcessing}
            className="w-4 h-4 text-blue-600 rounded focus:ring-blue-500"
          />
          <span className="text-sm text-gray-700">เปิดใช้งานการตัดวิดีโอ</span>
        </label>
      </div>

      {localSettings.trim_enabled && (
        <div className="space-y-4">
          {/* โหมดการตัด */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              โหมดการตัด
            </label>
            <div className="grid grid-cols-3 gap-3">
              <label className="flex items-center space-x-2">
                <input
                  type="radio"
                  name="trim_mode"
                  value="none"
                  checked={localSettings.trim_mode === 'none'}
                  onChange={(e) => handleSettingChange('trim_mode', e.target.value)}
                  disabled={isProcessing}
                  className="w-4 h-4 text-blue-600"
                />
                <span className="text-sm text-gray-700">ไม่ตัด</span>
              </label>
              <label className="flex items-center space-x-2">
                <input
                  type="radio"
                  name="trim_mode"
                  value="manual"
                  checked={localSettings.trim_mode === 'manual'}
                  onChange={(e) => handleSettingChange('trim_mode', e.target.value)}
                  disabled={isProcessing}
                  className="w-4 h-4 text-blue-600"
                />
                <span className="text-sm text-gray-700">ตัดตามช่วงเวลา</span>
              </label>
              <label className="flex items-center space-x-2">
                <input
                  type="radio"
                  name="trim_mode"
                  value="auto"
                  checked={localSettings.trim_mode === 'auto'}
                  onChange={(e) => handleSettingChange('trim_mode', e.target.value)}
                  disabled={isProcessing}
                  className="w-4 h-4 text-blue-600"
                />
                <span className="text-sm text-gray-700">ตัดอัตโนมัติ</span>
              </label>
            </div>
          </div>

          {/* การตั้งค่าแบบ Manual */}
          {localSettings.trim_mode === 'manual' && (
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  เวลาเริ่มต้น (นาที:วินาที)
                </label>
                <input
                  type="text"
                  value={localSettings.start_time ? formatTime(localSettings.start_time) : '0:00'}
                  onChange={(e) => handleTimeInputChange('start_time', e.target.value)}
                  placeholder="0:00"
                  disabled={isProcessing}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                />
                <p className="text-xs text-gray-500 mt-1">
                  วิดีโอทั้งหมด: {formatTime(videoDuration)}
                </p>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  เวลาสิ้นสุด (นาที:วินาที)
                </label>
                <input
                  type="text"
                  value={localSettings.end_time ? formatTime(localSettings.end_time) : formatTime(videoDuration)}
                  onChange={(e) => handleTimeInputChange('end_time', e.target.value)}
                  placeholder={formatTime(videoDuration)}
                  disabled={isProcessing}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                />
                <p className="text-xs text-gray-500 mt-1">
                  ระยะเวลา: {localSettings.start_time && localSettings.end_time 
                    ? formatTime(localSettings.end_time - localSettings.start_time) 
                    : '0:00'}
                </p>
              </div>
            </div>
          )}

          {/* การตั้งค่าแบบ Auto */}
          {localSettings.trim_mode === 'auto' && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                เกณฑ์การตัดอัตโนมัติ (วินาที)
              </label>
              <input
                type="number"
                min="1"
                max="60"
                value={localSettings.auto_trim_threshold || 5}
                onChange={(e) => handleSettingChange('auto_trim_threshold', Number(e.target.value))}
                disabled={isProcessing}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
              />
              <p className="text-xs text-gray-500 mt-1">
                ตัดส่วนที่เงียบเกิน {localSettings.auto_trim_threshold || 5} วินาที
              </p>
            </div>
          )}

          {/* คุณภาพเสียง */}
          <div>
            <label className="flex items-center space-x-2">
              <input
                type="checkbox"
                checked={localSettings.preserve_audio_quality}
                onChange={(e) => handleSettingChange('preserve_audio_quality', e.target.checked)}
                disabled={isProcessing}
                className="w-4 h-4 text-blue-600 rounded focus:ring-blue-500"
              />
              <span className="text-sm text-gray-700">รักษาคุณภาพเสียง</span>
            </label>
            <p className="text-xs text-gray-500 mt-1">
              อาจใช้เวลานานขึ้นแต่คุณภาพเสียงดีกว่า
            </p>
          </div>

          {/* สรุปการตั้งค่า */}
          <div className="bg-gray-50 rounded-md p-3">
            <h4 className="text-sm font-medium text-gray-700 mb-2">สรุปการตั้งค่า:</h4>
            <div className="text-sm text-gray-600 space-y-1">
              {localSettings.trim_mode === 'none' && (
                <p>• แปลวิดีโอทั้งหมดโดยไม่ตัด</p>
              )}
              {localSettings.trim_mode === 'manual' && (
                <p>• ตัดวิดีโอตั้งแต่ {formatTime(localSettings.start_time || 0)} ถึง {formatTime(localSettings.end_time || videoDuration)}</p>
              )}
              {localSettings.trim_mode === 'auto' && (
                <p>• ตัดส่วนที่เงียบเกิน {localSettings.auto_trim_threshold || 5} วินาทีอัตโนมัติ</p>
              )}
              <p>• รักษาคุณภาพเสียง: {localSettings.preserve_audio_quality ? 'ใช่' : 'ไม่'}</p>
            </div>
          </div>
        </div>
      )}

      {!localSettings.trim_enabled && (
        <div className="text-center py-4 text-gray-500">
          <p>เปิดใช้งานการตัดวิดีโอเพื่อตั้งค่าการตัด</p>
        </div>
      )}
    </div>
  );
};
