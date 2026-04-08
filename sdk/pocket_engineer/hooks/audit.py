"""Activity logging hook.

Logs every tool invocation to ``workspace/.tracking/audit-log.jsonl`` in
append-only JSONL format.  The hook is async-safe and uses a file lock to
avoid interleaved writes when multiple agents run concurrently.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Coroutine

from ..config import load_config

logger = logging.getLogger(__name__)


class AuditHook:
    """Wraps tool calls with audit logging."""

    def __init__(self, log_path: Path | None = None) -> None:
        config = load_config()
        self._log_path = log_path or (config.tracking_dir / "audit-log.jsonl")
        self._log_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = asyncio.Lock()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def wrap_sync(
        self,
        agent_name: str,
        tool_name: str,
        func: Callable[..., Any],
    ) -> Callable[..., Any]:
        """Return a synchronous wrapper that logs before and after *func*."""

        def wrapper(*args: Any, **kwargs: Any) -> Any:
            start = time.monotonic()
            error: str | None = None
            result: Any = None
            try:
                result = func(*args, **kwargs)
                return result
            except Exception as exc:
                error = str(exc)
                raise
            finally:
                elapsed = time.monotonic() - start
                self._write_entry(
                    agent=agent_name,
                    tool=tool_name,
                    args=_summarise_args(args, kwargs),
                    result_summary=_summarise_result(result, error),
                    elapsed_s=round(elapsed, 3),
                )

        return wrapper

    def wrap_async(
        self,
        agent_name: str,
        tool_name: str,
        func: Callable[..., Coroutine[Any, Any, Any]],
    ) -> Callable[..., Coroutine[Any, Any, Any]]:
        """Return an async wrapper that logs before and after *func*."""

        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            start = time.monotonic()
            error: str | None = None
            result: Any = None
            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as exc:
                error = str(exc)
                raise
            finally:
                elapsed = time.monotonic() - start
                await self._write_entry_async(
                    agent=agent_name,
                    tool=tool_name,
                    args=_summarise_args(args, kwargs),
                    result_summary=_summarise_result(result, error),
                    elapsed_s=round(elapsed, 3),
                )

        return wrapper

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _make_entry(
        self,
        *,
        agent: str,
        tool: str,
        args: str,
        result_summary: str,
        elapsed_s: float,
    ) -> dict[str, Any]:
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "agent": agent,
            "tool": tool,
            "args": args,
            "result_summary": result_summary,
            "elapsed_s": elapsed_s,
        }

    def _write_entry(self, **kwargs: Any) -> None:
        entry = self._make_entry(**kwargs)
        try:
            with open(self._log_path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, default=str) + "\n")
        except OSError:
            logger.warning("Failed to write audit log entry", exc_info=True)

    async def _write_entry_async(self, **kwargs: Any) -> None:
        entry = self._make_entry(**kwargs)
        async with self._lock:
            try:
                with open(self._log_path, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(entry, default=str) + "\n")
            except OSError:
                logger.warning("Failed to write audit log entry", exc_info=True)


# ---------------------------------------------------------------------------
# Summarisation helpers
# ---------------------------------------------------------------------------

def _summarise_args(args: tuple[Any, ...], kwargs: dict[str, Any]) -> str:
    """Produce a short string representation of call arguments."""
    parts: list[str] = []
    for a in args:
        s = repr(a)
        if len(s) > 120:
            s = s[:117] + "..."
        parts.append(s)
    for k, v in kwargs.items():
        s = repr(v)
        if len(s) > 120:
            s = s[:117] + "..."
        parts.append(f"{k}={s}")
    return ", ".join(parts)


def _summarise_result(result: Any, error: str | None) -> str:
    """Produce a short summary of a tool call's outcome."""
    if error:
        return f"ERROR: {error[:200]}"
    if result is None:
        return "None"
    s = repr(result)
    if len(s) > 200:
        return s[:197] + "..."
    return s
