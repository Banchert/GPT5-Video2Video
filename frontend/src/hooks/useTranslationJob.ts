import { useCallback } from 'react'

interface JobResult {
  job_id: string
  input_path?: string
  output_path?: string
}

export function useTranslationJob() {
  const backendBase = (() => {
    const envUrl = (import.meta as any).env?.VITE_BACKEND_URL as string | undefined
    if (envUrl && typeof envUrl === 'string' && envUrl.trim().length > 0) {
      return envUrl.replace(/\/$/, '')
    }
    const isDev = Boolean((import.meta as any).env?.DEV)
    if (isDev) {
      // Use Vite proxy in dev
      return '/api'
    }
    // In production, assume same-origin backend (e.g., served by FastAPI or Nginx)
    if (typeof window !== 'undefined' && window.location?.origin) {
      return window.location.origin
    }
    // Fallback for non-browser contexts
    return 'http://127.0.0.1:8000'
  })()

  const startJob = useCallback(async (input: File | string, apiKey: string, isUrl = false): Promise<JobResult> => {
    const form = new FormData()
    form.append('api_key', apiKey)
    // Provide sane defaults expected by backend
    form.append('target_language', 'th')
    form.append('translation_backend', 'openai')
    form.append('diarization', 'False')
    form.append('processing_mode', 'offline')
    // Disable Demucs by default to avoid extra dependency unless user enables it explicitly
    form.append('enable_audio_separation', 'false')
    form.append('demucs_model', 'htdemucs')
    form.append('music_level', '-18')
    form.append('force_direct', 'true')
    if (isUrl && typeof input === 'string') {
      form.append('url', input)
    } else if (input instanceof File) {
      form.append('file', input)
    }
    const res = await fetch(`${backendBase}/submit`, { method: 'POST', body: form })
    if (!res.ok) {
      // Try to parse JSON error from backend for clearer message
      try {
        const data = await res.json()
        if (data && typeof data.error === 'string') {
          throw new Error(data.error)
        }
      } catch {}
      throw new Error(`HTTP ${res.status}: ${res.statusText}`)
    }
    return res.json()
  }, [backendBase])

  const getJobStatus = useCallback(async (jobId: string) => {
    const res = await fetch(`${backendBase}/status/${jobId}`)
    if (!res.ok) throw new Error(await res.text())
    return res.json()
  }, [backendBase])

  const cancelJob = useCallback(async (_jobId: string) => {
    // No cancel endpoint provided in backend; noop for now
    return
  }, [])

  return { startJob, getJobStatus, cancelJob }
}


