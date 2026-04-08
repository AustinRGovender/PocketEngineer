# Tool Registry

How to discover and use pluggable tools and MCP servers in PocketEngineer.

## Overview

PocketEngineer uses a pluggable tool architecture. Tools and MCP servers are configured in YAML registries, not hardcoded in agent definitions. This allows adding new capabilities without code changes.

## Discovering Available Tools

### External Tools

Read `shared/tools.yaml` to discover registered external tools:

```yaml
tools:
  tool_name:
    command: "command to run"
    description: "What the tool does"
    used_by: [agent1, agent2]
    optional: true|false
```

Each tool entry specifies:
- **command**: The shell command to invoke the tool
- **description**: What the tool does
- **used_by**: Which agents can use this tool
- **optional**: If true, the tool is not required and agents should gracefully handle its absence

### MCP Servers

Read `shared/mcp-servers.yaml` to discover registered MCP servers:

```yaml
servers:
  server_name:
    command: "server command"
    args: ["arg1", "arg2"]
    env: { VAR_NAME: "${ENV_VAR}" }
    used_by: [agent1, agent2]
    optional: true|false
```

## Checking Tool Availability

Before using an optional tool, verify it's available:

1. **Check if the tool command exists**: Run `which <command>` or `where <command>` (Windows)
2. **Check environment variables**: For MCP servers that need env vars (e.g., `GITHUB_TOKEN`), verify they're set
3. **Graceful fallback**: If an optional tool is unavailable, log a warning and continue without it

## Using Tools

### For V1 (Claude Code) Agents
- External tools are invoked via the `Bash` tool
- MCP server tools are available as `mcp__<server>__<tool>` when the server is configured
- Check `shared/tools.yaml` for the correct command syntax

### For V2 (Agent SDK) Agents
- Tools are registered programmatically via `sdk/pocket_engineer/tools/registry.py`
- MCP servers are loaded via `sdk/pocket_engineer/mcp_servers/registry.py`
- The registry reads from the same YAML files

## Adding New Tools

### Adding an External Tool

1. Add entry to `shared/tools.yaml`:
   ```yaml
   tools:
     new_tool:
       command: "new-tool-command"
       description: "What it does"
       used_by: [agent1, agent2]
       optional: true
   ```

2. For V1: Run `python scripts/sync-agents.py` to update agent definitions
3. For V2: The SDK's registry.py loads tools at runtime — no code changes needed

### Adding an MCP Server

1. Add entry to `shared/mcp-servers.yaml`:
   ```yaml
   servers:
     new_server:
       command: "npx"
       args: ["-y", "@scope/server-package"]
       env: { API_KEY: "${NEW_SERVER_API_KEY}" }
       used_by: [agent1, agent2]
       optional: true
   ```

2. For V1: Run `python scripts/sync-agents.py` — agents will pick up the new MCP server
3. For V2: `mcp_servers/registry.py` loads it at runtime automatically

## Tool Categories

| Category | Tools | Used By |
|----------|-------|---------|
| Linting | eslint, ruff, mypy | code-reviewer, implementer |
| Testing | pytest, jest | test-engineer |
| Security | bandit, trivy, npm-audit | security-auditor |
| Formatting | prettier | implementer |
| Infrastructure | docker, hadolint | devops-engineer |
| VCS | github (MCP) | devops-engineer, code-reviewer, project-manager |
| Database | postgres (MCP) | architect, implementer, sre-engineer |

## Best Practices

- Always check `optional` flag before assuming a tool is available
- Use the `used_by` field to determine which tools your agent should use
- Never hardcode tool commands in agent prompts — always reference the registry
- Log tool usage to the audit log for traceability
