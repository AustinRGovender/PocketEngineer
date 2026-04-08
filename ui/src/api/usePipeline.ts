import { useCallback, useEffect, useRef, useState } from 'react';
import type { PipelineState, PhaseState } from '@/types';
import { usePipelineStore } from '@/stores/pipelineStore';

const BASE_URL = import.meta.env.VITE_API_URL || '/api';
const RECONNECT_INTERVAL = 5000;

interface UsePipelineReturn {
  pipelineState: PipelineState | null;
  phases: PhaseState[];
  currentPhase: string | null;
  isStreaming: boolean;
  connect: (pipelineId: string) => void;
  disconnect: () => void;
}

export function usePipeline(): UsePipelineReturn {
  const eventSourceRef = useRef<EventSource | null>(null);
  const reconnectTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const pipelineIdRef = useRef<string | null>(null);

  const [isStreaming, setIsStreaming] = useState(false);
  const { pipeline, setPipeline, updatePhase } = usePipelineStore();

  const connectToSSE = useCallback((pipelineId: string) => {
    pipelineIdRef.current = pipelineId;

    if (eventSourceRef.current) {
      eventSourceRef.current.close();
    }

    const url = `${BASE_URL}/pipeline/${pipelineId}/events`;
    const es = new EventSource(url);
    eventSourceRef.current = es;

    es.onopen = () => {
      setIsStreaming(true);
    };

    es.addEventListener('state', (event) => {
      try {
        const state: PipelineState = JSON.parse(event.data);
        setPipeline(state);
      } catch {
        console.error('Failed to parse pipeline state:', event.data);
      }
    });

    es.addEventListener('phase_update', (event) => {
      try {
        const phase: PhaseState = JSON.parse(event.data);
        updatePhase(phase);
      } catch {
        console.error('Failed to parse phase update:', event.data);
      }
    });

    es.addEventListener('complete', () => {
      setIsStreaming(false);
      es.close();
    });

    es.addEventListener('error', () => {
      setIsStreaming(false);
      es.close();
    });

    es.onerror = () => {
      setIsStreaming(false);
      es.close();

      // Schedule reconnect
      if (pipelineIdRef.current) {
        reconnectTimerRef.current = setTimeout(() => {
          if (pipelineIdRef.current) {
            connectToSSE(pipelineIdRef.current);
          }
        }, RECONNECT_INTERVAL);
      }
    };
  }, [setPipeline, updatePhase]);

  const disconnect = useCallback(() => {
    pipelineIdRef.current = null;
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }
    if (reconnectTimerRef.current) {
      clearTimeout(reconnectTimerRef.current);
      reconnectTimerRef.current = null;
    }
    setIsStreaming(false);
  }, []);

  useEffect(() => {
    return () => {
      disconnect();
    };
  }, [disconnect]);

  return {
    pipelineState: pipeline,
    phases: pipeline?.phases ?? [],
    currentPhase: pipeline?.current_phase ?? null,
    isStreaming,
    connect: connectToSSE,
    disconnect,
  };
}
