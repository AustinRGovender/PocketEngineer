#!/usr/bin/env python3
"""Start the PocketEngineer API server.

Usage:
    python scripts/start-api.py [--host HOST] [--port PORT] [--reload]
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Start the PocketEngineer API server")
    parser.add_argument("--host", default=os.environ.get("PE_API_HOST", "127.0.0.1"),
                        help="Host to bind to (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PE_API_PORT", "8000")),
                        help="Port to bind to (default: 8000)")
    parser.add_argument("--reload", action="store_true", default=True,
                        help="Enable auto-reload (default: True)")
    parser.add_argument("--no-reload", action="store_true",
                        help="Disable auto-reload")
    args = parser.parse_args()

    project_root = Path(__file__).parent.parent
    api_dir = project_root / "api"

    # Install dependencies if needed
    pyproject = api_dir / "pyproject.toml"
    if pyproject.exists():
        print("Installing API dependencies...")
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-e", "."],
            cwd=api_dir,
            capture_output=True,
        )

    # Set environment variables
    os.environ.setdefault("POCKET_ENGINEER_ROOT", str(project_root))
    os.environ.setdefault("WORKSPACE_DIR", str(project_root / "workspace"))

    reload_flag = args.reload and not args.no_reload

    print(f"Starting PocketEngineer API server...")
    print(f"  Host: {args.host}")
    print(f"  Port: {args.port}")
    print(f"  Reload: {reload_flag}")
    print(f"  Docs: http://{args.host}:{args.port}/docs")
    print()

    # Start uvicorn
    cmd = [
        sys.executable, "-m", "uvicorn",
        "pocket_engineer_api.main:app",
        "--host", args.host,
        "--port", str(args.port),
    ]
    if reload_flag:
        cmd.append("--reload")

    try:
        subprocess.run(cmd, cwd=api_dir)
    except KeyboardInterrupt:
        print("\nAPI server stopped.")


if __name__ == "__main__":
    main()
