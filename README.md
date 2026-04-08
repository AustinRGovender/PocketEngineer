# PocketEngineer

## Project Overview

PocketEngineer is a multi-agent SDLC orchestration system that coordinates eleven specialized AI agents through a complete software development lifecycle pipeline. Each agent owns a specific domain (requirements, architecture, implementation, testing, security, etc.) and is invoked by a central orchestrator that manages phase transitions, quality gates, and artifact handoffs.

The system treats the entire SDLC as a state machine: a project enters at INTAKE and progresses through REQUIREMENTS, ARCHITECTURE, IMPLEMENTATION, CODE_REVIEW, TESTING, SECURITY, DOCUMENTATION, DEVOPS, MONITORING, and finally DELIVERY. Each phase produces typed artifacts, and quality gates enforce that no phase begins until its prerequisites are satisfied.

## Directory Structure

```
PocketEngineer/
├── CLAUDE.md                    # This file - project instructions
├── shared/
│   ├── agents.yaml              # Canonical agent definitions (models, tools, constraints)
│   ├── quality-gates.yaml       # Phase gate definitions and pass criteria
│   ├── tools.yaml               # Pluggable external tool registry
│   ├── mcp-servers.yaml         # MCP server configurations
│   └── prompts/                 # Per-agent system prompts (one .md per agent)
├── workspace/
│   ├── .tracking/
│   │   ├── pipeline-state.json  # Current pipeline execution state
│   │   └── tasks.json           # Task backlog and status
│   └── (project artifacts land here at runtime)
├── sdk/                         # V2 SDK-based runner (Python/TypeScript)
├── api/                         # REST API wrapper for the orchestration engine
├── ui/                          # Web UI for pipeline visualization and control
├── scripts/                     # Helper scripts (start, reset, export, etc.)
└── .claude/
    └── settings.json            # Claude Code tool permissions and environment config
```

## How to Run

### V1 - Claude Code (Interactive)

The simplest way to run PocketEngineer is directly inside Claude Code. Open this project folder in Claude Code and instruct the orchestrator agent to begin a pipeline. The orchestrator reads `shared/agents.yaml` to know which agents to invoke, consults `shared/quality-gates.yaml` before advancing phases, and writes all state to `workspace/.tracking/pipeline-state.json`.

```
# From the project root, open Claude Code and say:
"Start a new pipeline for: <your project description>"
```

### V2 - SDK Runner

The SDK runner (`sdk/`) provides a programmatic interface for running pipelines outside of Claude Code. It reads the same shared configuration files and drives agents via the Anthropic SDK.

```bash
# Install dependencies
cd sdk && npm install   # or: pip install -r requirements.txt

# Run a pipeline
node run.js --input "Build a REST API for inventory management"
```

### API + UI

For team or CI/CD use, launch the API server and optional web UI:

```bash
# Start the API server
cd api && npm start       # serves on http://localhost:3100

# Start the UI (separate terminal)
cd ui && npm run dev      # serves on http://localhost:5173
```

The API exposes endpoints for creating pipelines, checking status, approving gates, and streaming agent output. The UI connects to the API and renders a visual pipeline dashboard.

## Agent Roster

| Agent                | Model  | Primary Responsibility                              |
|----------------------|--------|-----------------------------------------------------|
| orchestrator         | opus   | Lead coordinator, phase routing, quality gates      |
| requirements-analyst | opus   | Elicit and formalize requirements, write user stories|
| architect            | opus   | System design, component diagrams, API contracts    |
| implementer          | sonnet | Write production code from architecture specs       |
| code-reviewer        | opus   | Static analysis, style checks, code quality review  |
| test-engineer        | sonnet | Write and run tests, measure coverage               |
| devops-engineer      | sonnet | CI/CD pipelines, Dockerfiles, infrastructure config |
| technical-writer     | sonnet | Documentation, READMEs, API docs, changelogs        |
| security-auditor     | opus   | Vulnerability scanning, dependency audits, SAST     |
| sre-engineer         | sonnet | Monitoring, alerting, health checks, runbooks       |
| project-manager      | haiku  | Status summaries, risk tracking, timeline estimates  |

