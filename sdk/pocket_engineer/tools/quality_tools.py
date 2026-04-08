"""Quality gate tools.

Provides functions that agents (and the orchestrator) use to validate that
a pipeline phase has met its exit criteria before advancing.  Gate
definitions are loaded from ``shared/quality-gates.yaml``.
"""

from __future__ import annotations

import json
import logging
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any

from ..config import ProjectConfig, QualityGateConfig, load_config

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Built-in gate definitions (used when quality-gates.yaml is absent)
# ---------------------------------------------------------------------------

_BUILTIN_GATES: dict[str, dict[str, Any]] = {
    "REQUIREMENTS": {
        "required_artifacts": [
            "workspace/specs/requirements.md",
            "workspace/specs/user-stories.md",
        ],
        "pass_criteria": {},
    },
    "ARCHITECTURE": {
        "required_artifacts": [
            "workspace/design/system-design.md",
            "workspace/design/api-contracts.md",
        ],
        "pass_criteria": {},
    },
    "IMPLEMENTATION": {
        "required_artifacts": ["workspace/src/"],
        "pass_criteria": {},
    },
    "CODE_REVIEW": {
        "required_artifacts": ["workspace/specs/code-review-report.md"],
        "pass_criteria": {"no_critical_findings": True},
    },
    "TESTING": {
        "required_artifacts": ["workspace/tests/"],
        "pass_criteria": {"min_coverage": 0},
    },
    "SECURITY": {
        "required_artifacts": ["workspace/specs/security-report.md"],
        "pass_criteria": {"no_critical_findings": True},
    },
    "DOCUMENTATION": {
        "required_artifacts": ["workspace/docs/README.md"],
        "pass_criteria": {},
    },
    "DEVOPS": {
        "required_artifacts": ["workspace/infra/"],
        "pass_criteria": {},
    },
    "MONITORING": {
        "required_artifacts": ["workspace/infra/monitoring/"],
        "pass_criteria": {},
    },
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_gate(phase: str, config: ProjectConfig | None = None) -> QualityGateConfig:
    """Return the gate config for *phase*, falling back to built-in defaults."""
    cfg = config or load_config()
    if phase in cfg.quality_gates:
        return cfg.quality_gates[phase]
    builtin = _BUILTIN_GATES.get(phase, {})
    return QualityGateConfig(
        phase=phase,
        required_artifacts=builtin.get("required_artifacts", []),
        pass_criteria=builtin.get("pass_criteria", {}),
    )


def _artifact_exists(artifact: str, root: Path) -> bool:
    """Check whether an artifact (file or directory) exists relative to *root*."""
    path = root / artifact
    if artifact.endswith("/"):
        # Directory: must exist and contain at least one entry.
        return path.is_dir() and any(path.iterdir())
    return path.is_file() and path.stat().st_size > 0


def _check_no_critical(report_path: Path) -> bool:
    """Scan a report file for ``CRITICAL`` findings.  Returns True if none found."""
    if not report_path.exists():
        return True  # No report means no findings.
    content = report_path.read_text(encoding="utf-8").upper()
    return "CRITICAL" not in content


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def check_quality_gate(phase: str) -> dict[str, Any]:
    """Validate the quality gate for *phase*.

    Returns a dict with ``passed`` (bool), ``phase``, ``missing_artifacts``,
    and ``details``.
    """
    config = load_config()
    gate = _get_gate(phase, config)

    missing: list[str] = []
    for artifact in gate.required_artifacts:
        if not _artifact_exists(artifact, config.root):
            missing.append(artifact)

    details: list[str] = []
    criteria = gate.pass_criteria

    # Check: no critical findings
    if criteria.get("no_critical_findings"):
        report_candidates = [
            config.root / "workspace" / "specs" / "code-review-report.md",
            config.root / "workspace" / "specs" / "security-report.md",
        ]
        for rp in report_candidates:
            if rp.exists() and not _check_no_critical(rp):
                details.append(f"CRITICAL findings detected in {rp.name}")

    # Check: minimum coverage threshold
    min_cov = criteria.get("min_coverage")
    if min_cov is not None and min_cov > 0:
        cov = _read_coverage_pct(config)
        if cov is not None and cov < min_cov:
            details.append(f"Coverage {cov:.1f}% below threshold {min_cov}%")

    passed = len(missing) == 0 and len(details) == 0
    return {
        "passed": passed,
        "phase": phase,
        "missing_artifacts": missing,
        "details": details,
    }


def get_quality_report() -> dict[str, Any]:
    """Return a summary of quality gate status for every known phase."""
    phases = list(_BUILTIN_GATES.keys())
    config = load_config()
    # Include any extra phases from YAML
    for phase in config.quality_gates:
        if phase not in phases:
            phases.append(phase)

    results: dict[str, Any] = {}
    for phase in phases:
        results[phase] = check_quality_gate(phase)
    return {"gates": results}


def run_linter(path: str) -> dict[str, Any]:
    """Run a configured linter against *path*.

    Attempts to use the linter specified in ``shared/tools.yaml`` under the
    ``linter`` key.  Falls back to ``ruff check`` if available, then
    ``flake8``.

    Returns a dict with ``success``, ``output``, and ``linter`` used.
    """
    config = load_config()
    target = Path(path).resolve()

    # Workspace boundary check
    if not target.is_relative_to(config.root):
        return {"success": False, "output": "Target path is outside the project workspace", "linter": ""}

    # Determine linter command
    linter_cfg = config.tools.get("linter")
    if linter_cfg and linter_cfg.command:
        cmd = linter_cfg.command
    else:
        # Best-effort fallback
        cmd = "ruff check"

    cmd_args = shlex.split(cmd) + [str(target)]
    try:
        result = subprocess.run(
            cmd_args,
            shell=False,
            capture_output=True,
            text=True,
            timeout=120,
            cwd=str(config.root),
        )
        return {
            "success": result.returncode == 0,
            "output": result.stdout or result.stderr,
            "linter": cmd,
        }
    except FileNotFoundError:
        return {"success": False, "output": f"Linter {cmd!r} not found", "linter": cmd}
    except subprocess.TimeoutExpired:
        return {"success": False, "output": "Linter timed out after 120s", "linter": cmd}


def check_coverage(path: str) -> dict[str, Any]:
    """Check test coverage for the project at *path*.

    Attempts ``pytest --cov`` and parses the total coverage percentage.

    Returns a dict with ``success``, ``coverage_pct``, and ``output``.
    """
    config = load_config()
    target = Path(path).resolve()

    # Workspace boundary check
    if not target.is_relative_to(config.root):
        return {"success": False, "coverage_pct": None, "output": "Target path is outside the project workspace"}

    cmd_args = [sys.executable, "-m", "pytest", f"--cov={target}", "--cov-report=term-missing", "-q"]
    try:
        result = subprocess.run(
            cmd_args,
            shell=False,
            capture_output=True,
            text=True,
            timeout=300,
            cwd=str(config.root),
        )
        coverage_pct = _parse_coverage_output(result.stdout)
        return {
            "success": result.returncode == 0,
            "coverage_pct": coverage_pct,
            "output": result.stdout or result.stderr,
        }
    except FileNotFoundError:
        return {"success": False, "coverage_pct": None, "output": "pytest not found"}
    except subprocess.TimeoutExpired:
        return {"success": False, "coverage_pct": None, "output": "Coverage check timed out"}


def validate_artifacts(phase: str) -> dict[str, Any]:
    """Check that all required artifacts for *phase* exist and are non-empty.

    This is a lighter-weight check than ``check_quality_gate`` -- it only
    validates artifact existence, not semantic pass criteria.
    """
    config = load_config()
    gate = _get_gate(phase, config)
    present: list[str] = []
    missing: list[str] = []
    for artifact in gate.required_artifacts:
        if _artifact_exists(artifact, config.root):
            present.append(artifact)
        else:
            missing.append(artifact)
    return {
        "phase": phase,
        "present": present,
        "missing": missing,
        "all_present": len(missing) == 0,
    }


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _parse_coverage_output(output: str) -> float | None:
    """Extract total coverage percentage from pytest-cov output."""
    for line in reversed(output.splitlines()):
        line = line.strip()
        if "TOTAL" in line and "%" in line:
            # Typical format: "TOTAL   123   12   90%"
            parts = line.split()
            for part in reversed(parts):
                part = part.rstrip("%")
                try:
                    return float(part)
                except ValueError:
                    continue
    return None


def _read_coverage_pct(config: ProjectConfig) -> float | None:
    """Try to read a coverage percentage from a stored coverage report."""
    coverage_json = config.tracking_dir / "coverage.json"
    if coverage_json.exists():
        try:
            data = json.loads(coverage_json.read_text(encoding="utf-8"))
            return data.get("totals", {}).get("percent_covered")
        except (json.JSONDecodeError, KeyError):
            pass
    return None
