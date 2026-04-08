"""Pydantic v2 schemas for every API type used by PocketEngineer."""

from __future__ import annotations

import datetime as dt
from enum import Enum
from typing import Any

import re

from pydantic import BaseModel, Field, field_validator

# Shell metacharacters that must not appear in tool/MCP commands
_SHELL_METACHAR_RE = re.compile(r'[;&|`$(){}!\\\n\r]')


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class PhaseStatus(str, Enum):
    """Lifecycle status of a single SDLC phase."""
    pending = "pending"
    in_progress = "in_progress"
    passed = "passed"
    failed = "failed"
    blocked = "blocked"


class AgentStatusEnum(str, Enum):
    """Runtime status of an individual agent."""
    idle = "idle"
    working = "working"
    done = "done"
    error = "error"


class ChatEventKind(str, Enum):
    """Discriminator for chat-stream events."""
    user = "user"
    assistant = "assistant"
    agent_delegation = "agent_delegation"
    phase_change = "phase_change"
    error = "error"


class BackendVersion(str, Enum):
    """Which backend implementation to use."""
    v1 = "v1"
    v2 = "v2"


# ---------------------------------------------------------------------------
# Pipeline models
# ---------------------------------------------------------------------------

class QualityGateConfig(BaseModel):
    """Describes a quality gate that guards phase advancement."""
    condition: str = Field(..., description="Human-readable pass condition, e.g. 'No CRITICAL findings'")
    description: str = Field("", description="Longer explanation of what the gate checks")
    on_failure: str = Field("", description="Action to take when the gate fails")


class PhaseState(BaseModel):
    """Snapshot of a single phase inside a pipeline run."""
    name: str = Field(..., description="Phase identifier, e.g. REQUIREMENTS", examples=["REQUIREMENTS"])
    display_name: str = Field("", description="Human-friendly label")
    status: PhaseStatus = Field(PhaseStatus.pending, description="Current phase status")
    agent: str = Field("", description="Agent responsible for this phase")
    started_at: dt.datetime | None = Field(None, description="UTC timestamp when the phase started")
    finished_at: dt.datetime | None = Field(None, description="UTC timestamp when the phase finished")
    artifacts: list[str] = Field(default_factory=list, description="Paths to artifacts produced")
    gate: QualityGateConfig | None = Field(None, description="Quality gate definition, if any")
    gate_passed: bool | None = Field(None, description="Whether the quality gate passed (None = not yet evaluated)")
    error: str | None = Field(None, description="Error message if the phase failed")


class PipelineConfig(BaseModel):
    """User-supplied overrides when starting a pipeline."""
    backend: BackendVersion = Field(BackendVersion.v1, description="Backend version to use")
    skip_phases: list[str] = Field(default_factory=list, description="Phases to skip")
    extra_context: str = Field("", description="Additional context appended to the orchestrator prompt")
    working_directory: str = Field("", description="Override workspace root")


class PipelineState(BaseModel):
    """Full state of a running or completed pipeline."""
    pipeline_id: str = Field(..., description="Unique pipeline run identifier")
    request: str = Field(..., description="Original user request that started the pipeline")
    status: PhaseStatus = Field(PhaseStatus.pending, description="Overall pipeline status")
    phases: list[PhaseState] = Field(default_factory=list, description="Ordered list of phase snapshots")
    current_phase: str | None = Field(None, description="Name of the currently active phase")
    created_at: dt.datetime = Field(default_factory=dt.datetime.utcnow)
    updated_at: dt.datetime = Field(default_factory=dt.datetime.utcnow)
    config: PipelineConfig = Field(default_factory=PipelineConfig)


# ---------------------------------------------------------------------------
# Agent models
# ---------------------------------------------------------------------------

class AgentInfo(BaseModel):
    """Metadata about a registered agent."""
    name: str = Field(..., description="Agent key, e.g. 'implementer'", examples=["implementer"])
    display_name: str = Field("", description="Human-friendly name")
    model: str = Field("", description="Claude model variant (opus, sonnet, haiku)")
    role: str = Field("", description="One-line role description")
    tools: list[str] = Field(default_factory=list, description="Tools the agent may use")
    constraints: list[str] = Field(default_factory=list, description="Behavioural constraints")
    phases: list[str] = Field(default_factory=list, description="SDLC phases this agent covers")
    status: AgentStatusEnum = Field(AgentStatusEnum.idle, description="Current runtime status")


class AgentResult(BaseModel):
    """Result returned after directly invoking an agent."""
    agent: str = Field(..., description="Agent that was invoked")
    output: str = Field("", description="Agent response text")
    artifacts: list[str] = Field(default_factory=list, description="Paths to files created or modified")
    error: str | None = Field(None, description="Error message if invocation failed")
    duration_seconds: float = Field(0.0, description="Wall-clock seconds the invocation took")


