"""Chat WebSocket router -- bidirectional communication with the orchestrator."""

from __future__ import annotations

import json
import logging
import time
from collections import deque
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from pocket_engineer_api.auth import verify_ws_key
from pocket_engineer_api.models import ChatEventKind
from pocket_engineer_api.services.backend_interface import BackendInterface
from pocket_engineer_api.ws_manager import WebSocketManager

logger = logging.getLogger(__name__)

router = APIRouter(tags=["chat"])

# These are injected from main.py at startup.
_ws_manager: WebSocketManager | None = None
_get_backend_fn: Any = None

# WebSocket input constraints
MAX_MESSAGE_LENGTH = 50_000
MAX_MESSAGES_PER_MINUTE = 30


def init_chat_router(
    ws_manager: WebSocketManager,
    get_backend_fn: Any,
) -> None:
    """Called once during app startup to wire dependencies."""
    global _ws_manager, _get_backend_fn
    _ws_manager = ws_manager
    _get_backend_fn = get_backend_fn


@router.websocket("/ws/chat")
async def chat_websocket(ws: WebSocket) -> None:
    """Bidirectional chat endpoint.

    Client sends JSON messages::

        {"type": "message", "content": "...", "pipeline_id": "..."}
        {"type": "pong"}

    Server sends JSON events::

        {"type": "chat_event", "kind": "assistant", "content": "...", ...}
        {"type": "ping", "ts": 1234567890.0}
    """
    # Authenticate before accepting
    if not await verify_ws_key(ws):
        return

    if _ws_manager is None or _get_backend_fn is None:
        await ws.close(code=1011, reason="Chat router not initialised")
        return

    conn_id = await _ws_manager.connect(ws, tags={"chat"})
    backend: BackendInterface = _get_backend_fn()

    # Per-connection rate limiting: track timestamps of recent messages
    message_timestamps: deque[float] = deque()

    try:
        while True:
            raw = await ws.receive_text()

            # Enforce message size limit
            if len(raw) > MAX_MESSAGE_LENGTH:
                await _ws_manager.send(conn_id, {
                    "type": "error",
                    "detail": f"Message exceeds maximum length of {MAX_MESSAGE_LENGTH} characters",
                })
                continue

            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await _ws_manager.send(conn_id, {
                    "type": "error",
                    "detail": "Invalid JSON",
                })
                continue

            msg_type = msg.get("type", "")

            # Handle pong heartbeat responses
            if msg_type == "pong":
                await _ws_manager.handle_pong(conn_id)
                continue

            if msg_type != "message":
                await _ws_manager.send(conn_id, {
                    "type": "error",
                    "detail": f"Unknown message type: {msg_type!r}",
                })
                continue

            # Rate limit: enforce MAX_MESSAGES_PER_MINUTE
            now = time.monotonic()
            # Purge timestamps older than 60 seconds
            while message_timestamps and now - message_timestamps[0] > 60:
                message_timestamps.popleft()
            if len(message_timestamps) >= MAX_MESSAGES_PER_MINUTE:
                await _ws_manager.send(conn_id, {
                    "type": "error",
                    "detail": f"Rate limit exceeded: max {MAX_MESSAGES_PER_MINUTE} messages per minute",
                })
                continue
            message_timestamps.append(now)

            content = msg.get("content", "").strip()
            if not content:
                await _ws_manager.send(conn_id, {
                    "type": "error",
                    "detail": "Empty message content",
                })
                continue

            pipeline_id = msg.get("pipeline_id")

            # Stream the response back to the client
            try:
                async for event in backend.stream_chat(content, pipeline_id):
                    payload: dict[str, Any] = {
                        "type": "chat_event",
                        "kind": event.kind.value,
                        "content": event.content,
                        "timestamp": event.timestamp.isoformat(),
                    }
                    if event.agent:
                        payload["agent"] = event.agent
                    if event.phase:
                        payload["phase"] = event.phase
                    if event.metadata:
                        payload["metadata"] = event.metadata

                    # Send to the requesting client
                    await _ws_manager.send(conn_id, payload)

                    # Also broadcast delegation and phase-change events to all
                    # chat subscribers so the UI stays in sync.
                    if event.kind in (
                        ChatEventKind.agent_delegation,
                        ChatEventKind.phase_change,
                    ):
                        await _ws_manager.broadcast_to_tag("chat", payload)

                # Signal end of response
                await _ws_manager.send(conn_id, {"type": "chat_done"})

            except Exception:
                logger.exception("Error streaming chat for connection %s", conn_id)
                await _ws_manager.send(conn_id, {
                    "type": "chat_event",
                    "kind": ChatEventKind.error.value,
                    "content": "An internal error occurred",
                })

    except WebSocketDisconnect:
        logger.info("Chat client disconnected: %s", conn_id)
    except Exception:
        logger.exception("Unexpected error on chat WS %s", conn_id)
    finally:
        await _ws_manager.disconnect(conn_id)
