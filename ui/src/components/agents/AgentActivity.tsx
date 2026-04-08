import { Bot, Wrench } from 'lucide-react';
import type { AgentInfo } from '@/types';

interface ActivityEntry {
  id: string;
  timestamp: string;
  agentName: string;
  agentId: string;
  tool: string;
  description: string;
}

interface Props {
  agents: AgentInfo[];
}

const AGENT_COLORS: Record<string, string> = {
  requirements: 'text-info',
  architecture: 'text-gold',
  implementation: 'text-success',
  code_review: 'text-warning',
  testing: 'text-error',
  security: 'text-red-400',
  documentation: 'text-blue-400',
  ops: 'text-purple-400',
  monitoring: 'text-cyan-400',
  delivery: 'text-emerald-400',
};

export function AgentActivity({ agents }: Props) {
  // Build activity feed from agents with current tasks
  const activities: ActivityEntry[] = agents
    .filter((a) => a.current_task || a.status === 'working')
    .map((a) => ({
      id: a.id,
      timestamp: a.last_activity ?? new Date().toISOString(),
      agentName: a.display_name || a.name,
      agentId: a.id,
      tool: a.tools[0] ?? 'thinking',
      description: a.current_task ?? `${a.display_name || a.name} is working...`,
    }))
    .sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime());

  if (activities.length === 0) {
    return (
      <div className="text-xs text-text-muted/50 text-center py-8">
        No recent agent activity
      </div>
    );
  }

  return (
    <div className="space-y-1">
      <div className="text-[10px] text-text-muted uppercase tracking-wider font-semibold px-1 mb-2">
        Live Activity Feed
      </div>
      {activities.map((entry) => {
        const color = AGENT_COLORS[entry.agentId] ?? 'text-text-muted';
        const time = new Date(entry.timestamp).toLocaleTimeString([], {
          hour: '2-digit',
          minute: '2-digit',
          second: '2-digit',
        });

        return (
          <div
            key={`${entry.id}-${entry.timestamp}`}
            className="flex items-start gap-2 px-2 py-1.5 rounded hover:bg-surface-light transition-colors animate-fade-in"
          >
            <span className="text-[10px] text-text-muted/50 font-mono w-16 flex-shrink-0 pt-0.5">
              {time}
            </span>
            <Bot size={12} className={`${color} flex-shrink-0 mt-0.5`} />
            <div className="min-w-0">
              <span className={`text-xs font-medium ${color}`}>
                {entry.agentName}
              </span>
              <div className="flex items-center gap-1 text-[10px] text-text-muted">
                <Wrench size={9} />
                <span className="font-mono">{entry.tool}</span>
              </div>
              <p className="text-xs text-text-muted/70 truncate mt-0.5">
                {entry.description}
              </p>
            </div>
          </div>
        );
      })}
    </div>
  );
}
