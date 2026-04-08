import type {
  PipelineState,
  AgentInfo,
  Artifact,
  ArtifactNode,
  SystemConfig,
  StartPipelineRequest,
  InvokeAgentRequest,
  ApiError,
  ToolConfig,
  McpServerConfig,
  QualityGateConfig,
} from '@/types';

const BASE_URL = import.meta.env.VITE_API_URL || '/api';

// ── Fetch wrapper ────────────────────────────────────────────────

class ApiClient {
  private baseUrl: string;

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl;
  }

  private async request<T>(
    path: string,
    options: RequestInit = {}
  ): Promise<T> {
    const url = `${this.baseUrl}${path}`;
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...(options.headers as Record<string, string>),
    };

    const response = await fetch(url, { ...options, headers });

    if (!response.ok) {
      let error: ApiError;
      try {
        error = await response.json();
      } catch {
        error = {
          detail: response.statusText || 'Unknown error',
          status_code: response.status,
        };
      }
      throw new ApiClientError(error.detail, response.status);
    }

    if (response.status === 204) {
      return undefined as T;
    }

    return response.json();
  }

  private get<T>(path: string): Promise<T> {
    return this.request<T>(path, { method: 'GET' });
  }

  private post<T>(path: string, body?: unknown): Promise<T> {
    return this.request<T>(path, {
      method: 'POST',
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  private put<T>(path: string, body: unknown): Promise<T> {
    return this.request<T>(path, {
      method: 'PUT',
      body: JSON.stringify(body),
    });
  }

  private delete<T>(path: string): Promise<T> {
    return this.request<T>(path, { method: 'DELETE' });
  }

  // ── Pipeline ─────────────────────────────────────────────────

  startPipeline(req: StartPipelineRequest): Promise<PipelineState> {
    return this.post('/pipeline/start', req);
  }

  getPipelineState(id?: string): Promise<PipelineState> {
    const path = id ? `/pipeline/${id}` : '/pipeline/current';
    return this.get(path);
  }

  pausePipeline(id: string): Promise<PipelineState> {
    return this.post(`/pipeline/${id}/pause`);
  }

  resumePipeline(id: string): Promise<PipelineState> {
    return this.post(`/pipeline/${id}/resume`);
  }

  cancelPipeline(id: string): Promise<void> {
    return this.post(`/pipeline/${id}/cancel`);
  }

  // ── Agents ───────────────────────────────────────────────────

  listAgents(): Promise<AgentInfo[]> {
    return this.get('/agents');
  }

  getAgent(id: string): Promise<AgentInfo> {
    return this.get(`/agents/${id}`);
  }

  invokeAgent(req: InvokeAgentRequest): Promise<{ task_id: string }> {
    return this.post('/agents/invoke', req);
  }

  // ── Artifacts ────────────────────────────────────────────────

  getArtifacts(path?: string): Promise<Artifact[]> {
    const query = path ? `?path=${encodeURIComponent(path)}` : '';
    return this.get(`/artifacts${query}`);
  }

  getArtifactTree(path?: string): Promise<ArtifactNode[]> {
    const query = path ? `?path=${encodeURIComponent(path)}` : '';
    return this.get(`/artifacts/tree${query}`);
  }

  async getArtifactContent(path: string): Promise<string> {
    const url = `${this.baseUrl}/artifacts/content?path=${encodeURIComponent(path)}`;
    const response = await fetch(url);
    if (!response.ok) {
      throw new ApiClientError('Failed to fetch artifact content', response.status);
    }
    return response.text();
  }

  // ── Config ───────────────────────────────────────────────────

  getConfig(): Promise<SystemConfig> {
    return this.get('/config');
  }

  updateConfig(config: Partial<SystemConfig>): Promise<SystemConfig> {
    return this.put('/config', config);
  }

  updateTools(tools: ToolConfig[]): Promise<ToolConfig[]> {
    return this.put('/config/tools', tools);
  }

  updateMcpServers(servers: McpServerConfig[]): Promise<McpServerConfig[]> {
    return this.put('/config/mcp-servers', servers);
  }

  updateQualityGates(gates: QualityGateConfig[]): Promise<QualityGateConfig[]> {
    return this.put('/config/quality-gates', gates);
  }

  setBackend(backend: 'v1' | 'v2'): Promise<{ backend: string }> {
    return this.post('/config/backend', { backend });
  }

  // ── Health ───────────────────────────────────────────────────

  health(): Promise<{ status: string; backend: string }> {
    return this.get('/health');
  }
}

export class ApiClientError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiClientError';
    this.status = status;
  }
}

export const apiClient = new ApiClient(BASE_URL);
