import { create } from 'zustand';
import type { PipelineState, PhaseState, AgentInfo, AgentStatus } from '@/types';

interface PipelineStore {
  pipeline: PipelineState | null;
  agents: AgentInfo[];

  // Actions
  setPipeline: (state: PipelineState) => void;
  updatePhase: (phase: PhaseState) => void;
  setAgents: (agents: AgentInfo[]) => void;
  setAgentStatus: (agentId: string, status: AgentStatus) => void;
  clearPipeline: () => void;

  // Computed getters
  currentPhase: () => PhaseState | null;
  completedPhases: () => PhaseState[];
  blockedPhases: () => PhaseState[];
  progressPercent: () => number;
}

export const usePipelineStore = create<PipelineStore>((set, get) => ({
  pipeline: null,
  agents: [],

  setPipeline: (state) => set({ pipeline: state }),

  updatePhase: (phase) =>
    set((s) => {
      if (!s.pipeline) return s;
      const phases = s.pipeline.phases.map((p) =>
        p.name === phase.name ? phase : p
      );
      return {
        pipeline: {
          ...s.pipeline,
          phases,
          current_phase: phase.status === 'in_progress' ? phase.name : s.pipeline.current_phase,
        },
      };
    }),

  setAgents: (agents) => set({ agents }),

  setAgentStatus: (agentId, status) =>
    set((s) => ({
      agents: s.agents.map((a) =>
        a.id === agentId ? { ...a, status } : a
      ),
    })),

  clearPipeline: () => set({ pipeline: null }),

  currentPhase: () => {
    const { pipeline } = get();
    if (!pipeline) return null;
    return pipeline.phases.find((p) => p.status === 'in_progress') ?? null;
  },

  completedPhases: () => {
    const { pipeline } = get();
    if (!pipeline) return [];
    return pipeline.phases.filter((p) => p.status === 'passed');
  },

  blockedPhases: () => {
    const { pipeline } = get();
    if (!pipeline) return [];
    return pipeline.phases.filter((p) => p.status === 'blocked');
  },

  progressPercent: () => {
    const { pipeline } = get();
    if (!pipeline || pipeline.phases.length === 0) return 0;
    const done = pipeline.phases.filter(
      (p) => p.status === 'passed' || p.status === 'skipped'
    ).length;
    return Math.round((done / pipeline.phases.length) * 100);
  },
}));
