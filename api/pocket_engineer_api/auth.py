"""Authentication and authorization for PocketEngineer API.

Supports API key auth via ``PE_API_KEY`` env var. If unset, runs in
unauthenticated dev mode (warns at startup, allows all requests).
"""

from __future__ import annotations

import logging
import os
import secrets

from fastapi import Depends, HTTPException, Query, WebSocket, status
from fastapi.security import APIKeyHeader

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Key configuration
# ---------------------------------------------------------------------------

_API_KEY: str | None = None
_ADMIN_KEY: str | None = None

_api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def load_auth_config() -> None:
    """Read API keys from environment. Called once at startup."""
    global _API_KEY, _ADMIN_KEY
    _API_KEY = os.environ.get("PE_API_KEY") or None
    _ADMIN_KEY = os.environ.get("PE_ADMIN_KEY") or None

    if _API_KEY is None:
        logger.warning(
            "WARNING: PE_API_KEY not set — running in UNAUTHENTICATED dev mode"
        )
    else:
        logger.info("API key authentication enabled")
        if _ADMIN_KEY:
            logger.info("Separate admin key configured (PE_ADMIN_KEY)")
        else:
            logger.info("No PE_ADMIN_KEY set — PE_API_KEY will be used for admin endpoints")


def is_dev_mode() -> bool:
    """True when no API key is configured (unauthenticated dev mode)."""
    return _API_KEY is None


# ---------------------------------------------------------------------------
# Dependencies
# ---------------------------------------------------------------------------

async def require_api_key(
    api_key: str | None = Depends(_api_key_header),
    api_key_query: str | None = Query(None, alias="api_key"),
) -> None:
    """FastAPI dependency that enforces API key authentication.

    Accepts the key via ``X-API-Key`` header or ``api_key`` query param.
    In dev mode (no ``PE_API_KEY`` set), all requests are allowed.
    """
    if _API_KEY is None:
        return  # Dev mode — allow all

    key = api_key or api_key_query
    if key is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Missing API key. Provide X-API-Key header or api_key query parameter.",
        )
    if not secrets.compare_digest(key, _API_KEY):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key.",
        )


async def require_admin_key(
    api_key: str | None = Depends(_api_key_header),
    api_key_query: str | None = Query(None, alias="api_key"),
) -> None:
    """FastAPI dependency for admin-only endpoints (config mutation).

    Uses ``PE_ADMIN_KEY`` if set, otherwise falls back to ``PE_API_KEY``.
    """
    if _API_KEY is None:
        return  # Dev mode — allow all

    expected = _ADMIN_KEY or _API_KEY
    key = api_key or api_key_query
    if key is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Missing admin API key. Provide X-API-Key header or api_key query parameter.",
        )
    if not secrets.compare_digest(key, expected):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid admin API key.",
        )


async def verify_ws_key(websocket: WebSocket) -> bool:
    """Verify WebSocket auth via ``api_key`` query parameter.

    Returns True if auth passes. If auth fails, closes the websocket
    with code 4003 and returns False.
    """
    if _API_KEY is None:
        return True  # Dev mode

    key = websocket.query_params.get("api_key")
    if key is None or not secrets.compare_digest(key, _API_KEY):
        await websocket.close(code=4003, reason="Authentication required")
        return False
    return True
