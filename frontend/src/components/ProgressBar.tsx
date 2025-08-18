import React from 'react'

interface ProgressBarProps {
  progress: number
  stage?: string
  onCancel?: () => void
  onPause?: () => void
  onResume?: () => void
  onReset?: () => void
  isPaused?: boolean
}

export const ProgressBar: React.FC<ProgressBarProps> = ({ progress, stage, onCancel, onPause, onResume, onReset, isPaused }) => {
  const pct = Math.max(0, Math.min(100, progress || 0))
  return (
    <div className="space-y-3">
      <div className="progress-bar">
        <div className="progress-fill" style={{ width: `${pct}%` }} />
      </div>
      <div className="flex items-center justify-between text-sm text-slate-600">
        <span>{stage || 'กำลังประมวลผล...'}</span>
        <div className="flex items-center gap-2">
          <span className="font-medium">{pct}%</span>
          {onPause && !isPaused && (
            <button className="btn btn-secondary px-3 py-1" onClick={onPause}>พัก</button>
          )}
          {onResume && isPaused && (
            <button className="btn btn-secondary px-3 py-1" onClick={onResume}>ทำงานต่อ</button>
          )}
          {onReset && (
            <button className="btn btn-secondary px-3 py-1" onClick={onReset}>รีเซ็ต</button>
          )}
          {onCancel && (
            <button className="btn btn-secondary px-3 py-1" onClick={onCancel}>ยกเลิก</button>
          )}
        </div>
      </div>
    </div>
  )
}


