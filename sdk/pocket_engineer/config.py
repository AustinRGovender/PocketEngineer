"""Configuration loader for PocketEngineer.

Reads all shared YAML configuration files, resolves paths relative to the
project root, and provides typed dataclass models for each config section.
Configs are cached after first load.
"""

from __future__ import annotations

import functools
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


# ---------------------------------------------------------------------------
# Project root resolution
# ---------------------------------------------------------------------------

def find_project_root(start: Path | None = None) -> Path:
    """Walk up from *start* (default: cwd) looking for the ``shared/`` dir."""
    current = (start or Path.cwd()).resolve()
    for parent in [current, *current.parents]:
        if (parent / "shared" / "agents.yaml").exists():
            return parent
    raise FileNotFoundError(
        "Could not locate PocketEngineer project root "
        "(expected shared/agents.yaml to exist)."
    )


# ---------------------------------------------------------------------------
# Typed config models
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class AgentConfig:
    """One entry from ``agents.yaml``."""
    name: str
    display_name: str
    model: str
    role: str
    tools: list[str]
    constraints: list[str]
    prompt_file: str
    phases: list[str]


@dataclass(frozen=True)
class QualityGateConfig:
    """One quality-gate definition."""
    phase: str
    required_artifacts: list[str] = field(default_factory=list)
    pass_criteria: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ToolConfig:
    """A tool entry from ``tools.yaml``."""
    name: str
    command: str = ""
    description: str = ""
    install_hint: str = ""
    optional: bool = False


@dataclass(frozen=True)
class McpServerConfig:
    """An MCP server entry from ``mcp-servers.yaml``."""
    name: str
    command: str
    args: list[str] = field(default_factory=list)
    env: dict[str, str] = field(default_factory=dict)
    used_by: list[str] = field(default_factory=list)


@dataclass
class ProjectConfig:
    """Aggregated, fully-resolved project configuration."""
    root: Path
    agents: dict[str, AgentConfig] = field(default_factory=dict)
    quality_gates: dict[str, QualityGateConfig] = field(default_factory=dict)
    tools: dict[str, ToolConfig] = field(default_factory=dict)
    mcp_servers: dict[str, McpServerConfig] = field(default_factory=dict)

    # Convenience paths --------------------------------------------------
    @property
    def shared_dir(self) -> Path:
        return self.root / "shared"

    @property
    def prompts_dir(self) -> Path:
        return self.root / "shared" / "prompts"

    @property
    def workspace_dir(self) -> Path:
        return self.root / "workspace"

    @property
    def tracking_dir(self) -> Path:
        return self.root / "workspace" / ".tracking"


# ---------------------------------------------------------------------------
# YAML helpers
# ---------------------------------------------------------------------------

def _load_yaml(path: Path) -> Any:
    """Load a YAML file, returning ``{}`` when the file is missing or empty."""
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def _parse_agents(raw: dict[str, Any]) -> dict[str, AgentConfig]:
    agents: dict[str, AgentConfig] = {}
    for name, data in raw.get("agents", {}).items():
        agents[name] = AgentConfig(
            name=name,
            display_name=data.get("display_name", name),
            model=data.get("model", "sonnet"),
            role=data.get("role", ""),
            tools=data.get("tools", []),
            constraints=data.get("constraints", []),
            prompt_file=data.get("prompt_file", ""),
            phases=data.get("phases", []),
        )
    return agents


def _parse_quality_gates(raw: dict[str, Any]) -> dict[str, QualityGateConfig]:
    gates: dict[str, QualityGateConfig] = {}
    for phase, data in raw.get("gates", raw).items():
        if not isinstance(data, dict):
            continue
        gates[phase] = QualityGateConfig(
            phase=phase,
            required_artifacts=data.get("required_artifacts", []),
            pass_criteria=data.get("pass_criteria", {}),
        )
    return gates


def _parse_tools(raw: dict[str, Any]) -> dict[str, ToolConfig]:
    tools: dict[str, ToolConfig] = {}
    for name, data in raw.get("tools", raw).items():
        if not isinstance(data, dict):
            continue
        tools[name] = ToolConfig(
            name=name,
            command=data.get("command", ""),
            description=data.get("description", ""),
            install_hint=data.get("install_hint", ""),
            optional=data.get("optional", False),
        )
    return tools


def _parse_mcp_servers(raw: dict[str, Any]) -> dict[str, McpServerConfig]:
    servers: dict[str, McpServerConfig] = {}
    for name, data in raw.get("servers", raw).items():
        if not isinstance(data, dict):
            continue
        servers[name] = McpServerConfig(
            name=name,
            command=data.get("command", ""),
            args=data.get("args", []),
            env=data.get("env", {}),
            used_by=data.get("used_by", []),
        )
    return servers


# ---------------------------------------------------------------------------
# Public loader (cached)
# ---------------------------------------------------------------------------

@functools.lru_cache(maxsize=1)
def load_config(root: Path | None = None) -> ProjectConfig:
    """Load **all** shared YAML configs and return a ``ProjectConfig``.

    Results are cached; subsequent calls with the same *root* return the same
    object.  Pass ``root=None`` to auto-detect the project root.
    """
    project_root = find_project_root(root) if root is None else Path(root).resolve()
    shared = project_root / "shared"

    agents = _parse_agents(_load_yaml(shared / "agents.yaml"))
    quality_gates = _parse_quality_gates(_load_yaml(shared / "quality-gates.yaml"))
    tools = _parse_tools(_load_yaml(shared / "tools.yaml"))
    mcp_servers = _parse_mcp_servers(_load_yaml(shared / "mcp-servers.yaml"))

    return ProjectConfig(
        root=project_root,
        agents=agents,
        quality_gates=quality_gates,
        tools=tools,
        mcp_servers=mcp_servers,
    )


def reload_config(root: Path | None = None) -> ProjectConfig:
    """Clear the cache and reload configuration from disk."""
    load_config.cache_clear()
    return load_config(root)
