"""Configuration management router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from pocket_engineer_api.auth import require_admin_key, require_api_key
from pocket_engineer_api.rate_limit import has_slowapi, limiter

from pocket_engineer_api.models import (
    BackendVersion,
    McpServerConfig,
    QualityGateConfig,
    SystemConfig,
    ToolConfig,
)
from pocket_engineer_api.services.backend_interface import BackendInterface

router = APIRouter(prefix="/api/config", tags=["config"], dependencies=[Depends(require_api_key)])


def _get_backend() -> BackendInterface:
    raise RuntimeError("Backend not initialised")


# A module-level reference so the backend-switch endpoint can swap it.
# This is set from main.py at startup.
_backend_switcher: _BackendSwitcher | None = None


class _BackendSwitcher:
    """Tiny helper used by the /config/backend endpoint to hot-swap backends."""

    def __init__(self, set_backend_fn):  # noqa: ANN001
        self.set_backend = set_backend_fn


def register_backend_switcher(switcher: _BackendSwitcher) -> None:
    global _backend_switcher
    _backend_switcher = switcher


# ------------------------------------------------------------------
# Tools
# ------------------------------------------------------------------

@router.get("/tools", response_model=list[ToolConfig], summary="List registered tools")
async def list_tools(
    backend: BackendInterface = Depends(_get_backend),
) -> list[ToolConfig]:
    cfg = await backend.get_config()
    return cfg.tools


if has_slowapi:
    @router.put("/tools", response_model=list[ToolConfig], summary="Update tool registry",
                dependencies=[Depends(require_admin_key)])
    @limiter.limit("10/minute")
    async def update_tools(
        request: Request,
        tools: list[ToolConfig],
        backend: BackendInterface = Depends(_get_backend),
    ) -> list[ToolConfig]:
        cfg = await backend.get_config()
        cfg.tools = tools
        await backend.update_config(cfg)
        return tools
else:
    @router.put("/tools", response_model=list[ToolConfig], summary="Update tool registry",
                dependencies=[Depends(require_admin_key)])
    async def update_tools(
        tools: list[ToolConfig],
        backend: BackendInterface = Depends(_get_backend),
    ) -> list[ToolConfig]:
        cfg = await backend.get_config()
        cfg.tools = tools
        await backend.update_config(cfg)
        return tools


# ------------------------------------------------------------------
# MCP servers
# ------------------------------------------------------------------

@router.get(
    "/mcp-servers",
    response_model=list[McpServerConfig],
    summary="List MCP servers",
)
async def list_mcp_servers(
    backend: BackendInterface = Depends(_get_backend),
) -> list[McpServerConfig]:
    cfg = await backend.get_config()
    return cfg.mcp_servers


if has_slowapi:
    @router.put(
        "/mcp-servers",
        response_model=list[McpServerConfig],
        summary="Update MCP server registry",
        dependencies=[Depends(require_admin_key)],
    )
    @limiter.limit("10/minute")
    async def update_mcp_servers(
        request: Request,
        servers: list[McpServerConfig],
        backend: BackendInterface = Depends(_get_backend),
    ) -> list[McpServerConfig]:
        cfg = await backend.get_config()
        cfg.mcp_servers = servers
        await backend.update_config(cfg)
        return servers
else:
    @router.put(
        "/mcp-servers",
        response_model=list[McpServerConfig],
        summary="Update MCP server registry",
        dependencies=[Depends(require_admin_key)],
    )
    async def update_mcp_servers(
        servers: list[McpServerConfig],
        backend: BackendInterface = Depends(_get_backend),
    ) -> list[McpServerConfig]:
        cfg = await backend.get_config()
        cfg.mcp_servers = servers
        await backend.update_config(cfg)
        return servers


# ------------------------------------------------------------------
# Quality gates
# ------------------------------------------------------------------

@router.get(
    "/quality-gates",
    response_model=dict[str, QualityGateConfig],
    summary="List quality gates",
)
async def list_quality_gates(
    backend: BackendInterface = Depends(_get_backend),
) -> dict[str, QualityGateConfig]:
    cfg = await backend.get_config()
    return cfg.quality_gates


if has_slowapi:
    @router.put(
        "/quality-gates",
        response_model=dict[str, QualityGateConfig],
        summary="Update quality gates",
        dependencies=[Depends(require_admin_key)],
    )
    @limiter.limit("10/minute")
    async def update_quality_gates(
        request: Request,
        gates: dict[str, QualityGateConfig],
        backend: BackendInterface = Depends(_get_backend),
    ) -> dict[str, QualityGateConfig]:
        cfg = await backend.get_config()
        cfg.quality_gates = gates
        await backend.update_config(cfg)
        return gates
else:
    @router.put(
        "/quality-gates",
        response_model=dict[str, QualityGateConfig],
        summary="Update quality gates",
        dependencies=[Depends(require_admin_key)],
    )
    async def update_quality_gates(
        gates: dict[str, QualityGateConfig],
        backend: BackendInterface = Depends(_get_backend),
    ) -> dict[str, QualityGateConfig]:
        cfg = await backend.get_config()
        cfg.quality_gates = gates
        await backend.update_config(cfg)
        return gates


# ------------------------------------------------------------------
# Backend switching
# ------------------------------------------------------------------

@router.get("/backend", summary="Get current backend version")
async def get_backend_version(
    backend: BackendInterface = Depends(_get_backend),
) -> dict[str, str]:
    cfg = await backend.get_config()
    return {"backend": cfg.backend.value}


@router.put("/backend", summary="Switch backend version",
            dependencies=[Depends(require_admin_key)])
async def set_backend_version(
    body: dict[str, str],
) -> dict[str, str]:
    version_str = body.get("backend", "")
    try:
        version = BackendVersion(version_str)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid backend version: {version_str!r}.  Use 'v1' or 'v2'.",
        )

    if _backend_switcher is None:
        raise HTTPException(status_code=503, detail="Backend switcher not initialised")

    _backend_switcher.set_backend(version)
    return {"backend": version.value}
