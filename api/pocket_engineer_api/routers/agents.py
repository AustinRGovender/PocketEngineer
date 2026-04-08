"""Agent information and invocation router."""

from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, Request

from pocket_engineer_api.auth import require_api_key
from pocket_engineer_api.rate_limit import has_slowapi, limiter

_AGENT_NAME_RE = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")

from pocket_engineer_api.models import (
    AgentInfo,
    AgentResult,
    InvokeAgentRequest,
)
from pocket_engineer_api.services.backend_interface import BackendInterface

router = APIRouter(prefix="/api/agents", tags=["agents"], dependencies=[Depends(require_api_key)])


def _get_backend() -> BackendInterface:
    raise RuntimeError("Backend not initialised")


@router.get(
    "",
    response_model=list[AgentInfo],
    summary="List all registered agents with their status",
)
async def list_agents(
    backend: BackendInterface = Depends(_get_backend),
) -> list[AgentInfo]:
    return await backend.list_agents()


@router.get(
    "/{name}",
    response_model=AgentInfo,
    summary="Get a specific agent's metadata and status",
)
async def get_agent(
    name: str,
    backend: BackendInterface = Depends(_get_backend),
) -> AgentInfo:
    if not _AGENT_NAME_RE.match(name):
        raise HTTPException(status_code=400, detail="Invalid agent name. Must match ^[a-z][a-z0-9_-]{0,63}$")
    try:
        return await backend.get_agent(name)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Agent '{name}' not found")


if has_slowapi:
    @router.post(
        "/{name}/invoke",
        response_model=AgentResult,
        summary="Directly invoke a specific agent with a prompt",
    )
    @limiter.limit("10/minute")
    async def invoke_agent(
        request: Request,
        name: str,
        body: InvokeAgentRequest,
        backend: BackendInterface = Depends(_get_backend),
    ) -> AgentResult:
        if not _AGENT_NAME_RE.match(name):
            raise HTTPException(status_code=400, detail="Invalid agent name. Must match ^[a-z][a-z0-9_-]{0,63}$")
        try:
            return await backend.invoke_agent(name, body.prompt)
        except KeyError:
            raise HTTPException(status_code=404, detail=f"Agent '{name}' not found")
else:
    @router.post(
        "/{name}/invoke",
        response_model=AgentResult,
        summary="Directly invoke a specific agent with a prompt",
    )
    async def invoke_agent(
        name: str,
        body: InvokeAgentRequest,
        backend: BackendInterface = Depends(_get_backend),
    ) -> AgentResult:
        if not _AGENT_NAME_RE.match(name):
            raise HTTPException(status_code=400, detail="Invalid agent name. Must match ^[a-z][a-z0-9_-]{0,63}$")
        try:
            return await backend.invoke_agent(name, body.prompt)
        except KeyError:
            raise HTTPException(status_code=404, detail=f"Agent '{name}' not found")
