#!/usr/bin/env python3
"""Audit log hook for PocketEngineer.

Logs all agent tool use to workspace/.tracking/audit-log.jsonl.
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


def get_audit_log_path() -> Path:
    """Get the path to the audit log file."""
    project_root = Path(os.environ.get(
        "POCKET_ENGINEER_ROOT",
        Path(__file__).parent.parent.parent
    ))
    return project_root / "workspace" / ".tracking" / "audit-log.jsonl"


def create_log_entry(input_data: dict) -> dict:
    """Create a structured log entry from hook input."""
    tool_name = input_data.get("tool_name", "unknown")
    tool_input = input_data.get("tool_input", {})
    tool_response = input_data.get("tool_response", {})
    session_id = input_data.get("session_id", "unknown")

    # Extract relevant details based on tool type
    file_path = None
    action = tool_name

    if tool_name in ("Write", "Edit", "Read"):
        file_path = tool_input.get("file_path", "")
        if tool_name == "Write":
            action = f"Write file: {file_path}"
        elif tool_name == "Edit":
            action = f"Edit file: {file_path}"
        elif tool_name == "Read":
            action = f"Read file: {file_path}"
    elif tool_name == "Bash":
        command = tool_input.get("command", "")
        action = f"Bash: {command[:100]}"
    elif tool_name == "Glob":
        pattern = tool_input.get("pattern", "")
        action = f"Glob: {pattern}"
    elif tool_name == "Grep":
        pattern = tool_input.get("pattern", "")
        action = f"Grep: {pattern}"
    elif tool_name == "Agent":
        description = tool_input.get("description", "")
        action = f"Agent: {description}"

    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "session_id": session_id,
        "tool": tool_name,
        "action": action,
    }

    if file_path:
        entry["file"] = file_path

    # Include success/failure from response if available
    if tool_response:
        if isinstance(tool_response, dict):
            entry["success"] = tool_response.get("success", True)

    return entry


def main():
    """Main entry point. Reads tool input from stdin and appends to audit log."""
    audit_log_path = get_audit_log_path()

    try:
        # Ensure the directory exists
        audit_log_path.parent.mkdir(parents=True, exist_ok=True)

        # Read hook input from stdin
        input_data = json.load(sys.stdin)

        # Create log entry
        entry = create_log_entry(input_data)

        # Append to audit log
        with open(audit_log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")

        # Output success (don't block the tool execution)
        print(json.dumps({"continue": True, "suppressOutput": True}))

    except json.JSONDecodeError:
        # No valid JSON input, skip logging
        pass
    except Exception as e:
        # Never block tool execution due to logging failure
        print(json.dumps({
            "continue": True,
            "suppressOutput": True,
            "systemMessage": f"Audit log warning: {e}",
        }))


if __name__ == "__main__":
    main()
