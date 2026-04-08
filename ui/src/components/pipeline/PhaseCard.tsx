import { useState } from 'react';
import {
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Circle,
  Clock,
  FileText,
  Loader2,
  ShieldAlert,
  XCircle,
} from 'lucide-react';
import type { PhaseState, PhaseStatus } from '@/types';

interface Props {
  phase: PhaseState;
}

const STATUS_CONFIG: Record<PhaseStatus, { icon: typeof Circle; color: string; label: string }> = {
  pending: { icon: Circle, color: 'text-text-muted', label: 'Pending' },
  in_progress: { icon: Loader2, color: 'text-gold', label: 'In Progress' },
  passed: { icon: CheckCircle2, color: 'text-success', label: 'Passed' },
  failed: { icon: XCircle, color: 'text-error', label: 'Failed' },
  blocked: { icon: ShieldAlert, color: 'text-warning', label: 'Blocked' },
  skipped: { icon: Circle, color: 'text-text-muted/40', label: 'Skipped' },
};

export function PhaseCard({ phase }: Props) {
  const [expanded, setExpanded] = useState(false);
  const config = STATUS_CONFIG[phase.status];
  const Icon = config.icon;
  const isActive = phase.status === 'in_progress';

  return (
    <div
      className={`rounded-lg border transition-all ${
        isActive
          ? 'border-gold/50 gold-glow bg-gold/5'
          : 'border-border bg-surface hover:border-border/80'
      }`}
    >
      {/* Header */}
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center gap-3 p-4 text-left"
      >
        <Icon
          size={18}
          className={`${config.color} ${isActive ? 'animate-spin' : ''} flex-shrink-0`}
        />
        <div className="flex-1 min-w-0">
          <div className="font-medium text-sm truncate">
            {phase.display_name || phase.name}
          </div>
          {phase.agent_id && (
            <div className="text-[11px] text-text-muted truncate mt-0.5">
              Agent: {phase.agent_id}
            </div>
          )}
        </div>
        <span className={`badge ${
          phase.status === 'passed' ? 'badge-success' :
          phase.status === 'failed' ? 'badge-error' :
          phase.status === 'in_progress' ? 'badge-gold' :
          phase.status === 'blocked' ? 'badge-warning' :
          'bg-surface-light text-text-muted'
        }`}>
          {config.label}
        </span>
        {expanded ? <ChevronDown size={14} className="text-text-muted" /> : <ChevronRight size={14} className="text-text-muted" />}
      </button>

      {/* Expanded details */}
      {expanded && (
        <div className="px-4 pb-4 space-y-3 border-t border-border/50 pt-3 animate-fade-in">
          {/* Timing */}
          {phase.started_at && (
            <div className="flex items-center gap-2 text-xs text-text-muted">
              <Clock size={12} />
              <span>
                Started: {new Date(phase.started_at).toLocaleTimeString()}
                {phase.completed_at && (
                  <> | Completed: {new Date(phase.completed_at).toLocaleTimeString()}</>
                )}
              </span>
            </div>
          )}

          {/* Required artifacts */}
          {phase.required_artifacts.length > 0 && (
            <div>
              <div className="text-[10px] text-text-muted uppercase tracking-wider mb-1.5">
                Required Artifacts
              </div>
              <div className="space-y-1">
                {phase.required_artifacts.map((artifact) => {
                  const produced = phase.produced_artifacts.includes(artifact);
                  return (
                    <div
                      key={artifact}
                      className="flex items-center gap-2 text-xs"
                    >
                      {produced ? (
                        <CheckCircle2 size={12} className="text-success" />
                      ) : (
                        <Circle size={12} className="text-text-muted/40" />
                      )}
                      <FileText size={12} className="text-text-muted" />
                      <span className={produced ? 'text-text' : 'text-text-muted'}>
                        {artifact}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Quality gate */}
          {phase.quality_gate && (
            <div>
              <div className="text-[10px] text-text-muted uppercase tracking-wider mb-1.5">
                Quality Gate
              </div>
              <div className={`text-xs ${phase.quality_gate.passed ? 'text-success' : 'text-error'}`}>
                {phase.quality_gate.passed ? 'PASSED' : 'FAILED'}
                {' -- '}
                {phase.quality_gate.checks.filter((c) => c.passed).length}/
                {phase.quality_gate.checks.length} checks passed
              </div>
            </div>
          )}

          {/* Error */}
          {phase.error && (
            <div className="text-xs text-error bg-error/10 rounded p-2">
              {phase.error}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
