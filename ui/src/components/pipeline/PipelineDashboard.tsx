import { usePipelineStore } from '@/stores/pipelineStore';
import { PhaseCard } from './PhaseCard';
import { QualityGateIndicator } from './QualityGateIndicator';
import { Activity, BarChart3 } from 'lucide-react';

export function PipelineDashboard() {
  const pipeline = usePipelineStore((s) => s.pipeline);
  const progressPercent = usePipelineStore((s) => s.progressPercent);

  if (!pipeline) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-center">
        <Activity size={48} className="text-text-muted/30 mb-4" />
        <h2 className="text-lg font-semibold text-text-muted mb-2">No Active Pipeline</h2>
        <p className="text-sm text-text-muted/70">
          Start a pipeline from the chat to see the dashboard.
        </p>
      </div>
    );
  }

  const percent = progressPercent();

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold text-text flex items-center gap-2">
            <BarChart3 size={20} className="text-gold" />
            Pipeline Dashboard
          </h1>
          <p className="text-sm text-text-muted mt-1">
            ID: <span className="font-mono text-xs">{pipeline.id}</span>
          </p>
        </div>

        <div className="text-right">
          <div className="text-2xl font-bold text-gold">{percent}%</div>
          <div className="text-xs text-text-muted">Complete</div>
        </div>
      </div>

      {/* Progress bar */}
      <div className="h-2 bg-surface-light rounded-full overflow-hidden border border-border">
        <div
          className="h-full bg-gradient-to-r from-gold-dark to-gold rounded-full transition-all duration-700"
          style={{ width: `${percent}%` }}
        />
      </div>

      {/* Phase grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {pipeline.phases.map((phase) => (
          <PhaseCard key={phase.name} phase={phase} />
        ))}
      </div>

      {/* Quality Gates Summary */}
      <div>
        <h2 className="text-sm font-semibold text-text-muted uppercase tracking-wider mb-3">
          Quality Gates
        </h2>
        <div className="flex flex-wrap gap-3">
          {pipeline.phases
            .filter((p) => p.quality_gate)
            .map((p) => (
              <QualityGateIndicator
                key={p.name}
                phase={p.name}
                gate={p.quality_gate!}
              />
            ))}
          {pipeline.phases.filter((p) => p.quality_gate).length === 0 && (
            <p className="text-sm text-text-muted/50">No quality gates evaluated yet.</p>
          )}
        </div>
      </div>
    </div>
  );
}
