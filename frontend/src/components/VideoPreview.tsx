import { forwardRef, useState } from 'react'

interface VideoPreviewProps {
  videoPath: string
}

export const VideoPreview = forwardRef<HTMLVideoElement, VideoPreviewProps>(({ videoPath }, ref) => {
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  const handleLoadStart = () => {
    setLoading(true)
    setError(null)
  }

  const handleCanPlay = () => {
    setLoading(false)
    setError(null)
  }

  const handleError = (e: any) => {
    setLoading(false)
    setError('ไม่สามารถโหลดวิดีโอได้ กรุณาตรวจสอบลิงก์หรือลองใหม่อีกครั้ง')
    console.error('Video load error:', e)
  }

  if (error) {
    return (
      <div className="w-full rounded-xl border border-red-200 bg-red-50 p-8 text-center">
        <div className="text-red-600 mb-2">❌ เกิดข้อผิดพลาด</div>
        <div className="text-sm text-red-500 mb-4">{error}</div>
        <div className="text-xs text-gray-500">Path: {videoPath}</div>
        <button 
          onClick={() => {
            setError(null)
            setLoading(true)
          }}
          className="mt-3 px-4 py-2 bg-red-100 hover:bg-red-200 text-red-700 rounded text-sm"
        >
          ลองใหม่
        </button>
      </div>
    )
  }

  return (
    <div className="relative w-full">
      {loading && (
        <div className="absolute inset-0 bg-gray-100 rounded-xl flex items-center justify-center z-10">
          <div className="text-center">
            <div className="animate-spin w-8 h-8 border-2 border-blue-500 border-t-transparent rounded-full mx-auto mb-2"></div>
            <div className="text-sm text-gray-600">กำลังโหลดวิดีโอ...</div>
          </div>
        </div>
      )}
      <video 
        ref={ref} 
        src={videoPath} 
        controls 
        className="w-full rounded-xl border border-slate-200"
        onLoadStart={handleLoadStart}
        onCanPlay={handleCanPlay}
        onError={handleError}
        style={{ display: loading ? 'none' : 'block' }}
      />
    </div>
  )
})


