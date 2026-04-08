"""MCP server loader from YAML.

Reads ``shared/mcp-servers.yaml``, resolves environment variables in config
values, and provides per-agent filtering based on the ``used_by`` field.
"""

from __future__ import annotations

import logging
import os
import re
from typing import Any

import claude_agent_sdk as sdk

from ..config import McpServerConfig, ProjectConfig, load_config

logger = logging.getLogger(__name__)

# Pattern that matches ``${VAR}`` or ``$VAR`` for env-var interpolation.
_ENV_VAR_RE = re.compile(r"\$\{([^}]+)\}|\$([A-Za-z_][A-Za-z0-9_]*)")


def _resolve_env(value: str) -> str:
    """Replace ``${VAR}`` / ``$VAR`` tokens with their environment values.

    Missing variables are replaced with the empty string and a warning is
    logged.
    """

    # Security-sensitive env vars that must not silently resolve to empty
    _SECURITY_SENSITIVE = {"GITHUB_TOKEN", "DATABASE_URL", "SLACK_BOT_TOKEN",
                           "ANTHROPIC_API_KEY", "PE_API_KEY", "PE_ADMIN_KEY"}
    missing: list[str] = []

    def _sub(match: re.Match[str]) -> str:
        var_name = match.group(1) or match.group(2)
        val = os.environ.get(var_name)
        if val is None:
            if var_name in _SECURITY_SENSITIVE:
                missing.append(var_name)
            else:
                logger.warning("Environment variable %r is not set", var_name)
            return ""
        return val

    result = _ENV_VAR_RE.sub(_sub, value)
    if missing:
        raise ValueError(
            f"Required security-sensitive environment variable(s) not set: {', '.join(missing)}"
        )
    return result


def _resolve_env_dict(mapping: dict[str, str]) -> dict[str, str]:
    return {k: _resolve_env(v) for k, v in mapping.items()}


class McpServerRegistry:
    """Registry of MCP server configurations loaded from YAML."""

    def __init__(self, config: ProjectConfig | None = None) -> None:
        self.config = config or load_config()
        self._servers: dict[str, McpServerConfig] = dict(self.config.mcp_servers)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get(self, name: str) -> McpServerConfig | None:
        """Return the raw config for the server named *name*."""
        return self._servers.get(name)

    def servers_for_agent(self, agent_name: str) -> list[Any]:
        """Return a list of SDK-compatible MCP server objects for *agent_name*.

        Only servers whose ``used_by`` list includes *agent_name* (or whose
        ``used_by`` list is empty, meaning available to all) are returned.
        Servers whose backing command cannot be resolved are silently skipped.
        """
        result: list[Any] = []
        for cfg in self._servers.values():
            if cfg.used_by and agent_name not in cfg.used_by:
                continue
            try:
                server = self._build_server(cfg)
                result.append(server)
            except Exception:
                logger.warning(
                    "Failed to build MCP server %r for agent %r; skipping.",
                    cfg.name,
                    agent_name,
                    exc_info=True,
                )
        return result

    def all_servers(self) -> dict[str, McpServerConfig]:
        """Return all loaded server configs."""
        return dict(self._servers)

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    @staticmethod
    def _build_server(cfg: McpServerConfig) -> Any:
        """Construct an ``sdk.MCPServer`` (or equivalent) from config."""
        resolved_env = _resolve_env_dict(cfg.env)
        resolved_args = [_resolve_env(a) for a in cfg.args]
        resolved_cmd = _resolve_env(cfg.command)

        # Use the SDK's MCPServer class if available; otherwise fall back to
        # a plain dict that the SDK can consume.
        if hasattr(sdk, "MCPServer"):
            return sdk.MCPServer(
                name=cfg.name,
                command=resolved_cmd,
                args=resolved_args,
                env=resolved_env,
            )

        # Fallback: return a dict representation.
        return {
            "name": cfg.name,
            "command": resolved_cmd,
            "args": resolved_args,
            "env": resolved_env,
        }
