import React from 'react';

interface VideoInfoDisplayProps {
  duration: number;
  size: number;
  name: string;
  isLongVideo: boolean;
}

export const VideoInfoDisplay: React.FC<VideoInfoDisplayProps> = ({
  duration,
  size,
  name,
  isLongVideo
}) => {
  const formatFileSize = (bytes: number): string => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const formatDuration = (seconds: number): string => {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = Math.floor(seconds % 60);
    
    if (hours > 0) {
      return `${hours}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    }
    return `${minutes}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
      <h4 className="text-sm font-medium text-blue-800 mb-3">📹 ข้อมูลวิดีโอที่อัปโหลด</h4>
      <div className="grid grid-cols-2 gap-4 text-sm mb-3">
        <div>
          <span className="text-blue-600">ชื่อไฟล์:</span>
          <p className="text-blue-800 font-medium truncate">{name}</p>
        </div>
        <div>
          <span className="text-blue-600">ขนาด:</span>
          <p className="text-blue-800 font-medium">{formatFileSize(size)}</p>
        </div>
        <div>
          <span className="text-blue-600">ระยะเวลา:</span>
          <p className="text-blue-800 font-medium">
            {duration > 0 ? formatDuration(duration) : 'กำลังโหลด...'}
          </p>
        </div>
        <div>
          <span className="text-blue-600">ประเภท:</span>
          <p className="text-blue-800 font-medium">
            {isLongVideo ? 'วิดีโอยาว' : 'วิดีโอปกติ'}
          </p>
        </div>
      </div>
      
      {isLongVideo && (
        <div className="p-3 bg-yellow-50 border border-yellow-200 rounded-md">
          <div className="flex items-start">
            <svg className="h-5 w-5 text-yellow-400 mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
            </svg>
            <div className="ml-3">
              <h5 className="text-sm font-medium text-yellow-800">วิดีโอยาว</h5>
              <p className="text-sm text-yellow-700 mt-1">
                วิดีโอนี้อาจใช้เวลานานในการประมวลผล เราแนะนำให้ใช้ฟีเจอร์การตัดวิดีโอเพื่อลดเวลาและประหยัดค่าใช้จ่าย
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
