import React from 'react'
import type { SpeakerProfile } from '../types/video-translation'

interface SpeakerProfilesProps {
  speakers: Record<string, SpeakerProfile>
  onVoiceChange?: (speakerId: string, voiceType: string) => void
}

export const SpeakerProfiles: React.FC<SpeakerProfilesProps> = ({ speakers, onVoiceChange }) => {
  const entries = Object.entries(speakers || {})
  if (entries.length === 0) {
    return <div className="text-slate-500 text-sm">No speakers</div>
  }
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
      {entries.map(([id, sp]) => (
        <div key={id} className="p-3 rounded border border-slate-200 bg-slate-50">
          <div className="font-medium text-slate-700">{id}</div>
          <div className="text-xs text-slate-500 mb-2">{sp.gender} • conf {Math.round((sp.confidence||0)*100)/100}</div>
          <select className="form-control text-sm" defaultValue={sp.voice_type?.value || 'auto'} onChange={(e)=>onVoiceChange?.(id, e.target.value)}>
            <option value="auto">Auto</option>
            <option value="male">Male</option>
            <option value="female">Female</option>
            <option value="child">Child</option>
            <option value="elder">Elder</option>
          </select>
        </div>
      ))}
    </div>
  )
}


