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
  const connectingRef = useRef(false) // Prevent multiple simultaneous connection attempts

  const connect = useCallback((url: string) => {
    try {
      // Prevent multiple connection attempts
      if (connectingRef.current || wsRef.current?.readyState === WebSocket.OPEN) {
        console.log('🔌 Connection already in progress or established, skipping...');
        return;
      }
      
      console.log('🔌 Attempting WebSocket connection to:', url);
      connectingRef.current = true;
      
      if (wsRef.current) {
        console.log('🔌 Closing existing WebSocket connection');
        wsRef.current.close()
        wsRef.current = null
      }
      
      const ws = new WebSocket(url)
      wsRef.current = ws
      
      ws.onopen = () => {
        console.log('✅ WebSocket connected successfully');
        setIsConnected(true);
        connectingRef.current = false;
      }
      
      ws.onclose = (event) => {
        console.log('🔌 WebSocket closed:', event.code, event.reason);
        setIsConnected(false);
        connectingRef.current = false;
        wsRef.current = null;
      }
      
      ws.onerror = (error) => {
        console.error('❌ WebSocket error:', error);
        setIsConnected(false);
        connectingRef.current = false;
        wsRef.current = null;
      }
      
      ws.onmessage = (evt) => {
        try {
          console.log('📨 WebSocket message received:', evt.data);
          // Keep raw payload; caller may parse JSON
          setMessages((prev) => [...prev.slice(-199), evt.data])
        } catch (error) {
          console.error('❌ Error processing WebSocket message:', error);
        }
      }
    } catch (error) {
      console.error('❌ Failed to create WebSocket connection:', error);
      setIsConnected(false)
      connectingRef.current = false;
    }
  }, [])

  const disconnect = useCallback(() => {
    try {
      if (wsRef.current) {
        wsRef.current.close()
        wsRef.current = null
      }
    } catch {
      // ignore
    } finally {
      setIsConnected(false)
      connectingRef.current = false;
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


