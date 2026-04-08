"""Agent definition loader.

Reads agent configurations from ``shared/agents.yaml``, loads the
corresponding system prompts from ``shared/prompts/*.md``, and builds
``claude_agent_sdk.Agent`` instances ready for use by the orchestrator.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Sequence

import claude_agent_sdk as sdk

from .config import AgentConfig, ProjectConfig, load_config
from .mcp_servers.registry import McpServerRegistry
from .tools.registry import ToolRegistry

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Model alias mapping
# ---------------------------------------------------------------------------

MODEL_MAP: dict[str, str] = {
    "opus": "claude-opus-4-20250514",
    "sonnet": "claude-sonnet-4-20250514",
    "haiku": "claude-haiku-235-20250414",
}


def resolve_model(alias: str) -> str:
    """Resolve a short alias (``opus``, ``sonnet``, ``haiku``) to a full model ID."""
    return MODEL_MAP.get(alias, alias)


# ---------------------------------------------------------------------------
# Prompt loading
# ---------------------------------------------------------------------------

def load_prompt(config: ProjectConfig, agent_cfg: AgentConfig) -> str:
    """Load the system-prompt markdown for an agent.

    Falls back to a generic prompt built from the agent's ``role`` field when
    the prompt file does not exist.
    """
    if agent_cfg.prompt_file:
        prompt_path = config.root / agent_cfg.prompt_file
        if prompt_path.exists():
            return prompt_path.read_text(encoding="utf-8")
        logger.warning(
            "Prompt file %s not found for agent %s; using role description.",
            prompt_path,
            agent_cfg.name,
        )

    # Fallback prompt constructed from YAML metadata.
    constraints_block = "\n".join(f"- {c}" for c in agent_cfg.constraints)
    return (
        f"# {agent_cfg.display_name}\n\n"
        f"## Role\n{agent_cfg.role}\n\n"
        f"## Constraints\n{constraints_block}\n"
    )


# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------

def create_agent(
    agent_cfg: AgentConfig,
    prompt_content: str,
    tools: Sequence[Any] | None = None,
    mcp_servers: Sequence[Any] | None = None,
) -> sdk.Agent:
    """Create a ``claude_agent_sdk.Agent`` from parsed config values."""
    return sdk.Agent(
        name=agent_cfg.name,
        model=resolve_model(agent_cfg.model),
        instructions=prompt_content,
        tools=list(tools or []),
        mcp_servers=list(mcp_servers or []),
    )


# ---------------------------------------------------------------------------
# Bulk loader
# ---------------------------------------------------------------------------

class AgentLoader:
    """Loads and caches ``sdk.Agent`` instances for all configured agents."""

    def __init__(self, config: ProjectConfig | None = None) -> None:
        self.config = config or load_config()
        self.tool_registry = ToolRegistry(self.config)
        self.mcp_registry = McpServerRegistry(self.config)
        self._cache: dict[str, sdk.Agent] = {}

    # -- public API --------------------------------------------------------

    def get(self, name: str) -> sdk.Agent:
        """Return a cached ``Agent`` for the given name, creating it on first access."""
        if name not in self._cache:
            self._cache[name] = self._build(name)
        return self._cache[name]

    def get_for_phase(self, phase: str) -> sdk.Agent:
        """Return the agent responsible for *phase*.

        Raises ``KeyError`` if no agent is mapped to the requested phase.
        """
        for cfg in self.config.agents.values():
            if phase in cfg.phases:
                return self.get(cfg.name)
        raise KeyError(f"No agent configured for phase {phase!r}")

    def all_agents(self) -> dict[str, sdk.Agent]:
        """Build and return every configured agent."""
        return {name: self.get(name) for name in self.config.agents}

    # -- internal ----------------------------------------------------------

    def _build(self, name: str) -> sdk.Agent:
        agent_cfg = self.config.agents[name]
        prompt = load_prompt(self.config, agent_cfg)
        tools = self.tool_registry.tools_for_agent(name)
        mcp_servers = self.mcp_registry.servers_for_agent(name)
        agent = create_agent(agent_cfg, prompt, tools, mcp_servers)
        logger.info("Built agent %r (model=%s)", name, agent_cfg.model)
        return agent
