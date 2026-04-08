"""Pipeline state and task tracking tools.

Every public function in this module is designed to be used as a tool by
Claude agents via the Agent SDK.  They read and write JSON files under
``workspace/.tracking/``.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..config import load_config

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _tracking_dir() -> Path:
    """Return the tracking directory, creating it if necessary."""
    path = load_config().tracking_dir
    path.mkdir(parents=True, exist_ok=True)
    return path


def _read_json(path: Path) -> dict[str, Any]:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------------
# Pipeline state tools
# ---------------------------------------------------------------------------

_DEFAULT_PIPELINE_STATE: dict[str, Any] = {
    "currentPhase": "INTAKE",
    "completedPhases": [],
    "blockers": [],
    "cycleCount": 0,
    "agentOutputs": {},
    "startedAt": None,
    "updatedAt": None,
}


def get_pipeline_state() -> dict[str, Any]:
    """Read the current pipeline state from ``workspace/.tracking/pipeline-state.json``.

    Returns the full state dict.  If the file does not exist yet, a default
    state rooted at the ``INTAKE`` phase is returned (but **not** persisted).
    """
    state_path = _tracking_dir() / "pipeline-state.json"
    state = _read_json(state_path)
    if not state:
        return dict(_DEFAULT_PIPELINE_STATE)
    return state


def update_pipeline_phase(phase: str, status: str = "in_progress") -> dict[str, Any]:
    """Transition the pipeline to *phase* and record *status*.

    Parameters
    ----------
    phase:
        The SDLC phase name (e.g. ``REQUIREMENTS``, ``ARCHITECTURE``).
    status:
        One of ``in_progress``, ``completed``, ``blocked``, ``failed``.

    Returns
    -------
    dict
        The updated pipeline state.
    """
    state_path = _tracking_dir() / "pipeline-state.json"
    state = _read_json(state_path) or dict(_DEFAULT_PIPELINE_STATE)

    previous_phase = state.get("currentPhase")

    if status == "completed" and previous_phase and previous_phase not in state.get("completedPhases", []):
        state.setdefault("completedPhases", []).append(previous_phase)

    if status in ("in_progress", "completed"):
        state["currentPhase"] = phase

    if status == "blocked":
        state.setdefault("blockers", []).append(
            {"phase": phase, "timestamp": _now_iso()}
        )

    state["updatedAt"] = _now_iso()
    if state.get("startedAt") is None:
        state["startedAt"] = state["updatedAt"]

    _write_json(state_path, state)
    return state


# ---------------------------------------------------------------------------
# Task tracking tools
# ---------------------------------------------------------------------------

def get_tasks() -> list[dict[str, Any]]:
    """Read all tasks from ``workspace/.tracking/tasks.json``."""
    tasks_path = _tracking_dir() / "tasks.json"
    data = _read_json(tasks_path)
    return data.get("tasks", [])


def create_task(
    title: str,
    description: str = "",
    assignee: str = "",
    priority: str = "medium",
) -> dict[str, Any]:
    """Create a new task and persist it.

    Parameters
    ----------
    title:
        Short summary of the task.
    description:
        Detailed description.
    assignee:
        Agent name responsible for the task.
    priority:
        One of ``low``, ``medium``, ``high``, ``critical``.

    Returns
    -------
    dict
        The newly created task record.
    """
    tasks_path = _tracking_dir() / "tasks.json"
    data = _read_json(tasks_path) or {"tasks": []}

    task: dict[str, Any] = {
        "id": str(uuid.uuid4())[:8],
        "title": title,
        "description": description,
        "assignee": assignee,
        "priority": priority,
        "status": "open",
        "createdAt": _now_iso(),
        "updatedAt": _now_iso(),
    }
    data.setdefault("tasks", []).append(task)
    _write_json(tasks_path, data)
    return task


def update_task(task_id: str, status: str) -> dict[str, Any]:
    """Update the status of a task identified by *task_id*.

    Parameters
    ----------
    task_id:
        The short UUID assigned at creation time.
    status:
        New status string (e.g. ``in_progress``, ``completed``, ``blocked``).

    Returns
    -------
    dict
        The updated task, or an error dict if the task was not found.
    """
    tasks_path = _tracking_dir() / "tasks.json"
    data = _read_json(tasks_path) or {"tasks": []}

    for task in data.get("tasks", []):
        if task.get("id") == task_id:
            task["status"] = status
            task["updatedAt"] = _now_iso()
            _write_json(tasks_path, data)
            return task

    return {"error": f"Task {task_id!r} not found"}


# ---------------------------------------------------------------------------
# Context summary
# ---------------------------------------------------------------------------

def get_project_context() -> dict[str, Any]:
    """Return a high-level summary of the workspace state.

    Includes pipeline state, task counts by status, and a listing of
    workspace directories.
    """
    config = load_config()
    workspace = config.workspace_dir

    # Pipeline state
    pipeline = get_pipeline_state()

    # Task summary
    tasks = get_tasks()
    task_summary: dict[str, int] = {}
    for t in tasks:
        s = t.get("status", "unknown")
        task_summary[s] = task_summary.get(s, 0) + 1

    # Workspace file listing (top-level dirs only)
    dirs: list[str] = []
    if workspace.exists():
        dirs = sorted(
            d.name for d in workspace.iterdir() if d.is_dir() and not d.name.startswith(".")
        )

    return {
        "pipeline": pipeline,
        "taskSummary": task_summary,
        "totalTasks": len(tasks),
        "workspaceDirs": dirs,
        "projectRoot": str(config.root),
    }
