import { useState, useRef, useEffect } from 'react';
import { ChevronDown, AlertTriangle, Cpu } from 'lucide-react';
import { useConfigStore } from '@/stores/configStore';
import { usePipelineStore } from '@/stores/pipelineStore';
import { apiClient } from '@/api/client';

export function BackendSelector() {
  const backend = useConfigStore((s) => s.backend);
  const setBackend = useConfigStore((s) => s.setBackend);
  const pipeline = usePipelineStore((s) => s.pipeline);
  const [open, setOpen] = useState(false);
  const [showWarning, setShowWarning] = useState(false);
  const [pendingBackend, setPendingBackend] = useState<'v1' | 'v2' | null>(null);
  const ref = useRef<HTMLDivElement>(null);

  const isActive = pipeline?.status === 'running';

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleSelect = async (value: 'v1' | 'v2') => {
    if (value === backend) {
      setOpen(false);
      return;
    }

    if (isActive) {
      setPendingBackend(value);
      setShowWarning(true);
      setOpen(false);
      return;
    }

    await doSwitch(value);
  };

  const doSwitch = async (value: 'v1' | 'v2') => {
    try {
      await apiClient.setBackend(value);
      setBackend(value);
    } catch {
      // Optimistic update even if API fails (for offline dev)
      setBackend(value);
    }
    setOpen(false);
    setShowWarning(false);
    setPendingBackend(null);
  };

  const labels: Record<string, string> = {
    v1: 'V1 - Claude Code',
    v2: 'V2 - Agent SDK',
  };

  return (
    <>
      <div ref={ref} className="relative">
        <button
          onClick={() => setOpen(!open)}
          className="flex items-center gap-2 px-3 py-1.5 rounded-lg border border-border bg-surface hover:border-gold/30 transition-colors text-xs"
        >
          <Cpu size={12} className="text-gold" />
          <span className="text-text">{labels[backend]}</span>
          <ChevronDown size={12} className="text-text-muted" />
        </button>

        {open && (
          <div className="absolute right-0 top-full mt-1 bg-surface border border-border rounded-lg shadow-lg z-50 min-w-[180px] overflow-hidden animate-fade-in">
            {(['v1', 'v2'] as const).map((value) => (
              <button
                key={value}
                onClick={() => handleSelect(value)}
                className={`w-full text-left px-4 py-2.5 text-xs hover:bg-surface-light transition-colors flex items-center justify-between ${
                  value === backend ? 'text-gold bg-gold/5' : 'text-text'
                }`}
              >
                <span>{labels[value]}</span>
                {value === backend && (
                  <span className="w-1.5 h-1.5 rounded-full bg-gold" />
                )}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Warning modal */}
      {showWarning && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 animate-fade-in">
          <div className="bg-surface border border-border rounded-xl p-6 max-w-sm w-full mx-4 shadow-2xl">
            <div className="flex items-center gap-3 mb-4">
              <AlertTriangle size={20} className="text-warning" />
              <h3 className="font-semibold text-text">Switch Backend?</h3>
            </div>
            <p className="text-sm text-text-muted mb-6">
              A pipeline is currently running. Switching backends may cause unexpected behavior or data loss.
              Are you sure you want to switch to{' '}
              <span className="text-gold font-medium">{pendingBackend ? labels[pendingBackend] : ''}</span>?
            </p>
            <div className="flex justify-end gap-3">
              <button
                onClick={() => {
                  setShowWarning(false);
                  setPendingBackend(null);
                }}
                className="px-4 py-2 text-xs text-text-muted hover:text-text transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={() => pendingBackend && doSwitch(pendingBackend)}
                className="px-4 py-2 text-xs bg-warning text-background rounded-lg font-medium hover:bg-warning/80 transition-colors"
              >
                Switch Anyway
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
