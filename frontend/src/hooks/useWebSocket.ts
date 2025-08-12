import { useCallback, useRef, useState } from 'react'

interface UseWebSocketResult {
  messages: string[]
  sendMessage: (data: string) => void
  isConnected: boolean
  connect: (url: string) => void
  disconnect: () => void
}

export function useWebSocket(): UseWebSocketResult {
  const wsRef = useRef<WebSocket | null>(null)
  const [messages, setMessages] = useState<string[]>([])
  const [isConnected, setIsConnected] = useState(false)

  const connect = useCallback((url: string) => {
    try {
      if (wsRef.current) {
        wsRef.current.close()
        wsRef.current = null
      }
      const ws = new WebSocket(url)
      wsRef.current = ws
      ws.onopen = () => setIsConnected(true)
      ws.onclose = () => setIsConnected(false)
      ws.onerror = () => setIsConnected(false)
      ws.onmessage = (evt) => {
        try {
          // Keep raw payload; caller may parse JSON
          setMessages((prev) => [...prev.slice(-199), evt.data])
        } catch {
          // ignore
        }
      }
    } catch {
      setIsConnected(false)
    }
  }, [])

  const disconnect = useCallback(() => {
    try {
      wsRef.current?.close()
      wsRef.current = null
    } catch {
      // ignore
    } finally {
      setIsConnected(false)
    }
  }, [])

  const sendMessage = useCallback((data: string) => {
    try {
      wsRef.current?.send(data)
    } catch {
      // ignore
    }
  }, [])

  return { messages, sendMessage, isConnected, connect, disconnect }
}


