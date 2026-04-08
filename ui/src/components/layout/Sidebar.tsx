import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ChevronDown,
  ChevronRight,
  Cpu,
  LayoutDashboard,
  Play,
  Settings,
  Users,
  Zap,
} from 'lucide-react';
import { usePipelineStore } from '@/stores/pipelineStore';
import type { PhaseStatus } from '@/types';

const PHASE_LABELS: Record<string, string> = {
  requirements: 'Requirements',
  architecture: 'Architecture',
  implementation: 'Implementation',
  code_review: 'Code Review',
  testing: 'Testing',
  security: 'Security Audit',
  documentation: 'Documentation',
  ops: 'DevOps / CI-CD',
  monitoring: 'Monitoring',
  delivery: 'Delivery',
  post_deploy: 'Post-Deploy',
};

function StatusDot({ status }: { status: PhaseStatus }) {
  const cls: Record<PhaseStatus, string> = {
    pending: 'status-dot status-dot-pending',
    in_progress: 'status-dot status-dot-active',
    passed: 'status-dot status-dot-passed',
    failed: 'status-dot status-dot-failed',
    blocked: 'status-dot status-dot-blocked',
    skipped: 'status-dot status-dot-pending opacity-40',
  };
  return <span className={cls[status]} />;
}

export function Sidebar() {
  const navigate = useNavigate();
  const pipeline = usePipelineStore((s) => s.pipeline);
  const agents = usePipelineStore((s) => s.agents);

  const [phasesOpen, setPhasesOpen] = useState(true);
  const [agentsOpen, setAgentsOpen] = useState(true);

  return (
    <div className="flex flex-col h-full">
      {/* Logo */}
      <div className="px-4 py-5 border-b border-border">
        <button onClick={() => navigate('/')} className="flex items-center gap-2 group">
          <Zap className="text-gold" size={22} />
          <span className="text-lg font-semibold text-gold text-gold-glow tracking-tight">
            PocketEngineer
          </span>
        </button>
        <p className="text-[10px] text-text-muted mt-1 uppercase tracking-widest">
          AI Development Pipeline
        </p>
      </div>

      {/* Quick Actions */}
      <div className="px-3 py-3 border-b border-border space-y-1">
        <button
          onClick={() => navigate('/')}
          className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-text-muted hover:text-text hover:bg-surface-light transition-colors"
        >
          <Cpu size={15} />
          Chat
        </button>
        <button
          onClick={() => navigate('/pipeline')}
          className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-text-muted hover:text-text hover:bg-surface-light transition-colors"
        >
          <LayoutDashboard size={15} />
          Pipeline Dashboard
        </button>
        <button
          onClick={() => navigate('/agents')}
          className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-text-muted hover:text-text hover:bg-surface-light transition-colors"
        >
          <Users size={15} />
          Agents
        </button>
        <button
          onClick={() => navigate('/config/tools')}
          className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-text-muted hover:text-text hover:bg-surface-light transition-colors"
        >
          <Settings size={15} />
          Configuration
        </button>
      </div>

      {/* Phases */}
      <div className="flex-1 overflow-y-auto">
        <button
          onClick={() => setPhasesOpen(!phasesOpen)}
          className="w-full flex items-center justify-between px-4 py-2.5 text-xs font-semibold uppercase tracking-wider text-text-muted hover:text-text transition-colors"
        >
          <span>Pipeline Phases</span>
          {phasesOpen ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
        </button>

        {phasesOpen && (
          <div className="px-3 pb-2 space-y-0.5 animate-fade-in">
            {pipeline?.phases.map((phase) => (
              <div
                key={phase.name}
                className={`flex items-center gap-2.5 px-3 py-1.5 rounded text-sm cursor-pointer transition-colors ${
                  phase.status === 'in_progress'
                    ? 'bg-gold/10 text-gold'
                    : 'text-text-muted hover:text-text hover:bg-surface-light'
                }`}
              >
                <StatusDot status={phase.status} />
                <span className="truncate">
                  {PHASE_LABELS[phase.name] || phase.display_name || phase.name}
                </span>
              </div>
            )) ?? (
              <div className="px-3 py-4 text-xs text-text-muted text-center">
                No active pipeline.
                <br />
                <button
                  onClick={() => navigate('/')}
                  className="inline-flex items-center gap-1 mt-2 text-gold hover:text-gold-light"
                >
                  <Play size={12} />
                  Start one via chat
                </button>
              </div>
            )}
          </div>
        )}

        {/* Agents */}
        <button
          onClick={() => setAgentsOpen(!agentsOpen)}
          className="w-full flex items-center justify-between px-4 py-2.5 text-xs font-semibold uppercase tracking-wider text-text-muted hover:text-text transition-colors"
        >
          <span>Agents</span>
          {agentsOpen ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
        </button>

        {agentsOpen && (
          <div className="px-3 pb-2 space-y-0.5 animate-fade-in">
            {agents.length > 0 ? (
              agents.map((agent) => {
                const statusColor: Record<string, string> = {
                  idle: 'text-text-muted',
                  working: 'text-gold',
                  done: 'text-success',
                  error: 'text-error',
                };
                return (
                  <div
                    key={agent.id}
                    className="flex items-center gap-2.5 px-3 py-1.5 rounded text-sm text-text-muted hover:text-text hover:bg-surface-light transition-colors cursor-pointer"
                  >
                    <span
                      className={`w-1.5 h-1.5 rounded-full ${
                        agent.status === 'working'
                          ? 'bg-gold animate-pulse'
                          : agent.status === 'done'
                          ? 'bg-success'
                          : agent.status === 'error'
                          ? 'bg-error'
                          : 'bg-text-muted/50'
                      }`}
                    />
                    <span className="truncate flex-1">{agent.display_name || agent.name}</span>
                    <span className={`text-[10px] ${statusColor[agent.status]}`}>
                      {agent.status}
                    </span>
                  </div>
                );
              })
            ) : (
              <div className="px-3 py-4 text-xs text-text-muted text-center">
                No agents active.
              </div>
            )}
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="px-4 py-3 border-t border-border">
        <div className="text-[10px] text-text-muted/50 text-center">
          PocketEngineer v0.1.0
        </div>
      </div>
    </div>
  );
}
