import React from 'react'
import type { TimelineData, TimestampSegment } from '../types/video-translation'

interface WaveformTimelineProps {
  timelineData: TimelineData
  onSegmentClick?: (segment: TimestampSegment) => void
}

export const WaveformTimeline: React.FC<WaveformTimelineProps> = ({ timelineData, onSegmentClick }) => {
  return (
    <div className="space-y-2">
      {timelineData.segments?.slice(0, 50).map((seg) => (
        <div
          key={seg.segment_id}
          className="p-2 rounded border border-slate-200 bg-slate-50 hover:bg-slate-100 cursor-pointer text-sm"
          onClick={() => onSegmentClick?.(seg)}
        >
          <div className="font-medium text-slate-700">{seg.speaker_id} ({seg.start_time}s - {seg.end_time}s)</div>
          <div className="text-slate-600">{seg.text_translated || seg.text_original}</div>
        </div>
      ))}
      {!timelineData.segments?.length && (
        <div className="text-slate-500 text-sm">No timeline segments</div>
      )}
    </div>
  )
}


