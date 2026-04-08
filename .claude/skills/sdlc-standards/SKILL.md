# SDLC Standards

Quality conventions, phase definitions, and coding standards for the PocketEngineer SDLC pipeline.

## Phase Definitions

### INTAKE
- **Entry**: User submits a request to the orchestrator
- **Exit**: Request parsed, pipeline initialized, `pipeline-state.json` updated
- **Agent**: orchestrator

### REQUIREMENTS
- **Entry**: INTAKE complete
- **Exit**: `workspace/specs/requirements.md` and `workspace/specs/user-stories.md` exist and are non-empty
- **Agent**: requirements-analyst
- **Standards**: User stories must follow "As a [role], I want [feature], so that [benefit]" format. Each story must have acceptance criteria.

### ARCHITECTURE
- **Entry**: REQUIREMENTS gate passed
- **Exit**: `workspace/design/system-design.md` and `workspace/design/api-contracts.md` exist
- **Agent**: architect
- **Standards**: Design docs must reference requirements. API contracts must specify endpoints, methods, request/response schemas.

### IMPLEMENTATION
- **Entry**: ARCHITECTURE gate passed
- **Exit**: Source files exist in `workspace/src/` and are syntactically valid
- **Agent**: implementer
- **Standards**: Must read existing code before writing. Follow language-specific conventions below.

### CODE_REVIEW
- **Entry**: IMPLEMENTATION complete
- **Exit**: `workspace/specs/code-review-report.md` exists with no CRITICAL findings
- **Agent**: code-reviewer (read-only)
- **Standards**: Findings categorized as CRITICAL, WARNING, or INFO. CRITICAL blocks pipeline.

### TESTING
- **Entry**: CODE_REVIEW gate passed (no CRITICAL findings)
- **Exit**: Test files in `workspace/tests/`, coverage report generated
- **Agent**: test-engineer
- **Standards**: Target >80% code coverage. Must cover happy paths, edge cases, and error paths.

### SECURITY
- **Entry**: TESTING gate passed
- **Exit**: `workspace/specs/security-report.md` exists with no CRITICAL findings
- **Agent**: security-auditor (read-only)
- **Standards**: OWASP Top 10 checklist, dependency audit, secrets scan. CRITICAL blocks deployment.

### DOCUMENTATION
- **Entry**: TESTING gate passed
- **Exit**: `workspace/docs/README.md` exists
- **Agent**: technical-writer
- **Standards**: Must include installation, usage, API reference. Must read actual code for accuracy.

### DEVOPS
- **Entry**: TESTING gate passed
- **Exit**: Deployment config exists in `workspace/infra/`
- **Agent**: devops-engineer
- **Standards**: Never hardcode secrets. Use multi-stage Docker builds. Include health checks.

### MONITORING
- **Entry**: SECURITY, DOCUMENTATION, and DEVOPS all complete
- **Exit**: Monitoring config in `workspace/infra/monitoring/`
- **Agent**: sre-engineer
- **Standards**: Structured logging, health endpoints, metrics collection, alerting rules.

### DELIVERY
- **Entry**: MONITORING gate passed, all prior gates passed
- **Exit**: Final status report, all artifacts verified
- **Agent**: orchestrator + project-manager

## Coding Standards

### General
- Use descriptive variable and function names
- Keep functions focused — single responsibility
- Handle errors explicitly, never silently swallow exceptions
- No hardcoded secrets, API keys, or credentials
- Use environment variables for configuration

### Python
- Follow PEP 8 style guidelines
- Use type hints for function signatures
- Use docstrings for public functions and classes
- Prefer f-strings for string formatting
- Use `pathlib.Path` for file operations

### TypeScript/JavaScript
- Use TypeScript strict mode
- Prefer `const` over `let`, never use `var`
- Use async/await over raw promises
- Export types and interfaces explicitly
- Use meaningful component names in React

### File Organization
- Source code: `workspace/src/`
- Tests: `workspace/tests/`
- Documentation: `workspace/docs/`
- Infrastructure: `workspace/infra/`
- Specifications: `workspace/specs/`
- Design documents: `workspace/design/`
- State tracking: `workspace/.tracking/`

## Quality Metrics

| Metric | Threshold | Measured By |
|--------|-----------|-------------|
| Code Coverage | >80% | test-engineer |
| Critical Findings | 0 | code-reviewer, security-auditor |
| Documentation Coverage | All public APIs | technical-writer |
| Security Issues | 0 CRITICAL, 0 HIGH | security-auditor |

## Error Categorization

- **CRITICAL**: Blocks pipeline progression. Must be fixed before advancing. Examples: security vulnerabilities, compilation errors, failing tests, data loss risks.
- **WARNING**: Should be addressed but does not block. Examples: code style issues, minor performance concerns, missing edge case tests.
- **INFO**: Informational notes for improvement. Examples: refactoring suggestions, documentation improvements, optional optimizations.

## Artifact Naming Conventions

- Requirements: `workspace/specs/requirements.md`, `workspace/specs/user-stories.md`
- Design: `workspace/design/system-design.md`, `workspace/design/api-contracts.md`
- Reviews: `workspace/specs/code-review-report.md`, `workspace/specs/security-report.md`
- Documentation: `workspace/docs/README.md`, `workspace/docs/API.md`
- Infrastructure: `workspace/infra/Dockerfile`, `workspace/infra/docker-compose.yml`
- Monitoring: `workspace/infra/monitoring/logging.yml`, `workspace/infra/monitoring/alerts.yml`
