import { Activity, Circle, Monitor } from 'lucide-react';
import { usePipelineStore } from '@/stores/pipelineStore';
import { useConfigStore } from '@/stores/configStore';
import { BackendSelector } from '../config/BackendSelector';

export function Header() {
  const pipeline = usePipelineStore((s) => s.pipeline);
  const backend = useConfigStore((s) => s.backend);

  const statusColor: Record<string, string> = {
    idle: 'text-text-muted',
    running: 'text-gold',
    completed: 'text-success',
    failed: 'text-error',
    paused: 'text-warning',
  };

  const statusLabel = pipeline?.status ?? 'idle';

  return (
    <header className="h-12 flex-shrink-0 border-b border-border bg-surface flex items-center justify-between px-4">
      {/* Left: pipeline status */}
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2 text-sm">
          <Activity size={14} className="text-text-muted" />
          <span className="text-text-muted">Pipeline:</span>
          <span className={`font-medium ${statusColor[statusLabel]}`}>
            {statusLabel.charAt(0).toUpperCase() + statusLabel.slice(1)}
          </span>
          {statusLabel === 'running' && (
            <Circle size={6} className="text-gold fill-gold animate-pulse" />
          )}
        </div>

        {pipeline?.current_phase && (
          <div className="flex items-center gap-2 text-sm">
            <Monitor size={14} className="text-text-muted" />
            <span className="text-text-muted">Phase:</span>
            <span className="text-gold font-medium">{pipeline.current_phase}</span>
          </div>
        )}
      </div>

      {/* Right: backend selector + info */}
      <div className="flex items-center gap-4">
        <BackendSelector />

        <div className="flex items-center gap-1.5 text-xs text-text-muted">
          <span className="w-1.5 h-1.5 rounded-full bg-success" />
          <span>Backend {backend.toUpperCase()}</span>
        </div>
      </div>
    </header>
  );
}
