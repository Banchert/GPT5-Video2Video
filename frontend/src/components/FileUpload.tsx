import { forwardRef } from 'react'

interface FileUploadProps {
  onFileUpload: (file: File) => void
  onUrlInput: (url: string) => void
  isProcessing?: boolean
}

export const FileUpload = forwardRef<HTMLInputElement, FileUploadProps>(
  ({ onFileUpload, onUrlInput, isProcessing }, ref) => {
    return (
      <div className="space-y-3">
        <input
          type="text"
          placeholder="https://youtube.com/..."
          className="form-control"
          onChange={(e)=>onUrlInput(e.target.value)}
        />
        <input
          ref={ref}
          type="file"
          accept="video/*"
          className="w-full px-3 py-2 border-2 border-dashed border-slate-300 rounded-xl"
          onChange={(e)=>{ const f=e.target.files?.[0]; if (f) onFileUpload(f) }}
          disabled={isProcessing}
        />
      </div>
    )
  }
)


