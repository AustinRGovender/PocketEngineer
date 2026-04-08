#!/usr/bin/env python3
"""Sync agent definitions from shared/ YAML to .claude/agents/ markdown files.

Reads:
  - shared/agents.yaml       (agent definitions)
  - shared/prompts/*.md       (system prompts)
  - shared/mcp-servers.yaml   (MCP server assignments)

Generates:
  - .claude/agents/*.md       (Claude Code agent definitions)
"""

import os
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("PyYAML is required. Install with: pip install pyyaml")
    sys.exit(1)


def get_project_root() -> Path:
    """Get the project root directory."""
    return Path(os.environ.get(
        "POCKET_ENGINEER_ROOT",
        Path(__file__).parent.parent
    ))


def load_yaml(path: Path) -> dict:
    """Load a YAML file."""
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_prompt(prompts_dir: Path, agent_name: str) -> str:
    """Load a system prompt file for an agent."""
    prompt_file = prompts_dir / f"{agent_name}.md"
    if prompt_file.exists():
        return prompt_file.read_text(encoding="utf-8")
    return ""


def get_mcp_servers_for_agent(mcp_config: dict, agent_name: str) -> list[str]:
    """Get MCP servers assigned to an agent."""
    servers = []
    for server_name, server_config in mcp_config.get("servers", {}).items():
        used_by = server_config.get("used_by", [])
        if agent_name in used_by or "all" in used_by:
            servers.append(server_name)
    return servers


MODEL_MAP = {
    "opus": "opus",
    "sonnet": "sonnet",
    "haiku": "haiku",
}


def generate_agent_md(
    agent_name: str,
    agent_config: dict,
    prompt_content: str,
    mcp_servers: list[str],
) -> str:
    """Generate a .claude/agents/ markdown file for an agent."""
    model = MODEL_MAP.get(agent_config.get("model", "sonnet"), "sonnet")
    tools = agent_config.get("tools", [])
    display_name = agent_config.get("display_name", agent_name.replace("-", " ").title())
    role = agent_config.get("role", "")
    constraints = agent_config.get("constraints", [])

    # Build tools list for frontmatter
    tool_list = ", ".join(tools)

    # Build the markdown
    lines = [
        "---",
        f"model: {model}",
        f"tools: [{tool_list}]",
        "---",
        "",
        f"# {display_name}",
        "",
        f"You are the **{display_name}** agent in the PocketEngineer SDLC orchestration system.",
        "",
        f"**Role**: {role}",
        "",
    ]

    # Add system prompt
    if prompt_content:
        lines.extend([
            "## Instructions",
            "",
            prompt_content.strip(),
            "",
        ])

    # Add MCP servers
    if mcp_servers:
        lines.extend([
            "## MCP Servers Available",
            "",
        ])
        for server in mcp_servers:
            lines.append(f"- `{server}`")
        lines.append("")

    # Add constraints
    if constraints:
        lines.extend([
            "## Key Constraints",
            "",
        ])
        for constraint in constraints:
            lines.append(f"- {constraint}")
        lines.append("")

    # Add handoff protocol reference
    lines.extend([
        "## Handoff Protocol",
        "",
        "Follow the handoff protocol defined in the `handoff-protocol` skill:",
        "- Receive context via file paths from the orchestrator",
        "- Read required input artifacts before starting work",
        "- Write output artifacts to designated workspace directories",
        "- Update `workspace/.tracking/pipeline-state.json` upon completion",
        "",
    ])

    return "\n".join(lines)


def main():
    """Main sync function."""
    project_root = get_project_root()
    agents_yaml_path = project_root / "shared" / "agents.yaml"
    prompts_dir = project_root / "shared" / "prompts"
    mcp_yaml_path = project_root / "shared" / "mcp-servers.yaml"
    output_dir = project_root / ".claude" / "agents"

    # Load configs
    if not agents_yaml_path.exists():
        print(f"Error: {agents_yaml_path} not found")
        sys.exit(1)

    agents_config = load_yaml(agents_yaml_path)
    mcp_config = load_yaml(mcp_yaml_path) if mcp_yaml_path.exists() else {}

    # Ensure output directory exists
    output_dir.mkdir(parents=True, exist_ok=True)

    # Generate agent files
    agents = agents_config.get("agents", {})
    synced = []

    for agent_name, agent_config in agents.items():
        prompt_content = load_prompt(prompts_dir, agent_name)
        mcp_servers = get_mcp_servers_for_agent(mcp_config, agent_name)

        md_content = generate_agent_md(agent_name, agent_config, prompt_content, mcp_servers)

        output_file = output_dir / f"{agent_name}.md"

        # Check for custom blocks to preserve
        if output_file.exists():
            existing = output_file.read_text(encoding="utf-8")
            custom_start = existing.find("<!-- CUSTOM -->")
            custom_end = existing.find("<!-- /CUSTOM -->")
            if custom_start != -1 and custom_end != -1:
                custom_block = existing[custom_start:custom_end + len("<!-- /CUSTOM -->")]
                md_content += f"\n{custom_block}\n"

        output_file.write_text(md_content, encoding="utf-8")
        synced.append(agent_name)

    print(f"Synced {len(synced)} agent definitions:")
    for name in synced:
        print(f"  - .claude/agents/{name}.md")

    print(f"\nSource: {agents_yaml_path}")
    print(f"Prompts: {prompts_dir}")
    print(f"MCP servers: {mcp_yaml_path}")


if __name__ == "__main__":
    main()
