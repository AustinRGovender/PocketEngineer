import { useCallback, useEffect, useRef, useState } from 'react';
import type { ChatMessage, ChatEvent, ChatEventType } from '@/types';
import { useChatStore } from '@/stores/chatStore';

const WS_URL = import.meta.env.VITE_WS_URL || `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws/chat`;

const RECONNECT_INTERVAL = 3000;
const MAX_RECONNECT_ATTEMPTS = 10;

interface UseChatReturn {
  messages: ChatMessage[];
  sendMessage: (content: string) => void;
  isConnected: boolean;
  reconnect: () => void;
  isTyping: boolean;
}

export function useChat(): UseChatReturn {
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectAttemptsRef = useRef(0);
  const reconnectTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const [isConnected, setIsConnected] = useState(false);

  const { messages, isTyping, addMessage, setTyping } = useChatStore();

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    try {
      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;

      ws.onopen = () => {
        setIsConnected(true);
        reconnectAttemptsRef.current = 0;
      };

      ws.onmessage = (event) => {
        try {
          const chatEvent: ChatEvent = JSON.parse(event.data);
          handleEvent(chatEvent);
        } catch {
          console.error('Failed to parse WS message:', event.data);
        }
      };

      ws.onclose = () => {
        setIsConnected(false);
        setTyping(false);
        scheduleReconnect();
      };

      ws.onerror = () => {
        ws.close();
      };
    } catch {
      scheduleReconnect();
    }
  }, []);

  const handleEvent = useCallback((event: ChatEvent) => {
    const message: ChatMessage = {
      id: crypto.randomUUID(),
      type: event.type,
      content: event.data.content,
      timestamp: event.timestamp || new Date().toISOString(),
      metadata: event.data.metadata,
    };

    switch (event.type as ChatEventType) {
      case 'assistant_message':
        setTyping(false);
        addMessage(message);
        break;

      case 'agent_delegation':
      case 'phase_change':
      case 'tool_use':
      case 'system':
      case 'error':
        addMessage(message);
        break;

      default:
        addMessage(message);
    }
  }, [addMessage, setTyping]);

  const scheduleReconnect = useCallback(() => {
    if (reconnectAttemptsRef.current >= MAX_RECONNECT_ATTEMPTS) return;

    if (reconnectTimerRef.current) {
      clearTimeout(reconnectTimerRef.current);
    }

    reconnectTimerRef.current = setTimeout(() => {
      reconnectAttemptsRef.current += 1;
      connect();
    }, RECONNECT_INTERVAL);
  }, [connect]);

  const sendMessage = useCallback(
    (content: string) => {
      if (!content.trim()) return;

      const userMessage: ChatMessage = {
        id: crypto.randomUUID(),
        type: 'user_message',
        content: content.trim(),
        timestamp: new Date().toISOString(),
      };

      addMessage(userMessage);
      setTyping(true);

      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(
          JSON.stringify({
            type: 'user_message',
            data: { content: content.trim() },
          })
        );
      }
    },
    [addMessage, setTyping]
  );

  const reconnect = useCallback(() => {
    reconnectAttemptsRef.current = 0;
    if (wsRef.current) {
      wsRef.current.close();
    }
    connect();
  }, [connect]);

  useEffect(() => {
    connect();

    return () => {
      if (reconnectTimerRef.current) {
        clearTimeout(reconnectTimerRef.current);
      }
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [connect]);

  return { messages, sendMessage, isConnected, reconnect, isTyping };
}
