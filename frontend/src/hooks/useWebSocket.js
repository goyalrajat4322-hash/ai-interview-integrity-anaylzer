/**
 * useWebSocket — Custom React hook for real-time WebSocket communication.
 * Manages connection lifecycle, message sending, and reconnection.
 */
import { useState, useEffect, useRef, useCallback } from 'react';

const WS_URL = `ws://${window.location.hostname}:8000/ws/analyze`;

export function useWebSocket() {
  const [isConnected, setIsConnected] = useState(false);
  const [lastMessage, setLastMessage] = useState(null);
  const [sessionId, setSessionId] = useState(null);
  const [error, setError] = useState(null);
  const wsRef = useRef(null);
  const reconnectTimer = useRef(null);

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    try {
      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;

      ws.onopen = () => {
        setIsConnected(true);
        setError(null);
        console.log('[WS] Connected to analysis server');
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          setLastMessage(data);

          if (data.type === 'session_started') {
            setSessionId(data.session_id);
          } else if (data.type === 'session_ended') {
            setSessionId(null);
          }
        } catch (e) {
          console.error('[WS] Parse error:', e);
        }
      };

      ws.onclose = (event) => {
        setIsConnected(false);
        console.log('[WS] Disconnected:', event.code);
        // Auto-reconnect after 3s
        reconnectTimer.current = setTimeout(connect, 3000);
      };

      ws.onerror = (event) => {
        setError('Connection failed. Is the backend running?');
        console.error('[WS] Error:', event);
      };
    } catch (e) {
      setError(e.message);
    }
  }, []);

  const disconnect = useCallback(() => {
    clearTimeout(reconnectTimer.current);
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setIsConnected(false);
    setSessionId(null);
  }, []);

  const sendMessage = useCallback((data) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data));
    }
  }, []);

  const startSession = useCallback((candidateName = 'Unknown') => {
    const token = localStorage.getItem('token');
    sendMessage({ type: 'start_session', candidate_name: candidateName, token });
  }, [sendMessage]);

  const endSession = useCallback(() => {
    sendMessage({ type: 'end_session' });
  }, [sendMessage]);

  const sendAnalysis = useCallback((frameBase64, audioBase64) => {
    sendMessage({
      type: 'analyze',
      frame: frameBase64,
      audio: audioBase64 || '',
      timestamp: Date.now() / 1000,
    });
  }, [sendMessage]);

  useEffect(() => {
    connect();
    return () => disconnect();
  }, [connect, disconnect]);

  return {
    isConnected,
    lastMessage,
    sessionId,
    error,
    startSession,
    endSession,
    sendAnalysis,
    connect,
    disconnect,
  };
}
