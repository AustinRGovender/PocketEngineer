"""FastAPI application entry point for PocketEngineer API.

Serves at ``127.0.0.1:8000`` by default.  Start with::

    uvicorn pocket_engineer_api.main:app --reload
"""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from pocket_engineer_api.auth import load_auth_config, require_admin_key
from pocket_engineer_api.models import BackendVersion
from pocket_engineer_api.services.backend_interface import BackendInterface
from pocket_engineer_api.services.backend_v1 import BackendV1
from pocket_engineer_api.services.backend_v2 import BackendV2
from pocket_engineer_api.ws_manager import WebSocketManager

from pocket_engineer_api.routers import (
    agents as agents_router,
    artifacts as artifacts_router,
    chat as chat_router,
    config as config_router,
    pipeline as pipeline_router,
)
from pocket_engineer_api.routers.config import (
    _BackendSwitcher,
    register_backend_switcher,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Project root detection
# ---------------------------------------------------------------------------

_PROJECT_ROOT = Path(__file__).resolve().parents[2]  # api/ -> project root

# ---------------------------------------------------------------------------
# Global singletons managed via the lifespan context
# ---------------------------------------------------------------------------

_ws_manager = WebSocketManager()
_backends: dict[BackendVersion, BackendInterface] = {}
_active_backend: BackendVersion = BackendVersion.v1


def _current_backend() -> BackendInterface:
    return _backends[_active_backend]


def _set_backend(version: BackendVersion) -> None:
    global _active_backend
    if version not in _backends:
        raise ValueError(f"Backend {version.value} is not initialised")
    _active_backend = version
    logger.info("Switched active backend to %s", version.value)


# ---------------------------------------------------------------------------
# Security headers middleware
# ---------------------------------------------------------------------------

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Adds standard security headers to every response."""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if os.environ.get("PE_ENABLE_HSTS", "").lower() in ("1", "true", "yes"):
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response


# ---------------------------------------------------------------------------
# Rate limiting
# ---------------------------------------------------------------------------

from pocket_engineer_api.rate_limit import has_slowapi, limiter

try:
    from slowapi import _rate_limit_exceeded_handler
    from slowapi.errors import RateLimitExceeded
except ImportError:
    pass


# ---------------------------------------------------------------------------
# Lifespan
# ---------------------------------------------------------------------------

@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Startup
    load_auth_config()
    logger.info("PocketEngineer API starting -- project root: %s", _PROJECT_ROOT)

    _backends[BackendVersion.v1] = BackendV1(project_root=_PROJECT_ROOT)
    _backends[BackendVersion.v2] = BackendV2(project_root=_PROJECT_ROOT)

    await _ws_manager.start()

    # Wire dependency overrides so routers get the current backend
    app.dependency_overrides[pipeline_router._get_backend] = _current_backend
    app.dependency_overrides[agents_router._get_backend] = _current_backend
    app.dependency_overrides[artifacts_router._get_backend] = _current_backend
    app.dependency_overrides[config_router._get_backend] = _current_backend

    # Wire the backend switcher into the config router
    register_backend_switcher(_BackendSwitcher(_set_backend))

    # Wire the chat router
    chat_router.init_chat_router(_ws_manager, _current_backend)

    logger.info("API ready -- active backend: %s", _active_backend.value)
    yield

    # Shutdown
    await _ws_manager.stop()
    logger.info("PocketEngineer API stopped")


# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------

app = FastAPI(
    title="PocketEngineer API",
    description=(
        "Abstraction layer between the React UI and PocketEngineer's "
        "multi-agent SDLC backend (V1=Claude Code CLI, V2=Agent SDK)."
    ),
    version="0.1.0",
    lifespan=_lifespan,
)

# Rate limiting
if has_slowapi:
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Security headers
app.add_middleware(SecurityHeadersMiddleware)

# CORS -- tightened methods and headers, configurable origins
_cors_origins_env = os.environ.get("PE_CORS_ORIGINS", "")
_cors_origins = (
    [o.strip() for o in _cors_origins_env.split(",") if o.strip()]
    if _cors_origins_env
    else [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:5174",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
    ]
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-API-Key", "Authorization"],
)

# Include routers
app.include_router(pipeline_router.router)
app.include_router(agents_router.router)
app.include_router(artifacts_router.router)
app.include_router(config_router.router)
app.include_router(chat_router.router)


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@app.get("/api/health", tags=["system"], summary="Health check")
async def health() -> dict:
    return {
        "status": "ok",
        "backend": _active_backend.value,
    }


@app.get("/api/health/debug", tags=["system"], summary="Debug health check (admin)",
         dependencies=[Depends(require_admin_key)])
async def health_debug() -> dict:
    return {
        "status": "ok",
        "backend": _active_backend.value,
        "project_root": str(_PROJECT_ROOT),
    }


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def run() -> None:
    """Entry point for ``pocket-engineer-api`` console script."""
    import uvicorn

    uvicorn.run(
        "pocket_engineer_api.main:app",
        host=os.environ.get("PE_API_HOST", "127.0.0.1"),
        port=int(os.environ.get("PE_API_PORT", "8000")),
        reload=True,
    )


if __name__ == "__main__":
    run()