All agent definitions live in `shared/agents.yaml`. Each agent has a dedicated system prompt in `shared/prompts/<agent-name>.md`.

## Pipeline State Machine

```
INTAKE -> REQUIREMENTS -> ARCHITECTURE -> IMPLEMENTATION -> CODE_REVIEW
  -> TESTING -> SECURITY ─┐
                           ├──> MONITORING -> DELIVERY
  -> DOCUMENTATION ────────┤
  -> DEVOPS ───────────────┘
```

Phase transitions are governed by quality gates defined in `shared/quality-gates.yaml`. A phase cannot begin until all of its `depends_on` phases have passed their gates. The orchestrator is responsible for evaluating gate conditions and routing work to the appropriate agent.

Pipeline state is persisted to `workspace/.tracking/pipeline-state.json` after every phase transition. This enables crash recovery - if a session is interrupted, the orchestrator can resume from the last completed phase.

## Pluggable Tool and MCP Architecture

PocketEngineer never hardcodes external tools. Instead, two registries define what tooling is available:

- **`shared/tools.yaml`** - CLI tools (linters, test runners, scanners). Each entry specifies the command, which agents may use it, and whether it is optional. At runtime, agents check tool availability before invoking.
- **`shared/mcp-servers.yaml`** - Model Context Protocol servers (GitHub, filesystem, databases). Each entry specifies the server command, arguments, environment variables, and which agents use it.

Both registries use `optional: true` by default, meaning a missing tool degrades gracefully rather than failing the pipeline. To add a new tool or MCP server, append an entry to the relevant YAML file - no code changes required.

## Quality Gate Conventions

Every pipeline phase defines:

1. **depends_on** - Which phases must be complete before this one starts.
2. **artifacts** - Files that the phase must produce in `workspace/`.
3. **gate** (optional) - A pass/fail condition evaluated against the artifacts.

The orchestrator checks gates before advancing. If a gate fails (e.g., "No CRITICAL findings" in a security report but criticals exist), the pipeline halts and the responsible agent is re-invoked with remediation instructions.

Artifact paths are relative to `workspace/`. The orchestrator verifies artifact existence and, where gates define content-based conditions, reads the artifact to evaluate the condition.

## Key Constraints

1. **Never hardcode tools.** All external tool invocations must reference `shared/tools.yaml`. If a tool is not in the registry, add it before using it.
2. **Workspace isolation.** All project artifacts are written under `workspace/`. Agents must not write files outside this directory (except for tracking state).
3. **Orchestrator never writes code.** The orchestrator routes work to specialized agents. It reads files for gate evaluation but never authors source code, tests, or configurations.
4. **Phase ordering is enforced.** No agent may perform work for a phase whose dependencies are not met. The pipeline state machine is the single source of truth.
5. **Artifacts are typed.** Each phase declares its expected artifacts. The orchestrator validates that declared artifacts exist before marking a phase complete.
6. **Graceful degradation.** Optional tools that are unavailable must not block the pipeline. Agents should note the absence and proceed with built-in capabilities.
7. **Idempotent phases.** Re-running a phase with the same inputs should produce equivalent outputs. Agents should overwrite rather than append.
8. **Tracking state is always current.** `pipeline-state.json` and `tasks.json` are updated after every meaningful action. These files are the system of record for pipeline progress.
9. **Prompt files are the authority.** Agent behavior is defined by prompts in `shared/prompts/`. The `agents.yaml` file references these prompts; agents must not deviate from their assigned role.
10. **No secrets in config.** Environment variables use `${VAR}` syntax in YAML. Actual values come from the runtime environment or `.env` files that are never committed.
