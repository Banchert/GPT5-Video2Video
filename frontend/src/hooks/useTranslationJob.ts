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
    return 'http://127.0.0.1:8181'
  })()

  const startJob = useCallback(async (input: File | string, apiKey: string, isUrl = false, extraFields?: Record<string, string>): Promise<JobResult> => {
    const form = new FormData()
    form.append('api_key', apiKey)
    // Defaults are now driven by UI; only append if not provided by extraFields
    const defaults: Record<string, string> = {
      target_language: 'th',
      translation_backend: 'openai',
      diarization: 'False',
      processing_mode: 'offline',
      enable_audio_separation: 'false',
      demucs_model: 'htdemucs',
      music_level: '-18',
      force_direct: 'true',
      // ASR defaults
      asr_model: 'medium',
      asr_device: 'auto',
      beam_size: '5',
      vad_filter: 'true'
    }
    for (const [k, v] of Object.entries(defaults)) {
      if (!extraFields || !(k in extraFields)) form.append(k, v)
    }
    if (extraFields) {
      for (const [k, v] of Object.entries(extraFields)) {
        form.append(k, v)
      }
    }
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

  const cancelJob = useCallback(async (jobId: string) => {
    try {
      console.log('🛑 Attempting to cancel job:', jobId);
      const res = await fetch(`${backendBase}/cancel/${jobId}`, { method: 'POST' })
      if (!res.ok) {
        const errorText = await res.text()
        console.error('❌ Cancel job failed:', errorText);
        throw new Error(`Failed to cancel job: ${errorText}`)
      }
      const result = await res.json()
      console.log('✅ Job cancelled successfully:', result);
      return result
    } catch (error) {
      console.error('❌ Error cancelling job:', error)
      throw error
    }
  }, [backendBase])

  return { startJob, getJobStatus, cancelJob }
}
