#!/usr/bin/env python3
"""Pre-write check hook for PocketEngineer.

Validates that file writes during pipeline execution stay within allowed directories.
Exit code 0 = allow, non-zero = block.
"""

import json
import os
import sys
from pathlib import Path

# Allowed write directories during pipeline execution
ALLOWED_DIRS = [
    "workspace/specs",
    "workspace/design",
    "workspace/src",
    "workspace/tests",
    "workspace/docs",
    "workspace/infra",
    "workspace/.tracking",
]

# Protected directories that agents should never write to during pipeline
PROTECTED_DIRS = [
    ".claude",
    "shared",
    "sdk",
    "api",
    "ui",
    "scripts",
]


def get_project_root() -> Path:
    """Get the project root directory."""
    return Path(os.environ.get("POCKET_ENGINEER_ROOT", Path(__file__).parent.parent.parent))


def is_path_allowed(file_path: str, project_root: Path) -> tuple[bool, str]:
    """Check if a file path is allowed for writing.

    Returns (allowed, reason) tuple.
    """
    try:
        target = Path(file_path).resolve()
        root = project_root.resolve()

        # Must be within the project
        try:
            rel_path = target.relative_to(root)
        except ValueError:
            return False, f"Path is outside project root: {file_path}"

        rel_str = str(rel_path).replace("\\", "/")

        # Check if in a protected directory
        for protected in PROTECTED_DIRS:
            if rel_str.startswith(protected + "/") or rel_str == protected:
                return False, f"Path is in protected directory '{protected}': {file_path}"

        # Check if in an allowed directory
        for allowed in ALLOWED_DIRS:
            if rel_str.startswith(allowed + "/") or rel_str == allowed:
                return True, f"Path is in allowed directory '{allowed}'"

        # Files directly in workspace/ are allowed
        if rel_str.startswith("workspace/"):
            return True, "Path is within workspace"

        return False, f"Path is not in any allowed directory: {file_path}"

    except Exception as e:
        return False, f"Error checking path: {e}"


def main():
    """Main entry point. Reads tool input from stdin."""
    project_root = get_project_root()

    try:
        # Read hook input from stdin
        input_data = json.load(sys.stdin)
        tool_input = input_data.get("tool_input", {})
        file_path = tool_input.get("file_path", "")

        if not file_path:
            # No file path in input, allow by default
            print(json.dumps({"continue": True}))
            sys.exit(0)

        allowed, reason = is_path_allowed(file_path, project_root)

        if allowed:
            print(json.dumps({"continue": True}))
            sys.exit(0)
        else:
            print(json.dumps({
                "continue": False,
                "stopReason": f"Write blocked: {reason}",
                "decision": "block",
                "reason": reason,
            }))
            sys.exit(1)

    except json.JSONDecodeError:
        # If stdin isn't JSON, check command line args
        if len(sys.argv) > 1:
            file_path = sys.argv[1]
            allowed, reason = is_path_allowed(file_path, project_root)
            if allowed:
                sys.exit(0)
            else:
                print(f"Write blocked: {reason}", file=sys.stderr)
                sys.exit(1)
        else:
            # No input, allow by default
            sys.exit(0)


if __name__ == "__main__":
    main()
