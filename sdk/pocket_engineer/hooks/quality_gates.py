"""Phase gate enforcement hook.

Before the orchestrator transitions to a new pipeline phase, this hook
validates that the current phase's quality gate has been satisfied.  It reads
gate definitions from ``shared/quality-gates.yaml`` (with built-in fallbacks),
checks that required artifacts exist, and evaluates pass criteria such as
"no CRITICAL findings" and minimum coverage thresholds.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from ..config import load_config
from ..tools.quality_tools import check_quality_gate, validate_artifacts

logger = logging.getLogger(__name__)


@dataclass
class GateResult:
    """Outcome of a quality-gate check."""

    phase: str
    passed: bool
    missing_artifacts: list[str] = field(default_factory=list)
    details: list[str] = field(default_factory=list)

    def summary(self) -> str:
        """Human-readable one-line summary."""
        if self.passed:
            return f"[PASS] Quality gate for {self.phase} passed."
        parts = [f"[FAIL] Quality gate for {self.phase} failed."]
        if self.missing_artifacts:
            parts.append(f"  Missing artifacts: {', '.join(self.missing_artifacts)}")
        for d in self.details:
            parts.append(f"  - {d}")
        return "\n".join(parts)


class QualityGateHook:
    """Hook that enforces quality gates between pipeline phases."""

    def __init__(self) -> None:
        self.config = load_config()

    def check(self, phase: str) -> GateResult:
        """Evaluate the quality gate for *phase*.

        Parameters
        ----------
        phase:
            The pipeline phase whose exit criteria should be validated
            (e.g. ``REQUIREMENTS``, ``CODE_REVIEW``).

        Returns
        -------
        GateResult
            Contains ``passed`` status, any missing artifacts, and detail
            messages explaining failures.
        """
        result = check_quality_gate(phase)
        gate_result = GateResult(
            phase=phase,
            passed=result["passed"],
            missing_artifacts=result.get("missing_artifacts", []),
            details=result.get("details", []),
        )

        if gate_result.passed:
            logger.info("Quality gate PASSED for phase %s", phase)
        else:
            logger.warning("Quality gate FAILED for phase %s: %s", phase, gate_result.summary())

        return gate_result

    def check_before_transition(self, from_phase: str, to_phase: str) -> GateResult:
        """Validate *from_phase* gate before allowing transition to *to_phase*.

        This is the primary entry point used by the orchestrator.  It checks
        the outgoing phase's gate, logs the result, and returns it so the
        orchestrator can decide whether to proceed.
        """
        logger.info("Checking gate: %s -> %s", from_phase, to_phase)
        return self.check(from_phase)

    def validate_phase_artifacts(self, phase: str) -> dict[str, Any]:
        """Light-weight artifact-only check (no semantic criteria).

        Useful for progress reporting without full gate evaluation.
        """
        return validate_artifacts(phase)
