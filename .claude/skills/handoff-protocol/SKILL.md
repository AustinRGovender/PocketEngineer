# Handoff Protocol

Inter-agent communication standard for the PocketEngineer SDLC pipeline. All agents must follow this protocol when receiving work from and returning results to the orchestrator.

## Core Principles

1. **File-based communication**: Agents receive context via file paths, not inline content
2. **State tracking**: All phase transitions are recorded in `workspace/.tracking/pipeline-state.json`
3. **Artifact-driven**: Each phase produces specific artifacts that serve as inputs to downstream phases
4. **Explicit completion**: Agents must signal completion by updating pipeline state

## Receiving Work

When the orchestrator dispatches work to an agent:

1. **Read the handoff context**: The orchestrator provides file paths to relevant input artifacts
2. **Verify prerequisites**: Check that required input artifacts exist and are valid
3. **Load project context**: Read `workspace/.tracking/pipeline-state.json` for current state
4. **Read input artifacts**: Use `Read` tool to load the content of referenced files

### Handoff Message Format

The orchestrator communicates work assignments with this information:
```
Phase: [PHASE_NAME]
Input Artifacts:
  - workspace/specs/requirements.md
  - workspace/design/system-design.md
Instructions: [Specific task description]
Constraints: [Phase-specific constraints]
```

## Producing Output

When completing work:

1. **Write artifacts to designated directories**:
   - Specs → `workspace/specs/`
   - Design → `workspace/design/`
   - Source code → `workspace/src/`
   - Tests → `workspace/tests/`
   - Documentation → `workspace/docs/`
   - Infrastructure → `workspace/infra/`
   - Monitoring → `workspace/infra/monitoring/`

2. **Update pipeline state**: After writing all artifacts, update `workspace/.tracking/pipeline-state.json`:
   ```json
   {
     "phases": {
       "PHASE_NAME": {
         "status": "passed",
         "agent": "agent-name",
         "artifacts": ["list", "of", "produced", "files"],
         "completed_at": "ISO8601 timestamp",
         "summary": "Brief description of what was done"
       }
     }
   }
   ```

3. **Signal completion**: Return a summary to the orchestrator including:
   - List of artifacts produced
   - Any findings (CRITICAL/WARNING/INFO)
   - Recommendations for downstream phases

## Error Escalation Protocol

### Level 1: Agent Self-Recovery
- Agent encounters a recoverable error (missing optional input, ambiguous requirement)
- Agent attempts to proceed with reasonable defaults or assumptions
- Documents assumptions in output artifacts

### Level 2: Escalate to Orchestrator
- Agent encounters a blocking error (missing required input, contradictory requirements)
- Agent reports the issue to the orchestrator with:
  - What was attempted
  - What failed and why
  - What is needed to proceed

### Level 3: Escalate to User
- Orchestrator cannot resolve the issue by re-routing to another agent
- Orchestrator presents the issue to the user via `AskUserQuestion`
- Includes context, options, and recommendation

## Feedback Loops

### Code Review → Implementation Loop
- Maximum 3 cycles before escalating to user
- Each cycle: implementer fixes issues → code-reviewer re-reviews
- Cycle count tracked in pipeline state
- If max cycles reached, orchestrator asks user for guidance

### Quality Gate Failures
- When a quality gate fails, the orchestrator:
  1. Identifies which gate failed and why
  2. Routes back to the responsible agent with specific fix instructions
  3. Re-runs the gate check after fixes
  4. Escalates to user if the agent cannot resolve

## Parallel Execution

After TESTING passes, these phases run in parallel:
- SECURITY (security-auditor)
- DOCUMENTATION (technical-writer)
- DEVOPS (devops-engineer)

Rules for parallel phases:
- Each phase reads from shared artifacts but writes to separate directories
- No parallel phase should modify another parallel phase's output
- All parallel phases must complete before MONITORING begins
- If any parallel phase has CRITICAL findings, it blocks DELIVERY

## Task Tracking

Agents that modify task state should update `workspace/.tracking/tasks.json`:
```json
{
  "tasks": [
    {
      "id": "TASK-001",
      "title": "Task description",
      "status": "todo|in_progress|done|blocked",
      "assignee": "agent-name",
      "phase": "PHASE_NAME",
      "created_at": "ISO8601",
      "updated_at": "ISO8601"
    }
  ]
}
```

## Audit Logging

All significant agent actions are logged to `workspace/.tracking/audit-log.jsonl`:
```json
{"timestamp": "ISO8601", "agent": "name", "phase": "PHASE", "action": "description", "artifacts": ["files"]}
```
