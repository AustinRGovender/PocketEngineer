import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Filter, RefreshCw, Users } from 'lucide-react';
import { apiClient } from '@/api/client';
import { usePipelineStore } from '@/stores/pipelineStore';
import { AgentCard } from './AgentCard';
import { AgentActivity } from './AgentActivity';
import type { AgentInfo, AgentStatus } from '@/types';

type FilterStatus = AgentStatus | 'all';
type SortField = 'name' | 'status' | 'activity';

export function AgentGrid() {
  const [filterStatus, setFilterStatus] = useState<FilterStatus>('all');
  const [sortBy, setSortBy] = useState<SortField>('status');
  const storeAgents = usePipelineStore((s) => s.agents);
  const setAgents = usePipelineStore((s) => s.setAgents);

  const { isLoading, refetch } = useQuery({
    queryKey: ['agents'],
    queryFn: async () => {
      const data = await apiClient.listAgents();
      setAgents(data);
      return data;
    },
    refetchInterval: 5000,
  });

  const agents = storeAgents;

  // Filter
  const filtered =
    filterStatus === 'all'
      ? agents
      : agents.filter((a) => a.status === filterStatus);

  // Sort
  const sorted = [...filtered].sort((a, b) => {
    if (sortBy === 'name') return a.name.localeCompare(b.name);
    if (sortBy === 'status') {
      const order: Record<AgentStatus, number> = { working: 0, error: 1, idle: 2, done: 3 };
      return (order[a.status] ?? 9) - (order[b.status] ?? 9);
    }
    // activity
    const at = a.last_activity ? new Date(a.last_activity).getTime() : 0;
    const bt = b.last_activity ? new Date(b.last_activity).getTime() : 0;
    return bt - at;
  });

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold text-text flex items-center gap-2">
          <Users size={20} className="text-gold" />
          Agent Overview
        </h1>
        <button
          onClick={() => refetch()}
          disabled={isLoading}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-border text-xs text-text-muted hover:text-text hover:border-gold/40 transition-colors disabled:opacity-50"
        >
          <RefreshCw size={12} className={isLoading ? 'animate-spin' : ''} />
          Refresh
        </button>
      </div>

      {/* Filters */}
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2">
          <Filter size={13} className="text-text-muted" />
          <span className="text-xs text-text-muted">Filter:</span>
          {(['all', 'working', 'idle', 'done', 'error'] as FilterStatus[]).map((status) => (
            <button
              key={status}
              onClick={() => setFilterStatus(status)}
              className={`px-2.5 py-1 rounded text-xs transition-colors ${
                filterStatus === status
                  ? 'bg-gold/20 text-gold'
                  : 'bg-surface-light text-text-muted hover:text-text'
              }`}
            >
              {status.charAt(0).toUpperCase() + status.slice(1)}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2 ml-auto">
          <span className="text-xs text-text-muted">Sort:</span>
          {(['status', 'name', 'activity'] as SortField[]).map((field) => (
            <button
              key={field}
              onClick={() => setSortBy(field)}
              className={`px-2.5 py-1 rounded text-xs transition-colors ${
                sortBy === field
                  ? 'bg-gold/20 text-gold'
                  : 'bg-surface-light text-text-muted hover:text-text'
              }`}
            >
              {field.charAt(0).toUpperCase() + field.slice(1)}
            </button>
          ))}
        </div>
      </div>

      {/* Grid + Activity */}
      <div className="flex gap-6">
        {/* Cards grid */}
        <div className="flex-1">
          {sorted.length > 0 ? (
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
              {sorted.map((agent) => (
                <AgentCard key={agent.id} agent={agent} />
              ))}
            </div>
          ) : (
            <div className="text-center py-12 text-text-muted">
              {agents.length === 0
                ? 'No agents registered. Start a pipeline to initialize agents.'
                : 'No agents match the current filter.'}
            </div>
          )}
        </div>

        {/* Activity feed (side) */}
        {agents.some((a) => a.status === 'working') && (
          <div className="w-72 flex-shrink-0 bg-surface border border-border rounded-lg p-3 overflow-y-auto max-h-[60vh]">
            <AgentActivity agents={agents} />
          </div>
        )}
      </div>
    </div>
  );
}
