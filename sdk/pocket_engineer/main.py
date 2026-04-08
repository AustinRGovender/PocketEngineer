"""CLI entry point for PocketEngineer.

Provides the ``pocket-engineer`` command with sub-commands for running the
full pipeline, querying status, invoking individual agents, and inspecting
the loaded configuration.
"""

from __future__ import annotations

import asyncio
import json
import logging
import sys
from pathlib import Path

import anyio
import click
from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.tree import Tree

from . import __version__
from .config import load_config, reload_config

console = Console()


def _setup_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(message)s",
        handlers=[RichHandler(console=console, rich_tracebacks=True, show_path=False)],
    )


# ---------------------------------------------------------------------------
# CLI group
# ---------------------------------------------------------------------------

@click.group()
@click.version_option(__version__, prog_name="pocket-engineer")
@click.option("-v", "--verbose", is_flag=True, help="Enable debug logging.")
@click.option("--root", type=click.Path(exists=True), default=None, help="Project root override.")
@click.pass_context
def cli(ctx: click.Context, verbose: bool, root: str | None) -> None:
    """PocketEngineer -- Multi-agent SDLC orchestration powered by Claude."""
    _setup_logging(verbose)
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose
    ctx.obj["root"] = Path(root) if root else None


# ---------------------------------------------------------------------------
# run
# ---------------------------------------------------------------------------

@cli.command()
@click.argument("request")
@click.pass_context
def run(ctx: click.Context, request: str) -> None:
    """Run the full SDLC pipeline for REQUEST."""
    from .orchestrator import Orchestrator

    root = ctx.obj.get("root")
    config = load_config(root)

    console.print(
        Panel(
            f"[bold cyan]PocketEngineer v{__version__}[/]\n"
            f"Project root: {config.root}\n"
            f"Agents loaded: {len(config.agents)}",
            title="Pipeline Start",
        )
    )
    console.print(f"\n[bold]Request:[/] {request}\n")

    orchestrator = Orchestrator(config)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Running pipeline...", total=None)

        try:
            summary = anyio.from_thread.run(orchestrator.run_pipeline, request)
        except Exception:
            # anyio.from_thread only works inside an anyio context; fall back
            # to plain asyncio.
            summary = asyncio.run(orchestrator.run_pipeline(request))

        progress.update(task, description="Pipeline complete.")

    _render_summary(summary)


# ---------------------------------------------------------------------------
# status
# ---------------------------------------------------------------------------

@cli.command()
@click.pass_context
def status(ctx: click.Context) -> None:
    """Show the current pipeline state."""
    root = ctx.obj.get("root")
    config = load_config(root)
    state_path = config.tracking_dir / "pipeline-state.json"

    if not state_path.exists():
        console.print("[yellow]No pipeline state found.[/] Run `pocket-engineer run` first.")
        return

    state = json.loads(state_path.read_text(encoding="utf-8"))

    table = Table(title="Pipeline State", show_lines=True)
    table.add_column("Field", style="bold")
    table.add_column("Value")

    table.add_row("Current Phase", state.get("currentPhase", "N/A"))
    table.add_row("Completed Phases", ", ".join(state.get("completedPhases", [])) or "none")
    table.add_row("Review Cycles", str(state.get("cycleCount", 0)))
    table.add_row("Blockers", str(len(state.get("blockers", []))))
    table.add_row("Started At", state.get("startedAt", "N/A"))
    table.add_row("Updated At", state.get("updatedAt", "N/A"))

    console.print(table)

    # Task summary
    tasks_path = config.tracking_dir / "tasks.json"
    if tasks_path.exists():
        tasks = json.loads(tasks_path.read_text(encoding="utf-8")).get("tasks", [])
        if tasks:
            task_table = Table(title="Tasks")
            task_table.add_column("ID")
            task_table.add_column("Title")
            task_table.add_column("Status")
            task_table.add_column("Assignee")
            task_table.add_column("Priority")
            for t in tasks:
                task_table.add_row(
                    t.get("id", ""),
                    t.get("title", ""),
                    t.get("status", ""),
                    t.get("assignee", ""),
                    t.get("priority", ""),
                )
            console.print(task_table)


# ---------------------------------------------------------------------------
# agent
# ---------------------------------------------------------------------------

