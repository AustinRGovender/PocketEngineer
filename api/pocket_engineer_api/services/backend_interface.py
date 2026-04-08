"""Abstract interface that both backend adapters implement.

The API layer programs against this interface so that switching between
V1 (Claude Code CLI) and V2 (Agent SDK) is transparent.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import AsyncIterator

from pocket_engineer_api.models import (
    AgentInfo,
    AgentResult,
    Artifact,
    ChatEvent,
    PipelineConfig,
    PipelineState,
    SystemConfig,
)


class BackendInterface(ABC):
    """Contract that every backend adapter must fulfil."""

    # ------------------------------------------------------------------
    # Pipeline lifecycle
    # ------------------------------------------------------------------

    @abstractmethod
    async def start_pipeline(self, request: str, config: PipelineConfig) -> str:
        """Start a new SDLC pipeline.

        Returns:
            pipeline_id: Unique identifier for the new pipeline run.
        """

    @abstractmethod
    async def get_pipeline_state(self, pipeline_id: str) -> PipelineState:
        """Get current state of a pipeline run."""

    @abstractmethod
    async def list_pipelines(self) -> list[PipelineState]:
        """Return recent pipeline runs (newest first)."""

    @abstractmethod
    async def stream_pipeline_events(self, pipeline_id: str) -> AsyncIterator[dict]:
        """Yield real-time phase-update dicts suitable for SSE."""

    # ------------------------------------------------------------------
    # Chat / streaming
    # ------------------------------------------------------------------

    @abstractmethod
    async def stream_chat(
        self, message: str, pipeline_id: str | None = None
    ) -> AsyncIterator[ChatEvent]:
        """Stream chat responses from the orchestrator."""

    # ------------------------------------------------------------------
    # Agent operations
    # ------------------------------------------------------------------

    @abstractmethod
    async def invoke_agent(self, agent_name: str, prompt: str) -> AgentResult:
        """Directly invoke a specific agent and wait for its result."""

    @abstractmethod
    async def list_agents(self) -> list[AgentInfo]:
        """List all registered agents with their current status."""

    @abstractmethod
    async def get_agent(self, agent_name: str) -> AgentInfo:
        """Return metadata for a single agent.  Raise KeyError if not found."""

    # ------------------------------------------------------------------
    # Artifact browsing
    # ------------------------------------------------------------------

    @abstractmethod
    async def get_artifacts(self, path: str = "") -> list[Artifact]:
        """List artifacts (files/dirs) under *path* inside the workspace."""

    @abstractmethod
    async def get_artifact_content(self, path: str) -> str:
        """Read and return the text content of a workspace file."""

    # ------------------------------------------------------------------
    # Configuration
    # ------------------------------------------------------------------

    @abstractmethod
    async def get_config(self) -> SystemConfig:
        """Return the current system configuration."""

    @abstractmethod
    async def update_config(self, config: SystemConfig) -> None:
        """Persist updated system configuration."""
