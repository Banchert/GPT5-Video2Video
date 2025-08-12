import { forwardRef } from 'react'

interface VideoPreviewProps {
  videoPath: string
}

export const VideoPreview = forwardRef<HTMLVideoElement, VideoPreviewProps>(({ videoPath }, ref) => {
  return (
    <video ref={ref} src={videoPath} controls className="w-full rounded-xl border border-slate-200" />
  )
})


