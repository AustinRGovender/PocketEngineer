"""Pipeline CRUD and real-time status router."""

from __future__ import annotations

import json
from typing import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException, Request
from sse_starlette.sse import EventSourceResponse

from pocket_engineer_api.auth import require_api_key

from pocket_engineer_api.models import (
    PipelineState,
    StartPipelineRequest,
)
from pocket_engineer_api.rate_limit import has_slowapi, limiter
from pocket_engineer_api.services.backend_interface import BackendInterface

router = APIRouter(prefix="/api", tags=["pipeline"], dependencies=[Depends(require_api_key)])


def _get_backend() -> BackendInterface:
    """Placeholder -- overridden at app startup via dependency_overrides."""
    raise RuntimeError("Backend not initialised")


if has_slowapi:
    @router.post(
        "/pipeline",
        response_model=dict,
        summary="Start a new SDLC pipeline",
        status_code=201,
    )
    @limiter.limit("5/minute")
    async def start_pipeline(
        request: Request,
        body: StartPipelineRequest,
        backend: BackendInterface = Depends(_get_backend),
    ) -> dict:
        pipeline_id = await backend.start_pipeline(body.request, body.config)
        return {"pipeline_id": pipeline_id}
else:
    @router.post(
        "/pipeline",
        response_model=dict,
        summary="Start a new SDLC pipeline",
        status_code=201,
    )
    async def start_pipeline(
        body: StartPipelineRequest,
        backend: BackendInterface = Depends(_get_backend),
    ) -> dict:
        pipeline_id = await backend.start_pipeline(body.request, body.config)
        return {"pipeline_id": pipeline_id}


@router.get(
    "/pipeline/{pipeline_id}",
    response_model=PipelineState,
    summary="Get pipeline state",
)
async def get_pipeline(
    pipeline_id: str,
    backend: BackendInterface = Depends(_get_backend),
) -> PipelineState:
    try:
        return await backend.get_pipeline_state(pipeline_id)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Pipeline {pipeline_id} not found")


@router.get(
    "/pipeline/{pipeline_id}/events",
    summary="SSE stream of real-time pipeline phase updates",
)
async def pipeline_events(
    pipeline_id: str,
    backend: BackendInterface = Depends(_get_backend),
) -> EventSourceResponse:
    async def _generate() -> AsyncIterator[dict]:
        async for event in backend.stream_pipeline_events(pipeline_id):
            yield event

    return EventSourceResponse(_generate())


@router.get(
    "/pipelines",
    response_model=list[PipelineState],
    summary="List recent pipelines",
)
async def list_pipelines(
    backend: BackendInterface = Depends(_get_backend),
) -> list[PipelineState]:
    return await backend.list_pipelines()
