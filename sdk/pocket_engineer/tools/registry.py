"""Dynamic tool registration system.

Reads ``shared/tools.yaml``, registers tools by name, and supports runtime
lookup by agent name (which tools an agent is allowed to use).  Tools can be
added and removed at runtime.
"""

from __future__ import annotations

import logging
import shutil
from typing import Any, Callable

from ..config import ProjectConfig, ToolConfig, load_config

logger = logging.getLogger(__name__)


class ToolRegistry:
    """Central registry mapping tool names to callable implementations.

    The registry is seeded from ``shared/tools.yaml`` but allows dynamic
    additions and removals at runtime.
    """

    def __init__(self, config: ProjectConfig | None = None) -> None:
        self.config = config or load_config()
        self._tool_configs: dict[str, ToolConfig] = dict(self.config.tools)
        self._implementations: dict[str, Callable[..., Any]] = {}
        self._register_builtins()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def register(self, name: str, func: Callable[..., Any]) -> None:
        """Register a callable *func* under *name*, overwriting any previous entry."""
        self._implementations[name] = func
        logger.debug("Registered tool %r", name)

    def unregister(self, name: str) -> None:
        """Remove a tool by name.  No-op if the tool is not registered."""
        self._implementations.pop(name, None)
        self._tool_configs.pop(name, None)
        logger.debug("Unregistered tool %r", name)

    def get(self, name: str) -> Callable[..., Any] | None:
        """Look up a tool implementation by name."""
        return self._implementations.get(name)

    def is_available(self, name: str) -> bool:
        """Return ``True`` if the tool is registered **and** its backing command exists.

        For tools that specify a ``command`` in the YAML config, this checks
        whether the executable can be found on ``$PATH``.  Tools that are pure
        Python callables are always considered available.
        """
        if name not in self._implementations:
            return False
        cfg = self._tool_configs.get(name)
        if cfg and cfg.command:
            return shutil.which(cfg.command.split()[0]) is not None
        return True

    def tools_for_agent(self, agent_name: str) -> list[Callable[..., Any]]:
        """Return the list of tool callables that *agent_name* is allowed to use.

        The mapping comes from the ``tools`` list in ``agents.yaml``.
        """
        agent_cfg = self.config.agents.get(agent_name)
        if agent_cfg is None:
            return []
        result: list[Callable[..., Any]] = []
        for tool_name in agent_cfg.tools:
            # Normalise: strip modifier suffixes like ``Bash(ro)`` -> ``bash``
            normalised = tool_name.split("(")[0].strip().lower()
            impl = self._implementations.get(normalised) or self._implementations.get(tool_name)
            if impl is not None:
                result.append(impl)
            else:
                logger.debug("Tool %r for agent %r has no registered implementation", tool_name, agent_name)
        return result

    def list_tools(self) -> list[str]:
        """Return the names of all registered tools."""
        return sorted(self._implementations)

    def list_configs(self) -> dict[str, ToolConfig]:
        """Return a copy of all tool configurations loaded from YAML."""
        return dict(self._tool_configs)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _register_builtins(self) -> None:
        """Register built-in PocketEngineer tools (project & quality)."""
        from .project_tools import (
            create_task,
            get_pipeline_state,
            get_project_context,
            get_tasks,
            update_pipeline_phase,
            update_task,
        )
        from .quality_tools import (
            check_coverage,
            check_quality_gate,
            get_quality_report,
            run_linter,
            validate_artifacts,
        )

        builtins: dict[str, Callable[..., Any]] = {
            "get_pipeline_state": get_pipeline_state,
            "update_pipeline_phase": update_pipeline_phase,
            "get_tasks": get_tasks,
            "create_task": create_task,
            "update_task": update_task,
            "get_project_context": get_project_context,
            "check_quality_gate": check_quality_gate,
            "get_quality_report": get_quality_report,
            "run_linter": run_linter,
            "check_coverage": check_coverage,
            "validate_artifacts": validate_artifacts,
        }
        for name, func in builtins.items():
            self.register(name, func)