@cli.command()
@click.argument("name")
@click.argument("prompt")
@click.pass_context
def agent(ctx: click.Context, name: str, prompt: str) -> None:
    """Invoke a single agent by NAME with PROMPT."""
    from .agents import AgentLoader

    root = ctx.obj.get("root")
    config = load_config(root)
    loader = AgentLoader(config)

    try:
        ag = loader.get(name)
    except KeyError:
        console.print(f"[red]Agent {name!r} not found.[/]")
        console.print(f"Available agents: {', '.join(config.agents.keys())}")
        sys.exit(1)

    console.print(f"[bold]Invoking agent:[/] {name}")
    console.print(f"[bold]Prompt:[/] {prompt}\n")

    import claude_agent_sdk as sdk

    async def _run() -> str:
        if hasattr(sdk, "Runner"):
            runner = sdk.Runner()
            result = await runner.run(agent=ag, input=prompt)
            if hasattr(result, "final_output"):
                return str(result.final_output)
            return str(result)
        if hasattr(ag, "run"):
            return str(await ag.run(prompt))
        raise RuntimeError("No supported run interface in claude_agent_sdk")

    try:
        output = asyncio.run(_run())
    except Exception as exc:
        console.print(f"[red]Agent invocation failed:[/] {exc}")
        sys.exit(1)

    console.print(Panel(output, title=f"Agent: {name}"))


# ---------------------------------------------------------------------------
# config
# ---------------------------------------------------------------------------

@cli.command("config")
@click.pass_context
def show_config(ctx: click.Context) -> None:
    """Show the loaded project configuration."""
    root = ctx.obj.get("root")
    config = reload_config(root)

    tree = Tree(f"[bold]PocketEngineer Config[/] ({config.root})")

    # Agents
    agents_branch = tree.add("[cyan]Agents[/]")
    for name, ac in config.agents.items():
        node = agents_branch.add(f"[bold]{name}[/] ({ac.model})")
        node.add(f"Role: {ac.role[:80]}...")
        node.add(f"Phases: {', '.join(ac.phases)}")
        node.add(f"Tools: {', '.join(ac.tools)}")

    # Quality gates
    gates_branch = tree.add("[cyan]Quality Gates[/]")
    if config.quality_gates:
        for phase, gc in config.quality_gates.items():
            node = gates_branch.add(f"[bold]{phase}[/]")
            for art in gc.required_artifacts:
                node.add(f"Artifact: {art}")
    else:
        gates_branch.add("[dim]Using built-in defaults[/]")

    # Tools
    tools_branch = tree.add("[cyan]Tools[/]")
    if config.tools:
        for name, tc in config.tools.items():
            tools_branch.add(f"[bold]{name}[/]: {tc.command or '(python)'}")
    else:
        tools_branch.add("[dim]No external tools configured[/]")

    # MCP servers
    mcp_branch = tree.add("[cyan]MCP Servers[/]")
    if config.mcp_servers:
        for name, mc in config.mcp_servers.items():
            node = mcp_branch.add(f"[bold]{name}[/]: {mc.command}")
            if mc.used_by:
                node.add(f"Used by: {', '.join(mc.used_by)}")
    else:
        mcp_branch.add("[dim]No MCP servers configured[/]")

    console.print(tree)


# ---------------------------------------------------------------------------
# Summary renderer
# ---------------------------------------------------------------------------

def _render_summary(summary: dict) -> None:
    """Render the pipeline execution summary to the console."""
    completed = summary.get("completed", False)
    blocked_at = summary.get("blocked_at")

    if completed:
        console.print("\n[bold green]Pipeline completed successfully.[/]\n")
    else:
        console.print(f"\n[bold red]Pipeline blocked at {blocked_at}.[/]\n")

    phases = summary.get("phases", {})
    table = Table(title="Phase Results")
    table.add_column("Phase", style="bold")
    table.add_column("Status")
    table.add_column("Passed")
    table.add_column("Findings")

    for name, info in phases.items():
        status_style = {
            "completed": "green",
            "failed": "red",
            "blocked": "yellow",
        }.get(info["status"], "white")

        table.add_row(
            name,
            f"[{status_style}]{info['status']}[/]",
            "yes" if info["passed"] else "[red]no[/]",
            str(info.get("findings_count", 0)),
        )

    console.print(table)

    escalations = summary.get("escalations", [])
    if escalations:
        console.print("\n[bold yellow]Escalations:[/]")
        for esc in escalations:
            console.print(f"  - {esc}")


# ---------------------------------------------------------------------------
# Direct script invocation
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    cli()
