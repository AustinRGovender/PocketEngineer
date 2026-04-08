"""SDLC pipeline orchestrator.

Implements the full state machine that drives work through the PocketEngineer
pipeline:

    INTAKE -> REQUIREMENTS -> ARCHITECTURE -> IMPLEMENTATION -> CODE_REVIEW
    -> TESTING -> (SECURITY || DOCUMENTATION || DEVOPS) -> MONITORING -> DELIVERY

The orchestrator creates agent instances from YAML configuration, dispatches
work to them, enforces quality gates between phases, handles the CODE_REVIEW
<-> IMPLEMENTATION feedback loop (max 3 cycles), runs the three post-testing
phases in parallel via ``anyio``, and persists pipeline state throughout.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any

import anyio
import claude_agent_sdk as sdk

from .agents import AgentLoader
from .config import ProjectConfig, load_config
from .hooks.audit import AuditHook
from .hooks.quality_gates import GateResult, QualityGateHook
from .tools.project_tools import get_pipeline_state, update_pipeline_phase

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Pipeline phases
# ---------------------------------------------------------------------------

class Phase(str, Enum):
    """Ordered SDLC phases."""

    INTAKE = "INTAKE"
    REQUIREMENTS = "REQUIREMENTS"
    ARCHITECTURE = "ARCHITECTURE"
    IMPLEMENTATION = "IMPLEMENTATION"
    CODE_REVIEW = "CODE_REVIEW"
    TESTING = "TESTING"
    SECURITY = "SECURITY"
    DOCUMENTATION = "DOCUMENTATION"
    DEVOPS = "DEVOPS"
    MONITORING = "MONITORING"
    DELIVERY = "DELIVERY"


# The sequential ordering (parallel phases are handled specially).
_SEQUENTIAL_PHASES: list[Phase] = [
    Phase.INTAKE,
    Phase.REQUIREMENTS,
    Phase.ARCHITECTURE,
    Phase.IMPLEMENTATION,
    Phase.CODE_REVIEW,
    Phase.TESTING,
    # SECURITY / DOCUMENTATION / DEVOPS handled as parallel group
    Phase.MONITORING,
    Phase.DELIVERY,
]

_PARALLEL_PHASES: list[Phase] = [Phase.SECURITY, Phase.DOCUMENTATION, Phase.DEVOPS]

MAX_REVIEW_CYCLES = 3


# ---------------------------------------------------------------------------
# Phase result
# ---------------------------------------------------------------------------

@dataclass
class PhaseResult:
    """Outcome of running a single pipeline phase."""

    phase: str
    status: str  # "completed", "failed", "blocked"
    output: str = ""
    passed: bool = True
    error: str | None = None
    findings: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------

class Orchestrator:
    """Drives the full SDLC pipeline from intake to delivery."""

    def __init__(self, config: ProjectConfig | None = None) -> None:
        self.config = config or load_config()
        self.agent_loader = AgentLoader(self.config)
        self.quality_hook = QualityGateHook()
        self.audit_hook = AuditHook()
        self._cycle_count: int = 0

    # ------------------------------------------------------------------
    # Main entry point
    # ------------------------------------------------------------------

    async def run_pipeline(self, request: str) -> dict[str, Any]:
        """Execute the complete SDLC pipeline for *request*.

        Returns a summary dict with the final pipeline state, phase results,
        and any escalations that occurred.
        """
        logger.info("Starting pipeline for request: %.120s", request)
        results: dict[str, PhaseResult] = {}
        escalations: list[str] = []

        # -- INTAKE -------------------------------------------------------
        update_pipeline_phase(Phase.INTAKE.value, "in_progress")
        update_pipeline_phase(Phase.REQUIREMENTS.value, "in_progress")

        # -- REQUIREMENTS --------------------------------------------------
        results["REQUIREMENTS"] = await self.run_phase(Phase.REQUIREMENTS, context=request)

        gate = self._check_gate(Phase.REQUIREMENTS)
        if not gate.passed:
            return self._build_summary(results, escalations, blocked_at="REQUIREMENTS")

        # -- ARCHITECTURE --------------------------------------------------
        results["ARCHITECTURE"] = await self.run_phase(Phase.ARCHITECTURE)

        gate = self._check_gate(Phase.ARCHITECTURE)
        if not gate.passed:
            return self._build_summary(results, escalations, blocked_at="ARCHITECTURE")

        # -- IMPLEMENTATION <-> CODE_REVIEW loop ---------------------------
        for cycle in range(1, MAX_REVIEW_CYCLES + 1):
            self._cycle_count = cycle
            self._update_state_cycle_count(cycle)

            results["IMPLEMENTATION"] = await self.run_phase(Phase.IMPLEMENTATION)
            gate = self._check_gate(Phase.IMPLEMENTATION)
            if not gate.passed:
                return self._build_summary(results, escalations, blocked_at="IMPLEMENTATION")

            review_result = await self.run_phase(Phase.CODE_REVIEW)
            results["CODE_REVIEW"] = review_result

            if review_result.passed:
                logger.info("Code review passed on cycle %d", cycle)
                break

            logger.warning(
                "Code review cycle %d/%d: findings detected, looping back.",
                cycle,
                MAX_REVIEW_CYCLES,
            )
            if cycle == MAX_REVIEW_CYCLES:
                msg = (
                    f"Code review still has findings after {MAX_REVIEW_CYCLES} cycles. "
                    f"Escalating to user."
                )
                logger.error(msg)
                escalations.append(msg)

        # -- TESTING -------------------------------------------------------
        results["TESTING"] = await self.run_phase(Phase.TESTING)

        gate = self._check_gate(Phase.TESTING)
        if not gate.passed:
            return self._build_summary(results, escalations, blocked_at="TESTING")

        # -- PARALLEL: SECURITY, DOCUMENTATION, DEVOPS ---------------------
        parallel_results: dict[str, PhaseResult] = {}

        async def _run_parallel(phase: Phase) -> None:
            parallel_results[phase.value] = await self.run_phase(phase)

        async with anyio.create_task_group() as tg:
            for phase in _PARALLEL_PHASES:
                tg.start_soon(_run_parallel, phase)

        results.update(parallel_results)

        # Check for critical blockers from parallel phases
        for phase in _PARALLEL_PHASES:
            pr = parallel_results.get(phase.value)
            if pr and not pr.passed:
                gate_check = self._check_gate(phase)
                if not gate_check.passed and any("CRITICAL" in d for d in gate_check.details):
                    escalations.append(
                        f"CRITICAL blocker in {phase.value}: {gate_check.summary()}"
                    )

        # -- MONITORING ----------------------------------------------------
        results["MONITORING"] = await self.run_phase(Phase.MONITORING)

        # -- DELIVERY ------------------------------------------------------
        results["DELIVERY"] = await self.run_phase(Phase.DELIVERY)

        update_pipeline_phase(Phase.DELIVERY.value, "completed")
        logger.info("Pipeline completed successfully.")

        return self._build_summary(results, escalations)

    # ------------------------------------------------------------------
    # Single phase execution
    # ------------------------------------------------------------------

    async def run_phase(
        self,
        phase: Phase,
        context: str = "",
        retry: bool = True,
    ) -> PhaseResult:
        """Run a single pipeline *phase* by dispatching to the responsible agent.

        If *context* is provided, it is appended to the agent's prompt.
        On failure, one retry is attempted (unless *retry* is ``False``).
        """
        phase_name = phase.value
        logger.info("Running phase: %s", phase_name)
        update_pipeline_phase(phase_name, "in_progress")

        try:
            agent = self.agent_loader.get_for_phase(phase_name)
        except KeyError:
            logger.error("No agent configured for phase %s", phase_name)
            update_pipeline_phase(phase_name, "failed")
            return PhaseResult(
                phase=phase_name,
                status="failed",
                passed=False,
                error=f"No agent configured for phase {phase_name}",
            )

        prompt = self._build_phase_prompt(phase, context)

        for attempt in range(1, 3 if retry else 2):
            try:
                response = await self._invoke_agent(agent, prompt)
                result = self._evaluate_response(phase, response)
                if result.status == "completed":
                    update_pipeline_phase(phase_name, "completed")
                return result
            except Exception as exc:
                logger.warning(
                    "Phase %s attempt %d failed: %s", phase_name, attempt, exc
                )
                if attempt >= (2 if retry else 1):
                    update_pipeline_phase(phase_name, "failed")
                    return PhaseResult(
                        phase=phase_name,
                        status="failed",
                        passed=False,
                        error=str(exc),
                    )

        # Should not reach here, but be safe.
        return PhaseResult(phase=phase_name, status="failed", passed=False)

    # ------------------------------------------------------------------
    # Agent invocation
    # ------------------------------------------------------------------

    async def _invoke_agent(self, agent: sdk.Agent, prompt: str) -> str:
        """Call the SDK to run *agent* with the given *prompt*.

        Uses ``sdk.Runner`` if available; otherwise falls back to
        ``agent.run()``.
        """
        if hasattr(sdk, "Runner"):
            runner = sdk.Runner()
            result = await runner.run(agent=agent, input=prompt)
            # The result may be a RunResult or similar; extract text.
            if hasattr(result, "final_output"):
                return str(result.final_output)
            return str(result)

        # Fallback for older SDK versions.
        if hasattr(agent, "run"):
            result = await agent.run(prompt)
            return str(result)

        raise RuntimeError(
            "claude_agent_sdk does not expose a supported run interface"
        )

    # ------------------------------------------------------------------
    # Prompt construction
    # ------------------------------------------------------------------

    def _build_phase_prompt(self, phase: Phase, extra_context: str = "") -> str:
        """Build the dispatch prompt sent to an agent for *phase*."""
        state = get_pipeline_state()
        completed = state.get("completedPhases", [])

        lines = [
            f"## Current Phase: {phase.value}",
            f"Completed phases: {', '.join(completed) if completed else 'none'}",
            f"Review cycle: {self._cycle_count}",
            "",
            f"Project root: {self.config.root}",
            f"Workspace: {self.config.workspace_dir}",
            "",
        ]

        if extra_context:
            lines.extend(["### Context", extra_context, ""])

        # Phase-specific guidance
        guidance = _PHASE_GUIDANCE.get(phase)
        if guidance:
            lines.extend(["### Phase Guidance", guidance, ""])

        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Response evaluation
    # ------------------------------------------------------------------

    @staticmethod
    def _evaluate_response(phase: Phase, response: str) -> PhaseResult:
        """Parse an agent's response to determine pass/fail status."""
        upper = response.upper()
        has_critical = "CRITICAL" in upper

        # For CODE_REVIEW phase, critical findings mean the review did not pass.
        if phase == Phase.CODE_REVIEW and has_critical:
            return PhaseResult(
                phase=phase.value,
                status="completed",
                output=response,
                passed=False,
                findings=["CRITICAL findings in code review"],
            )

        # For SECURITY phase, critical findings block advancement.
        if phase == Phase.SECURITY and has_critical:
            return PhaseResult(
                phase=phase.value,
                status="blocked",
                output=response,
                passed=False,
                findings=["CRITICAL security findings"],
            )

        return PhaseResult(
            phase=phase.value,
            status="completed",
            output=response,
            passed=True,
        )

    # ------------------------------------------------------------------
    # Quality gates
    # ------------------------------------------------------------------

    def _check_gate(self, phase: Phase) -> GateResult:
        """Run the quality gate for *phase* and log the result."""
        return self.quality_hook.check(phase.value)

    # ------------------------------------------------------------------
    # State helpers
    # ------------------------------------------------------------------

    def _update_state_cycle_count(self, count: int) -> None:
        """Persist the current review cycle count."""
        from .tools.project_tools import _tracking_dir, _read_json, _write_json, _now_iso

        state_path = _tracking_dir() / "pipeline-state.json"
        state = _read_json(state_path) or {}
        state["cycleCount"] = count
        state["updatedAt"] = _now_iso()
        _write_json(state_path, state)

    @staticmethod
    def _build_summary(
        results: dict[str, PhaseResult],
        escalations: list[str],
        blocked_at: str | None = None,
    ) -> dict[str, Any]:
        """Assemble the final pipeline summary."""
        phase_summaries: dict[str, dict[str, Any]] = {}
        for name, pr in results.items():
            phase_summaries[name] = {
                "status": pr.status,
                "passed": pr.passed,
                "error": pr.error,
                "findings_count": len(pr.findings),
            }
        return {
            "completed": blocked_at is None,
            "blocked_at": blocked_at,
            "phases": phase_summaries,
            "escalations": escalations,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


# ---------------------------------------------------------------------------
# Phase-specific guidance snippets
# ---------------------------------------------------------------------------

_PHASE_GUIDANCE: dict[Phase, str] = {
    Phase.REQUIREMENTS: (
        "Analyse the user's request and produce:\n"
        "- workspace/specs/requirements.md\n"
        "- workspace/specs/user-stories.md\n"
        "All requirements must be testable and unambiguous."
    ),
    Phase.ARCHITECTURE: (
        "Using the requirements in workspace/specs/, produce:\n"
        "- workspace/design/system-design.md\n"
        "- workspace/design/api-contracts.md\n"
        "Select technologies justified by the project constraints."
    ),
    Phase.IMPLEMENTATION: (
        "Implement the system according to workspace/design/system-design.md.\n"
        "Write production source code under workspace/src/.\n"
        "If a code-review report exists, address its findings."
    ),
    Phase.CODE_REVIEW: (
        "Review all source code under workspace/src/.\n"
        "Produce workspace/specs/code-review-report.md with severity-classified findings.\n"
        "Reference specific file paths and line numbers."
    ),
    Phase.TESTING: (
        "Write unit, integration, and/or e2e tests under workspace/tests/.\n"
        "Ensure tests cover all user stories and acceptance criteria.\n"
        "Produce a coverage summary."
    ),
    Phase.SECURITY: (
        "Audit workspace/src/ and workspace/infra/ for vulnerabilities.\n"
        "Produce workspace/specs/security-report.md with severity-classified findings.\n"
        "Check dependencies for known CVEs."
    ),
    Phase.DOCUMENTATION: (
        "Produce workspace/docs/README.md at minimum.\n"
        "Documentation must match the actual implementation.\n"
        "Include setup instructions, usage examples, and API reference."
    ),
    Phase.DEVOPS: (
        "Produce CI/CD and containerisation configs under workspace/infra/.\n"
        "Configs must be environment-agnostic (no hardcoded secrets).\n"
        "Follow twelve-factor app principles."
    ),
    Phase.MONITORING: (
        "Produce monitoring configuration under workspace/infra/monitoring/.\n"
        "Define SLIs, SLOs, and alerting rules.\n"
        "Create runbooks that are actionable and specific."
    ),
    Phase.DELIVERY: (
        "Summarise the entire project delivery.\n"
        "Read pipeline-state.json and tasks.json for status.\n"
        "Produce a plain-language summary of progress, risks, and blockers."
    ),
}
