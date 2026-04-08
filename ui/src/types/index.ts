// ── Phase & Pipeline ──────────────────────────────────────────────

export type PhaseStatus = 'pending' | 'in_progress' | 'passed' | 'failed' | 'blocked' | 'skipped';

export interface PhaseState {
  name: string;
  display_name: string;
  status: PhaseStatus;
  agent_id: string | null;
  started_at: string | null;
  completed_at: string | null;
  required_artifacts: string[];
  produced_artifacts: string[];
  quality_gate: QualityGateResult | null;
  error: string | null;
}

export interface QualityGateResult {
  passed: boolean;
  checks: QualityCheck[];
  timestamp: string;
}

export interface QualityCheck {
  name: string;
  passed: boolean;
  message: string;
}

export interface PipelineState {
  id: string;
  status: 'idle' | 'running' | 'completed' | 'failed' | 'paused';
  phases: PhaseState[];
  current_phase: string | null;
  started_at: string | null;
  completed_at: string | null;
  config: PipelineConfig;
  error: string | null;
}

// ── Agents ───────────────────────────────────────────────────────

export type AgentStatus = 'idle' | 'working' | 'done' | 'error';

export interface AgentInfo {
  id: string;
  name: string;
  display_name: string;
  model: string;
  phase: string;
  status: AgentStatus;
  tools: string[];
  current_task: string | null;
  last_activity: string | null;
}

// ── Artifacts ────────────────────────────────────────────────────

export interface Artifact {
  path: string;
  name: string;
  type: 'file' | 'directory';
  size: number | null;
  modified: string | null;
  mime_type: string | null;
}

export interface ArtifactNode {
  path: string;
  name: string;
  type: 'file' | 'directory';
  children?: ArtifactNode[];
  size: number | null;
  mime_type: string | null;
}

// ── Chat ─────────────────────────────────────────────────────────

export type ChatEventType =
  | 'user_message'
  | 'assistant_message'
  | 'agent_delegation'
  | 'phase_change'
  | 'tool_use'
  | 'error'
  | 'system';

export interface ChatMessage {
  id: string;
  type: ChatEventType;
  content: string;
  timestamp: string;
  metadata?: ChatMessageMetadata;
}

export interface ChatMessageMetadata {
  agent_id?: string;
  agent_name?: string;
  phase?: string;
  phase_status?: PhaseStatus;
  tool_name?: string;
  tool_input?: string;
  tool_output?: string;
  error_code?: string;
}

export interface ChatEvent {
  type: ChatEventType;
  data: {
    content: string;
    metadata?: ChatMessageMetadata;
  };
  timestamp: string;
}

// ── Config ───────────────────────────────────────────────────────

export interface ToolConfig {
  name: string;
  command: string;
  description: string;
  used_by: string[];
  enabled: boolean;
}

export interface McpServerConfig {
  name: string;
  command: string;
  args: string[];
  env: Record<string, string>;
  enabled: boolean;
}

export interface QualityGateConfig {
  phase: string;
  required_artifacts: string[];
  pass_criteria: string[];
  auto_approve: boolean;
}

export interface SystemConfig {
  backend: 'v1' | 'v2';
  tools: ToolConfig[];
  mcp_servers: McpServerConfig[];
  quality_gates: QualityGateConfig[];
  workspace_path: string;
  model_config: {
    orchestrator: string;
    default_agent: string;
    review_agent: string;
  };
}

// ── Requests ─────────────────────────────────────────────────────

export interface PipelineConfig {
  phases: string[];
  backend: 'v1' | 'v2';
  quality_gates_enabled: boolean;
  parallel_phases: string[][];
}

export interface StartPipelineRequest {
  prompt: string;
  config?: Partial<PipelineConfig>;
}

export interface InvokeAgentRequest {
  agent_id: string;
  task: string;
  context?: Record<string, unknown>;
}

// ── API Responses ────────────────────────────────────────────────

export interface ApiError {
  detail: string;
  status_code: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}
