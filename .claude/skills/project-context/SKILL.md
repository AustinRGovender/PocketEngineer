# Project Context

Dynamic workspace state loader for PocketEngineer agents. Use this skill to understand the current state of the project before starting work.

## Loading Current State

### Step 1: Read Pipeline State

Read `workspace/.tracking/pipeline-state.json` to understand:
- Current pipeline phase
- Which phases have completed
- Which phases are blocked or failed
- Overall pipeline status

```
Read workspace/.tracking/pipeline-state.json
```

### Step 2: Read Active Tasks

Read `workspace/.tracking/tasks.json` to understand:
- What tasks exist and their status
- Which agents are assigned to what
- Any blocked tasks that need attention

```
Read workspace/.tracking/tasks.json
```

### Step 3: Scan Workspace Artifacts

Use Glob to discover what artifacts already exist:

```
Glob workspace/specs/**/*.md        → Requirements and review documents
Glob workspace/design/**/*.md       → Architecture and design documents
Glob workspace/src/**/*             → Source code files
Glob workspace/tests/**/*           → Test files
Glob workspace/docs/**/*            → Documentation files
Glob workspace/infra/**/*           → Infrastructure configs
Glob workspace/infra/monitoring/**/* → Monitoring configs
```

### Step 4: Check Recent Activity

Read the tail of the audit log for recent agent activity:
```
Read workspace/.tracking/audit-log.jsonl
```

## Providing Context Summary

After loading state, summarize the following for the requesting agent:

1. **Pipeline Status**: Current phase, completed phases, any blockers
2. **Available Artifacts**: What files exist in the workspace, organized by phase
3. **Active Tasks**: Open tasks, their assignees, and status
4. **Recent Activity**: Last 5-10 agent actions from the audit log
5. **Dependencies**: What the current phase needs from prior phases

## Context for Each Phase

### For REQUIREMENTS phase
- Check if any existing specs exist (iterating on prior work)
- Look for any user-provided input files

### For ARCHITECTURE phase
- Read `workspace/specs/requirements.md` for requirements
- Read `workspace/specs/user-stories.md` for user stories
- Check for any existing design documents

### For IMPLEMENTATION phase
- Read `workspace/design/system-design.md` for architecture
- Read `workspace/design/api-contracts.md` for API specs
- Check `workspace/src/` for any existing source code
- Review code-review feedback if in a review cycle

### For CODE_REVIEW phase
- Glob `workspace/src/**/*` for all source files
- Read requirements and design docs for correctness verification
- Check for previous review reports

### For TESTING phase
- Glob `workspace/src/**/*` for code to test
- Read `workspace/specs/code-review-report.md` for known issues
- Check `workspace/tests/` for any existing tests

### For SECURITY phase
- Glob all source code, configs, and infrastructure files
- Check for dependency manifests (package.json, requirements.txt, etc.)
- Look for any `.env` files or hardcoded values

### For DOCUMENTATION phase
- Read all source code for API documentation
- Read design docs for architecture documentation
- Check for existing README or docs

### For DEVOPS phase
- Read source code to understand runtime requirements
- Check for existing Dockerfile or CI configs
- Read requirements for deployment constraints

### For MONITORING phase
- Read source code for instrumentation points
- Read infrastructure configs for deployment context
- Check for existing logging or metrics setup
