"""Artifact browsing router -- workspace file explorer for the UI."""

from __future__ import annotations

from pathlib import PurePosixPath

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse

from pocket_engineer_api.auth import require_api_key
from pocket_engineer_api.models import Artifact

# Maximum artifact file size (5 MB)
_MAX_ARTIFACT_SIZE = 5 * 1024 * 1024
from pocket_engineer_api.services.backend_interface import BackendInterface

router = APIRouter(prefix="/api/artifacts", tags=["artifacts"], dependencies=[Depends(require_api_key)])


def _get_backend() -> BackendInterface:
    raise RuntimeError("Backend not initialised")


def _validate_artifact_path(path: str) -> None:
    """Reject path traversal attempts and absolute paths."""
    if not path:
        return
    # Reject absolute paths
    if path.startswith("/") or path.startswith("\\") or (len(path) >= 2 and path[1] == ":"):
        raise HTTPException(status_code=400, detail="Absolute paths are not allowed")
    # Reject .. components
    parts = PurePosixPath(path).parts
    if ".." in parts:
        raise HTTPException(status_code=400, detail="Path traversal ('..') is not allowed")


@router.get(
    "",
    response_model=list[Artifact],
    summary="Browse the workspace artifact tree",
)
async def list_artifacts(
    path: str = Query("", description="Subdirectory to list (empty = workspace root)"),
    type: str | None = Query(None, description="Filter by file extension, e.g. '.py'"),
    phase: str | None = Query(None, description="Filter by originating phase (not yet implemented)"),
    backend: BackendInterface = Depends(_get_backend),
) -> list[Artifact]:
    _validate_artifact_path(path)
    artifacts = await backend.get_artifacts(path)
    if type:
        # Simple extension filter
        ext = type if type.startswith(".") else f".{type}"
        artifacts = [a for a in artifacts if a.is_dir or a.name.endswith(ext)]
    return artifacts


@router.get(
    "/{path:path}",
    summary="Read a specific artifact's content",
    response_class=PlainTextResponse,
)
async def get_artifact_content(
    path: str,
    backend: BackendInterface = Depends(_get_backend),
) -> PlainTextResponse:
    _validate_artifact_path(path)
    try:
        content = await backend.get_artifact_content(path)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Artifact not found: {path}")
    except IsADirectoryError:
        raise HTTPException(status_code=400, detail=f"Path is a directory: {path}")
    except PermissionError:
        raise HTTPException(status_code=403, detail="Path escapes workspace boundary")

    # Enforce file size limit
    if len(content.encode("utf-8", errors="replace")) > _MAX_ARTIFACT_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"Artifact exceeds maximum size of {_MAX_ARTIFACT_SIZE // (1024 * 1024)} MB",
        )

    # Provide a content-type hint for syntax highlighting
    from pocket_engineer_api.services.backend_v1 import _lang_hint

    lang = _lang_hint(path)
    headers = {}
    if lang:
        headers["X-Language-Hint"] = lang
    return PlainTextResponse(content=content, headers=headers)
