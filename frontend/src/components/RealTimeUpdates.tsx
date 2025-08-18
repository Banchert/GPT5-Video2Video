import React, { useState, useEffect, useRef } from 'react'
import { Button, Space, Tooltip } from 'antd'
import { 
  ExpandOutlined, 
  CompressOutlined, 
  ClearOutlined, 
  DownloadOutlined,
  EyeOutlined,
  EyeInvisibleOutlined
} from '@ant-design/icons'
import { useTranslation } from '../hooks/useTranslation'

interface RealTimeUpdatesProps {
  messages: string[]
  isConnected: boolean
}

export const RealTimeUpdates: React.FC<RealTimeUpdatesProps> = ({ messages, isConnected }) => {
  const { t } = useTranslation()
  const [isExpanded, setIsExpanded] = useState(false)
  const [isVisible, setIsVisible] = useState(true)
  const [filteredMessages, setFilteredMessages] = useState<string[]>([])
  const scrollRef = useRef<HTMLDivElement>(null)

  // Filter messages to show only important ones when collapsed
  useEffect(() => {
    if (!messages) {
      setFilteredMessages([])
      return
    }

    if (isExpanded) {
      setFilteredMessages(messages)
    } else {
      // Show only important messages when collapsed
      const important = messages.filter(msg => {
        const lowerMsg = msg.toLowerCase()
        return (
          lowerMsg.includes('error') ||
          lowerMsg.includes('warning') ||
          lowerMsg.includes('success') ||
          lowerMsg.includes('completed') ||
          lowerMsg.includes('failed') ||
          lowerMsg.includes('starting') ||
          lowerMsg.includes('done') ||
          lowerMsg.includes('device:') ||
          lowerMsg.includes('gpu') ||
          lowerMsg.includes('cuda') ||
          lowerMsg.includes('progress') ||
          lowerMsg.includes('%')
        )
      })
      
      // Keep only last 10 important messages
      setFilteredMessages(important.slice(-10))
    }
  }, [messages, isExpanded])

  // Auto-scroll to bottom
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight
    }
  }, [filteredMessages])

  const handleClear = () => {
    // This would need to be implemented in parent component
    console.log('Clear messages requested')
  }

  const handleDownload = () => {
    if (!messages || messages.length === 0) return
    
    const content = messages.join('\n')
    const blob = new Blob([content], { type: 'text/plain' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `translation-log-${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}.txt`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
  }

  if (!isVisible) {
    return (
      <div className="flex justify-between items-center bg-slate-800 text-slate-400 rounded p-2 text-xs">
        <span>{t('realtime.processLog')} ({t('realtime.hidden')})</span>
        <Button 
          type="text" 
          size="small" 
          icon={<EyeOutlined />}
          onClick={() => setIsVisible(true)}
          className="text-slate-400 hover:text-white"
        />
      </div>
    )
  }

  const maxHeight = isExpanded ? 'max-h-96' : 'max-h-32'

  return (
    <div className="bg-slate-900 rounded border border-slate-700">
      {/* Header */}
      <div className="flex justify-between items-center bg-slate-800 px-3 py-2 rounded-t border-b border-slate-700">
        <div className="flex items-center space-x-2 text-xs">
          <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-500' : 'bg-red-500'}`} />
          <span className="text-slate-300">
            Process Log ({filteredMessages.length}/{messages?.length || 0})
          </span>
        </div>
        
        <Space size="small">
          <Tooltip title={t('realtime.hideLog')}>
            <Button 
              type="text" 
              size="small" 
              icon={<EyeInvisibleOutlined />}
              onClick={() => setIsVisible(false)}
              className="text-slate-400 hover:text-white"
            />
          </Tooltip>
          
          <Tooltip title={isExpanded ? t('realtime.collapse') : t('realtime.expand')}>
            <Button 
              type="text" 
              size="small" 
              icon={isExpanded ? <CompressOutlined /> : <ExpandOutlined />}
              onClick={() => setIsExpanded(!isExpanded)}
              className="text-slate-400 hover:text-white"
            />
          </Tooltip>
          
          <Tooltip title={t('realtime.downloadLog')}>
            <Button 
              type="text" 
              size="small" 
              icon={<DownloadOutlined />}
              onClick={handleDownload}
              disabled={!messages || messages.length === 0}
              className="text-slate-400 hover:text-white disabled:text-slate-600"
            />
          </Tooltip>
          
          <Tooltip title={t('realtime.clearLog')}>
            <Button 
              type="text" 
              size="small" 
              icon={<ClearOutlined />}
              onClick={handleClear}
              className="text-slate-400 hover:text-white"
            />
          </Tooltip>
        </Space>
      </div>

      {/* Content */}
      <div 
        ref={scrollRef}
        className={`text-xs text-green-400 p-3 overflow-auto font-mono ${maxHeight}`}
        style={{ 
          scrollBehavior: 'smooth',
          background: 'linear-gradient(to bottom, #0f172a, #1e293b)'
        }}
      >
        {filteredMessages?.map((msg, i) => {
          // Color coding for different message types
          let textColor = 'text-green-400'
          if (msg.toLowerCase().includes('error')) textColor = 'text-red-400'
          else if (msg.toLowerCase().includes('warning')) textColor = 'text-yellow-400'
          else if (msg.toLowerCase().includes('success') || msg.toLowerCase().includes('completed')) textColor = 'text-green-500'
          else if (msg.toLowerCase().includes('gpu') || msg.toLowerCase().includes('cuda')) textColor = 'text-blue-400'
          else if (msg.toLowerCase().includes('device:')) textColor = 'text-purple-400'

          return (
            <div key={i} className={`${textColor} leading-relaxed`}>
              <span className="text-slate-500 mr-2">
                {new Date().toLocaleTimeString('th-TH', { 
                  hour12: false, 
                  hour: '2-digit', 
                  minute: '2-digit', 
                  second: '2-digit' 
                })}
              </span>
              {msg}
            </div>
          )
        })}
        
        {(!filteredMessages || filteredMessages.length === 0) && (
          <div className="text-slate-500 text-center py-4">
            {isConnected ? t('realtime.waitingToStart') : t('realtime.disconnectedFromServer')}
          </div>
        )}
        
        {!isExpanded && messages && messages.length > filteredMessages.length && (
          <div className="text-slate-500 text-center py-2 border-t border-slate-700 mt-2">
            {messages.length - filteredMessages.length} {t('realtime.moreMessages')}
          </div>
        )}
      </div>
    </div>
  )
}
