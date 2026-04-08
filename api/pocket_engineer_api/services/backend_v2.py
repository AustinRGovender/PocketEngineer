"""Backend V2 -- Agent SDK adapter.

Uses the PocketEngineer Python SDK (``sdk/pocket_engineer``) for direct,
in-process agent orchestration instead of shelling out to the CLI.
"""

from __future__ import annotations

import asyncio
import datetime as dt
import json
import logging
import mimetypes
import time
import uuid
from pathlib import Path
from typing import Any, AsyncIterator

import yaml

from pocket_engineer_api.models import (
    AgentInfo,
    AgentResult,
    AgentStatusEnum,
    Artifact,
    BackendVersion,
    ChatEvent,
    ChatEventKind,
    McpServerConfig,
    PhaseState,
    PhaseStatus,
    PipelineConfig,
    PipelineState,
    QualityGateConfig,
    SystemConfig,
    ToolConfig,
)
from pocket_engineer_api.services.backend_interface import BackendInterface

logger = logging.getLogger(__name__)

# Language hint mapping (shared with V1 but duplicated to keep modules independent)
_LANG_MAP: dict[str, str] = {
    ".py": "python", ".js": "javascript", ".ts": "typescript",
    ".tsx": "typescriptreact", ".jsx": "javascriptreact", ".json": "json",
    ".yaml": "yaml", ".yml": "yaml", ".md": "markdown", ".html": "html",
    ".css": "css", ".sh": "shell", ".toml": "toml", ".rs": "rust",
    ".go": "go", ".java": "java", ".sql": "sql", ".xml": "xml",
}


def _lang_hint(path: str) -> str:
    ext = Path(path).suffix.lower()
    if Path(path).name.lower() == "dockerfile":
        return "dockerfile"
    return _LANG_MAP.get(ext, "")


def _project_root() -> Path:
    return Path(__file__).resolve().parents[3]


