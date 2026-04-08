import { usePipelineStore } from '@/stores/pipelineStore';
import type { PhaseStatus } from '@/types';

const TIMELINE_PHASES = [
  { key: 'requirements', label: 'REQ' },
  { key: 'architecture', label: 'ARCH' },
  { key: 'implementation', label: 'IMPL' },
  { key: 'code_review', label: 'REVIEW' },
  { key: 'testing', label: 'TEST' },
  { key: 'security', label: 'SEC' },
  { key: 'documentation', label: 'DOC' },
  { key: 'ops', label: 'OPS' },
  { key: 'monitoring', label: 'MON' },
  { key: 'delivery', label: 'DELIVERY' },
];

const NODE_COLORS: Record<PhaseStatus, string> = {
  pending: 'bg-surface-light border-border text-text-muted',
  in_progress: 'bg-gold/20 border-gold text-gold gold-border-glow',
  passed: 'bg-success/20 border-success text-success',
  failed: 'bg-error/20 border-error text-error',
  blocked: 'bg-warning/20 border-warning text-warning',
  skipped: 'bg-surface-light border-border/50 text-text-muted/40',
};

const CONNECTOR_COLORS: Record<PhaseStatus, string> = {
  pending: 'bg-border',
  in_progress: 'bg-gold animate-pulse',
  passed: 'bg-success',
  failed: 'bg-error',
  blocked: 'bg-warning',
  skipped: 'bg-border/40',
};

export function PhaseTimeline() {
  const pipeline = usePipelineStore((s) => s.pipeline);

  const getStatus = (key: string): PhaseStatus => {
    if (!pipeline) return 'pending';
    const phase = pipeline.phases.find((p) => p.name === key);
    return phase?.status ?? 'pending';
  };

  return (
    <div className="px-4 py-3 overflow-x-auto">
      <div className="flex items-center justify-center gap-0 min-w-max">
        {TIMELINE_PHASES.map((phase, i) => {
          const status = getStatus(phase.key);
          return (
            <div key={phase.key} className="flex items-center">
              {/* Node */}
              <div
                className={`flex items-center justify-center px-3 py-1.5 rounded border text-[10px] font-mono font-semibold uppercase tracking-wider transition-all cursor-default ${NODE_COLORS[status]}`}
                title={phase.key}
              >
                {phase.label}
              </div>

              {/* Connector arrow */}
              {i < TIMELINE_PHASES.length - 1 && (
                <div className="flex items-center mx-1">
                  <div
                    className={`h-[2px] w-6 ${CONNECTOR_COLORS[getStatus(TIMELINE_PHASES[i + 1].key)]} transition-all`}
                  />
                  <div
                    className={`w-0 h-0 border-t-[3px] border-t-transparent border-b-[3px] border-b-transparent border-l-[5px] ${
                      getStatus(TIMELINE_PHASES[i + 1].key) === 'passed'
                        ? 'border-l-success'
                        : getStatus(TIMELINE_PHASES[i + 1].key) === 'in_progress'
                        ? 'border-l-gold'
                        : 'border-l-border'
                    }`}
                  />
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