class AgentStatus(BaseModel):
    """Lightweight status payload for an agent."""
    name: str
    status: AgentStatusEnum
    current_task: str | None = None


# ---------------------------------------------------------------------------
# Artifact models
# ---------------------------------------------------------------------------

class Artifact(BaseModel):
    """A single file or directory entry in the workspace."""
    path: str = Field(..., description="Relative path from workspace root")
    name: str = Field(..., description="Filename or directory name")
    is_dir: bool = Field(False, description="True if this entry is a directory")
    size: int = Field(0, description="File size in bytes (0 for directories)")
    mime_type: str = Field("application/octet-stream", description="Detected MIME type")
    language_hint: str = Field("", description="Language for syntax highlighting, e.g. 'python'")
    modified_at: dt.datetime | None = Field(None, description="Last modification time")


class ArtifactTree(BaseModel):
    """Directory listing response."""
    path: str = Field(..., description="Directory path that was listed")
    entries: list[Artifact] = Field(default_factory=list, description="Items in this directory")


# ---------------------------------------------------------------------------
# Chat models
# ---------------------------------------------------------------------------

class ChatMessage(BaseModel):
    """A single message in a chat conversation."""
    role: str = Field(..., description="'user' or 'assistant'")
    content: str = Field(..., description="Message text")
    timestamp: dt.datetime = Field(default_factory=dt.datetime.utcnow)
    pipeline_id: str | None = Field(None, description="Associated pipeline run, if any")


class ChatEvent(BaseModel):
    """A streaming event emitted during a chat session."""
    kind: ChatEventKind = Field(..., description="Event type discriminator")
    content: str = Field("", description="Text payload")
    agent: str | None = Field(None, description="Agent involved, if applicable")
    phase: str | None = Field(None, description="Phase involved, if applicable")
    timestamp: dt.datetime = Field(default_factory=dt.datetime.utcnow)
    metadata: dict[str, Any] = Field(default_factory=dict, description="Arbitrary extra data")


# ---------------------------------------------------------------------------
# Configuration models
# ---------------------------------------------------------------------------

class ToolConfig(BaseModel):
    """A registered CLI tool that agents may invoke."""
    name: str = Field(..., description="Tool key")
    command: str = Field(..., description="Shell command to execute")
    description: str = Field("", description="What the tool does")
    used_by: list[str] = Field(default_factory=list, description="Agent names that use this tool")
    optional: bool = Field(True, description="Whether the tool is optional")

    @field_validator("command")
    @classmethod
    def reject_shell_metacharacters(cls, v: str) -> str:
        if _SHELL_METACHAR_RE.search(v):
            raise ValueError(
                "Command contains disallowed shell metacharacters. "
                "Rejected characters: ; & | ` $ ( ) { } ! \\ and newlines."
            )
        return v


class McpServerConfig(BaseModel):
    """An MCP (Model Context Protocol) server definition."""
    name: str = Field(..., description="Server key")
    command: str = Field(..., description="Executable command")
    args: list[str] = Field(default_factory=list, description="Command-line arguments")
    env: dict[str, str] = Field(default_factory=dict, description="Environment variables")
    description: str = Field("", description="What the server provides")
    used_by: list[str] = Field(default_factory=list, description="Agent names that use this server")
    optional: bool = Field(True, description="Whether the server is optional")

    @field_validator("command")
    @classmethod
    def reject_shell_metacharacters(cls, v: str) -> str:
        if _SHELL_METACHAR_RE.search(v):
            raise ValueError(
                "Command contains disallowed shell metacharacters. "
                "Rejected characters: ; & | ` $ ( ) { } ! \\ and newlines."
            )
        return v


class SystemConfig(BaseModel):
    """Top-level system configuration."""
    backend: BackendVersion = Field(BackendVersion.v1, description="Active backend")
    tools: list[ToolConfig] = Field(default_factory=list)
    mcp_servers: list[McpServerConfig] = Field(default_factory=list)
    quality_gates: dict[str, QualityGateConfig] = Field(default_factory=dict)
    workspace_root: str = Field("workspace", description="Workspace directory relative to project root")


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------

class StartPipelineRequest(BaseModel):
    """Body for POST /api/pipeline."""
    request: str = Field(..., description="Natural-language description of what to build", min_length=1, max_length=10_000)
    config: PipelineConfig = Field(default_factory=PipelineConfig)


class InvokeAgentRequest(BaseModel):
    """Body for POST /api/agents/{name}/invoke."""
    prompt: str = Field(..., description="Prompt to send to the agent", min_length=1, max_length=50_000)
    pipeline_id: str | None = Field(None, description="Pipeline context, if any")