class BackendV2(BackendInterface):
    """Agent SDK backend adapter.

    Imports from the ``pocket_engineer`` SDK package and calls its Python API
    directly.  Falls back to stub behaviour when the SDK is not installed so
    that the API server can still start during development.
    """

    def __init__(self, project_root: Path | None = None) -> None:
        self._root = project_root or _project_root()
        self._workspace = self._root / "workspace"
        self._shared = self._root / "shared"
        self._tracking = self._workspace / ".tracking"

        # In-memory state
        self._pipeline_states: dict[str, PipelineState] = {}
        self._running_tasks: dict[str, asyncio.Task[None]] = {}
        self._agent_statuses: dict[str, AgentStatusEnum] = {}

        # Attempt to import SDK modules (may not be installed yet)
        self._sdk_available = False
        try:
            import importlib
            sdk_path = self._root / "sdk"
            import sys
            if str(sdk_path) not in sys.path:
                sys.path.insert(0, str(sdk_path))
            self._sdk = importlib.import_module("pocket_engineer")
            self._sdk_available = True
            logger.info("Agent SDK loaded successfully")
        except ImportError:
            logger.warning(
                "pocket_engineer SDK not found; V2 backend will use stub behaviour"
            )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _load_yaml(self, path: Path) -> dict[str, Any]:
        if not path.exists():
            return {}
        with open(path, "r", encoding="utf-8") as fh:
            return yaml.safe_load(fh) or {}

    def _save_yaml(self, path: Path, data: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            yaml.dump(data, fh, default_flow_style=False, sort_keys=False)

    def _load_json(self, path: Path) -> dict[str, Any]:
        if not path.exists():
            return {}
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)

    def _save_json(self, path: Path, data: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)

    def _require_sdk(self) -> None:
        if not self._sdk_available:
            raise RuntimeError(
                "Agent SDK is not installed.  Install the pocket_engineer package "
                "or switch to backend V1 (Claude Code CLI)."
            )

    # ------------------------------------------------------------------
    # Pipeline lifecycle
    # ------------------------------------------------------------------

    async def start_pipeline(self, request: str, config: PipelineConfig) -> str:
        pipeline_id = uuid.uuid4().hex[:12]
        now = dt.datetime.utcnow()

        gates_data = self._load_yaml(self._shared / "quality-gates.yaml")
        phases: list[PhaseState] = []
        for phase_key, phase_def in (gates_data.get("phases") or {}).items():
            if phase_key in config.skip_phases:
                continue
            gate = None
            if phase_def.get("gate"):
                gate = QualityGateConfig(**phase_def["gate"])
            phases.append(
                PhaseState(
                    name=phase_key,
                    display_name=phase_def.get("display_name", phase_key),
                    status=PhaseStatus.pending,
                    agent=phase_def.get("agent", ""),
                    gate=gate,
                )
            )

        state = PipelineState(
            pipeline_id=pipeline_id,
            request=request,
            status=PhaseStatus.in_progress,
            phases=phases,
            current_phase=phases[0].name if phases else None,
            created_at=now,
            updated_at=now,
            config=config,
        )
        self._pipeline_states[pipeline_id] = state

        self._tracking.mkdir(parents=True, exist_ok=True)
        self._save_json(
            self._tracking / "pipeline-state.json",
            state.model_dump(mode="json"),
        )

        task = asyncio.create_task(self._run_pipeline_sdk(pipeline_id, request, config))
        self._running_tasks[pipeline_id] = task
        return pipeline_id

    async def _run_pipeline_sdk(
        self, pipeline_id: str, request: str, config: PipelineConfig
    ) -> None:
        """Drive the pipeline through the SDK's Orchestrator."""
        try:
            if self._sdk_available and hasattr(self._sdk, "Orchestrator"):
                orchestrator = self._sdk.Orchestrator(
                    project_root=str(self._root),
                    workspace=str(self._workspace),
                )
                # The SDK Orchestrator.run() is expected to be an async method
                # that drives phases, updates state on disk, and returns on
                # completion.
                await orchestrator.run(request=request, pipeline_id=pipeline_id)
            else:
                # Stub: just mark pipeline as passed after a short delay so
                # the API is testable without the full SDK.
                logger.warning("SDK Orchestrator not available; stub completing pipeline")
                await asyncio.sleep(1.0)
                state = self._pipeline_states[pipeline_id]
                state.status = PhaseStatus.passed
                state.updated_at = dt.datetime.utcnow()

            self._reload_state(pipeline_id)
        except Exception as exc:
            logger.exception("Pipeline %s failed (SDK)", pipeline_id)
            state = self._pipeline_states.get(pipeline_id)
            if state:
                state.status = PhaseStatus.failed
                state.updated_at = dt.datetime.utcnow()
        finally:
            self._running_tasks.pop(pipeline_id, None)

    def _reload_state(self, pipeline_id: str) -> None:
        state_path = self._tracking / "pipeline-state.json"
        if state_path.exists():
            try:
                data = self._load_json(state_path)
                self._pipeline_states[pipeline_id] = PipelineState.model_validate(data)
            except Exception:
                logger.warning("Could not reload pipeline state from disk", exc_info=True)

    async def get_pipeline_state(self, pipeline_id: str) -> PipelineState:
        self._reload_state(pipeline_id)
        state = self._pipeline_states.get(pipeline_id)
        if state is None:
            raise KeyError(f"Pipeline {pipeline_id} not found")
        return state

    async def list_pipelines(self) -> list[PipelineState]:
        return sorted(
            self._pipeline_states.values(),
            key=lambda s: s.created_at,
            reverse=True,
        )

    async def stream_pipeline_events(self, pipeline_id: str) -> AsyncIterator[dict]:
        last_phase: str | None = None
        last_status: PhaseStatus | None = None
        while True:
            try:
                state = await self.get_pipeline_state(pipeline_id)
            except KeyError:
                yield {"event": "error", "data": f"Pipeline {pipeline_id} not found"}
                return

            if state.current_phase != last_phase or state.status != last_status:
                last_phase = state.current_phase
                last_status = state.status
                yield {
                    "event": "phase_update",
                    "data": json.dumps(state.model_dump(mode="json")),
                }

            if state.status in (PhaseStatus.passed, PhaseStatus.failed):
                yield {
                    "event": "pipeline_complete",
                    "data": json.dumps({"status": state.status.value}),
                }
                return

            await asyncio.sleep(1.5)

    # ------------------------------------------------------------------
    # Chat / streaming
    # ------------------------------------------------------------------

    async def stream_chat(
        self, message: str, pipeline_id: str | None = None
    ) -> AsyncIterator[ChatEvent]:
        yield ChatEvent(kind=ChatEventKind.user, content=message)

        if self._sdk_available and hasattr(self._sdk, "ChatSession"):
            session = self._sdk.ChatSession(project_root=str(self._root))
            async for token in session.stream(message, pipeline_id=pipeline_id):
                yield ChatEvent(kind=ChatEventKind.assistant, content=token)
        else:
            # Stub response when SDK is not available
            stub = (
                "Agent SDK chat is not fully initialised. "
                "Please switch to backend V1 or install the SDK."
            )
            yield ChatEvent(kind=ChatEventKind.assistant, content=stub)

    # ------------------------------------------------------------------
    # Agent operations
    # ------------------------------------------------------------------

    async def invoke_agent(self, agent_name: str, prompt: str) -> AgentResult:
        agents_data = self._load_yaml(self._shared / "agents.yaml")
        agent_def = (agents_data.get("agents") or {}).get(agent_name)
        if agent_def is None:
            raise KeyError(f"Agent '{agent_name}' not found in agents.yaml")

        self._agent_statuses[agent_name] = AgentStatusEnum.working
        t0 = time.monotonic()

        try:
            if self._sdk_available and hasattr(self._sdk, "Agent"):
                agent = self._sdk.Agent(
                    name=agent_name,
                    project_root=str(self._root),
                )
                result_text = await agent.run(prompt)
                duration = time.monotonic() - t0
                self._agent_statuses[agent_name] = AgentStatusEnum.done
                return AgentResult(
                    agent=agent_name,
                    output=result_text if isinstance(result_text, str) else str(result_text),
                    duration_seconds=round(duration, 2),
                )
            else:
                # Stub
                duration = time.monotonic() - t0
                self._agent_statuses[agent_name] = AgentStatusEnum.done
                return AgentResult(
                    agent=agent_name,
                    output=f"[stub] Agent '{agent_name}' invoked with prompt of length {len(prompt)}.",
                    duration_seconds=round(duration, 2),
                )
        except Exception as exc:
            duration = time.monotonic() - t0
            self._agent_statuses[agent_name] = AgentStatusEnum.error
            return AgentResult(
                agent=agent_name,
                output="",
                error=str(exc),
                duration_seconds=round(duration, 2),
            )

    async def list_agents(self) -> list[AgentInfo]:
        agents_data = self._load_yaml(self._shared / "agents.yaml")
        result: list[AgentInfo] = []
        for name, defn in (agents_data.get("agents") or {}).items():
            result.append(
                AgentInfo(
                    name=name,
                    display_name=defn.get("display_name", name),
                    model=defn.get("model", ""),
                    role=defn.get("role", ""),
                    tools=defn.get("tools", []),
                    constraints=defn.get("constraints", []),
                    phases=defn.get("phases", []),
                    status=self._agent_statuses.get(name, AgentStatusEnum.idle),
                )
            )
        return result

    async def get_agent(self, agent_name: str) -> AgentInfo:
        agents = await self.list_agents()
        for a in agents:
            if a.name == agent_name:
                return a
        raise KeyError(f"Agent '{agent_name}' not found")

    # ------------------------------------------------------------------
    # Artifact browsing
    # ------------------------------------------------------------------

    async def get_artifacts(self, path: str = "") -> list[Artifact]:
        base = self._workspace / path
        if not base.exists() or not base.is_dir():
            return []
        entries: list[Artifact] = []
        try:
            for item in sorted(base.iterdir()):
                if item.name.startswith(".") and path == "":
                    continue
                stat = item.stat()
                mime, _ = mimetypes.guess_type(str(item))
                entries.append(
                    Artifact(
                        path=str(item.relative_to(self._workspace)),
                        name=item.name,
                        is_dir=item.is_dir(),
                        size=stat.st_size if item.is_file() else 0,
                        mime_type=mime or "application/octet-stream",
                        language_hint=_lang_hint(item.name),
                        modified_at=dt.datetime.utcfromtimestamp(stat.st_mtime),
                    )
                )
        except PermissionError:
            logger.warning("Permission denied listing %s", base)
        return entries

    async def get_artifact_content(self, path: str) -> str:
        target = self._workspace / path
        if not target.exists():
            raise FileNotFoundError(f"Artifact not found: {path}")
        if not target.is_file():
            raise IsADirectoryError(f"Path is a directory: {path}")
        if not target.resolve().is_relative_to(self._workspace.resolve()):
            raise PermissionError("Path escapes workspace")
        return target.read_text(encoding="utf-8", errors="replace")

    # ------------------------------------------------------------------
    # Configuration
    # ------------------------------------------------------------------

    async def get_config(self) -> SystemConfig:
        tools_data = self._load_yaml(self._shared / "tools.yaml")
        mcp_data = self._load_yaml(self._shared / "mcp-servers.yaml")
        gates_data = self._load_yaml(self._shared / "quality-gates.yaml")

        tools = [
            ToolConfig(
                name=name,
                command=defn.get("command", ""),
                description=defn.get("description", ""),
                used_by=defn.get("used_by", []),
                optional=defn.get("optional", True),
            )
            for name, defn in (tools_data.get("tools") or {}).items()
        ]

        mcp_servers = [
            McpServerConfig(
                name=name,
                command=defn.get("command", ""),
                args=defn.get("args", []),
                env=defn.get("env", {}),
                description=defn.get("description", ""),
                used_by=defn.get("used_by", []),
                optional=defn.get("optional", True),
            )
            for name, defn in (mcp_data.get("servers") or {}).items()
        ]

        quality_gates: dict[str, QualityGateConfig] = {}
        for phase_key, phase_def in (gates_data.get("phases") or {}).items():
            gate = phase_def.get("gate")
            if gate:
                quality_gates[phase_key] = QualityGateConfig(**gate)

        return SystemConfig(
            backend=BackendVersion.v2,
            tools=tools,
            mcp_servers=mcp_servers,
            quality_gates=quality_gates,
            workspace_root=str(self._workspace),
        )

    async def update_config(self, config: SystemConfig) -> None:
        tools_dict: dict[str, Any] = {}
        for t in config.tools:
            tools_dict[t.name] = {
                "command": t.command,
                "description": t.description,
                "used_by": t.used_by,
                "optional": t.optional,
            }
        self._save_yaml(self._shared / "tools.yaml", {"tools": tools_dict})

        servers_dict: dict[str, Any] = {}
        for s in config.mcp_servers:
            servers_dict[s.name] = {
                "command": s.command,
                "args": s.args,
                "env": s.env,
                "description": s.description,
                "used_by": s.used_by,
                "optional": s.optional,
            }
        self._save_yaml(self._shared / "mcp-servers.yaml", {"servers": servers_dict})
