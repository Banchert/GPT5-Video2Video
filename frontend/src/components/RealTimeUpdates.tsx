import React from 'react'

interface RealTimeUpdatesProps {
  messages: string[]
  isConnected: boolean
}

export const RealTimeUpdates: React.FC<RealTimeUpdatesProps> = ({ messages, isConnected }) => {
  return (
    <div className="text-xs bg-slate-900 text-green-400 rounded p-3 max-h-40 overflow-auto">
      <div className="mb-2 text-slate-400">WS: {isConnected ? 'connected' : 'disconnected'}</div>
      {messages?.map((m, i)=> (
        <div key={i}>{m}</div>
      ))}
      {(!messages || messages.length===0) && <div className="text-slate-500">waiting...</div>}
    </div>
  )
}


