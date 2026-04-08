import { Bot, Clock, Cpu, Loader2, Wrench } from 'lucide-react';
import type { AgentInfo } from '@/types';

interface Props {
  agent: AgentInfo;
}

const MODEL_BADGE: Record<string, { cls: string; label: string }> = {
  opus: { cls: 'badge-gold', label: 'Opus' },
  sonnet: { cls: 'badge-silver', label: 'Sonnet' },
  haiku: { cls: 'badge-bronze', label: 'Haiku' },
};

function getModelBadge(model: string) {
  const lower = model.toLowerCase();
  if (lower.includes('opus')) return MODEL_BADGE.opus;
  if (lower.includes('sonnet')) return MODEL_BADGE.sonnet;
  if (lower.includes('haiku')) return MODEL_BADGE.haiku;
  return { cls: 'bg-surface-light text-text-muted', label: model };
}

const STATUS_CONFIG: Record<string, { color: string; label: string }> = {
  idle: { color: 'bg-text-muted/50', label: 'Idle' },
  working: { color: 'bg-gold', label: 'Working' },
  done: { color: 'bg-success', label: 'Done' },
  error: { color: 'bg-error', label: 'Error' },
};

export function AgentCard({ agent }: Props) {
  const modelBadge = getModelBadge(agent.model);
  const statusCfg = STATUS_CONFIG[agent.status] ?? STATUS_CONFIG.idle;
  const isWorking = agent.status === 'working';

  return (
    <div
      className={`rounded-lg border p-4 transition-all ${
        isWorking
          ? 'border-gold/40 bg-gold/5 gold-glow'
          : 'border-border bg-surface hover:border-border/80'
      }`}
    >
      {/* Top row */}
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-2">
          <div
            className={`w-8 h-8 rounded-lg flex items-center justify-center ${
              isWorking ? 'bg-gold/20' : 'bg-surface-light'
            }`}
          >
            {isWorking ? (
              <Loader2 size={16} className="text-gold animate-spin" />
            ) : (
              <Bot size={16} className={agent.status === 'error' ? 'text-error' : 'text-text-muted'} />
            )}
          </div>
          <div>
            <div className="font-medium text-sm">{agent.display_name || agent.name}</div>
            <div className="text-[10px] text-text-muted font-mono">{agent.id}</div>
          </div>
        </div>

        {/* Status */}
        <div className="flex items-center gap-1.5">
          <span className={`w-2 h-2 rounded-full ${statusCfg.color} ${isWorking ? 'animate-pulse' : ''}`} />
          <span className="text-[10px] text-text-muted">{statusCfg.label}</span>
        </div>
      </div>

      {/* Model + Phase */}
      <div className="flex items-center gap-2 mb-3">
        <span className={`badge ${modelBadge.cls}`}>
          <Cpu size={10} className="mr-1" />
          {modelBadge.label}
        </span>
        <span className="badge bg-surface-light text-text-muted">
          {agent.phase}
        </span>
      </div>

      {/* Tools */}
      <div className="flex items-center gap-1.5 mb-3 text-xs text-text-muted">
        <Wrench size={11} />
        <span>{agent.tools.length} tools</span>
      </div>

      {/* Current task */}
      {agent.current_task && (
        <div className="text-xs text-text-muted bg-background rounded p-2 mb-2 line-clamp-2">
          {agent.current_task}
        </div>
      )}

      {/* Last activity */}
      {agent.last_activity && (
        <div className="flex items-center gap-1.5 text-[10px] text-text-muted/50">
          <Clock size={10} />
          {new Date(agent.last_activity).toLocaleTimeString()}
        </div>
      )}
    </div>
  );
}
