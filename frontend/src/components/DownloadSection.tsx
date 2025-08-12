import React from 'react'
import type { TranslationJob, TimelineData } from '../types/video-translation'

interface DownloadSectionProps {
  job: TranslationJob
  timelineData?: TimelineData | null
}

export const DownloadSection: React.FC<DownloadSectionProps> = ({ job }) => {
  if (!job?.output_path) return null
  return (
    <div className="flex items-center gap-3">
      <a href={job.output_path} target="_blank" rel="noreferrer" className="btn btn-success">เปิดไฟล์</a>
    </div>
  )
}


