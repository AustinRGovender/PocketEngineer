import { create } from 'zustand';
import type { ToolConfig, McpServerConfig, QualityGateConfig } from '@/types';

interface ConfigStore {
  backend: 'v1' | 'v2';
  tools: ToolConfig[];
  mcpServers: McpServerConfig[];
  qualityGates: QualityGateConfig[];
  isLoaded: boolean;

  // Actions
  setBackend: (backend: 'v1' | 'v2') => void;
  setTools: (tools: ToolConfig[]) => void;
  updateTool: (index: number, tool: ToolConfig) => void;
  addTool: (tool: ToolConfig) => void;
  removeTool: (index: number) => void;
  setMcpServers: (servers: McpServerConfig[]) => void;
  addMcpServer: (server: McpServerConfig) => void;
  removeMcpServer: (index: number) => void;
  setQualityGates: (gates: QualityGateConfig[]) => void;
  updateQualityGate: (index: number, gate: QualityGateConfig) => void;
  setLoaded: (loaded: boolean) => void;
}

export const useConfigStore = create<ConfigStore>((set) => ({
  backend: 'v2',
  tools: [],
  mcpServers: [],
  qualityGates: [],
  isLoaded: false,

  setBackend: (backend) => set({ backend }),

  setTools: (tools) => set({ tools }),

  updateTool: (index, tool) =>
    set((s) => {
      const tools = [...s.tools];
      tools[index] = tool;
      return { tools };
    }),

  addTool: (tool) => set((s) => ({ tools: [...s.tools, tool] })),

  removeTool: (index) =>
    set((s) => ({ tools: s.tools.filter((_, i) => i !== index) })),

  setMcpServers: (mcpServers) => set({ mcpServers }),

  addMcpServer: (server) =>
    set((s) => ({ mcpServers: [...s.mcpServers, server] })),

  removeMcpServer: (index) =>
    set((s) => ({
      mcpServers: s.mcpServers.filter((_, i) => i !== index),
    })),

  setQualityGates: (qualityGates) => set({ qualityGates }),

  updateQualityGate: (index, gate) =>
    set((s) => {
      const qualityGates = [...s.qualityGates];
      qualityGates[index] = gate;
      return { qualityGates };
    }),

  setLoaded: (loaded) => set({ isLoaded: loaded }),
}));
