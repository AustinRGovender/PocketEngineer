"""WebSocket connection manager with broadcast, targeted messaging, and heartbeat."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from dataclasses import dataclass, field
from typing import Any

from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

# How often to send pings (seconds)
_HEARTBEAT_INTERVAL = 30.0
# How long to wait for a pong before considering the connection dead
_PONG_TIMEOUT = 10.0
# Maximum simultaneous WebSocket connections
MAX_CONNECTIONS = int(os.environ.get("PE_MAX_WS_CONNECTIONS", "50"))


@dataclass
class _Connection:
    """Internal bookkeeping for a single WebSocket."""
    ws: WebSocket
    conn_id: str
    tags: set[str] = field(default_factory=set)
    last_pong: float = field(default_factory=time.monotonic)


class WebSocketManager:
    """Manages WebSocket connections, broadcasts, and heartbeats.

    Thread-safe and async-safe: all mutation goes through an ``asyncio.Lock``.
    """

    def __init__(self) -> None:
        self._connections: dict[str, _Connection] = {}
        self._lock = asyncio.Lock()
        self._heartbeat_task: asyncio.Task[None] | None = None
        self._counter = 0

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def start(self) -> None:
        """Start the background heartbeat loop."""
        if self._heartbeat_task is None or self._heartbeat_task.done():
            self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
            logger.info("WebSocket heartbeat loop started")

    async def stop(self) -> None:
        """Cancel the heartbeat loop and close all connections."""
        if self._heartbeat_task and not self._heartbeat_task.done():
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
        async with self._lock:
            for conn in list(self._connections.values()):
                try:
                    await conn.ws.close()
                except Exception:
                    pass
            self._connections.clear()
        logger.info("WebSocket manager stopped")

    # ------------------------------------------------------------------
    # Connection management
    # ------------------------------------------------------------------

    async def connect(self, ws: WebSocket, tags: set[str] | None = None) -> str:
        """Accept a WebSocket and return a unique connection ID.

        Raises ``WebSocketDisconnect`` (closes with 1013) if the connection
        limit has been reached.
        """
        # Check connection limit before accepting
        async with self._lock:
            if len(self._connections) >= MAX_CONNECTIONS:
                await ws.close(code=1013, reason="Maximum connections reached")
                raise WebSocketDisconnect(code=1013)

        await ws.accept()
        async with self._lock:
            self._counter += 1
            conn_id = f"ws-{self._counter}"
            self._connections[conn_id] = _Connection(
                ws=ws,
                conn_id=conn_id,
                tags=tags or set(),
            )
        logger.info("WS connected: %s (tags=%s)", conn_id, tags)
        return conn_id

    async def disconnect(self, conn_id: str) -> None:
        """Remove a connection from the manager."""
        async with self._lock:
            conn = self._connections.pop(conn_id, None)
        if conn:
            logger.info("WS disconnected: %s", conn_id)
            try:
                await conn.ws.close()
            except Exception:
                pass

    @property
    async def active_count(self) -> int:
        async with self._lock:
            return len(self._connections)

    # ------------------------------------------------------------------
    # Sending
    # ------------------------------------------------------------------

    async def send(self, conn_id: str, data: dict[str, Any]) -> None:
        """Send a JSON message to a specific connection."""
        async with self._lock:
            conn = self._connections.get(conn_id)
        if conn is None:
            return
        try:
            await conn.ws.send_json(data)
        except (WebSocketDisconnect, RuntimeError):
            await self.disconnect(conn_id)

    async def send_text(self, conn_id: str, text: str) -> None:
        """Send a raw text message to a specific connection."""
        async with self._lock:
            conn = self._connections.get(conn_id)
        if conn is None:
            return
        try:
            await conn.ws.send_text(text)
        except (WebSocketDisconnect, RuntimeError):
            await self.disconnect(conn_id)

    async def broadcast(self, data: dict[str, Any]) -> None:
        """Send a JSON message to every connected client."""
        async with self._lock:
            conns = list(self._connections.values())
        dead: list[str] = []
        for conn in conns:
            try:
                await conn.ws.send_json(data)
            except (WebSocketDisconnect, RuntimeError):
                dead.append(conn.conn_id)
        for cid in dead:
            await self.disconnect(cid)

    async def broadcast_to_tag(self, tag: str, data: dict[str, Any]) -> None:
        """Send a JSON message to all connections that carry *tag*."""
        async with self._lock:
            conns = [c for c in self._connections.values() if tag in c.tags]
        dead: list[str] = []
        for conn in conns:
            try:
                await conn.ws.send_json(data)
            except (WebSocketDisconnect, RuntimeError):
                dead.append(conn.conn_id)
        for cid in dead:
            await self.disconnect(cid)

    # ------------------------------------------------------------------
    # Heartbeat
    # ------------------------------------------------------------------

    async def _heartbeat_loop(self) -> None:
        """Periodically ping all connections and prune stale ones."""
        while True:
            try:
                await asyncio.sleep(_HEARTBEAT_INTERVAL)
            except asyncio.CancelledError:
                return
            async with self._lock:
                conns = list(self._connections.values())

            dead: list[str] = []
            now = time.monotonic()
            for conn in conns:
                # Prune connections that never responded to the last ping
                if now - conn.last_pong > _HEARTBEAT_INTERVAL + _PONG_TIMEOUT:
                    dead.append(conn.conn_id)
                    continue
                try:
                    await conn.ws.send_json({"type": "ping", "ts": now})
                except (WebSocketDisconnect, RuntimeError):
                    dead.append(conn.conn_id)

            for cid in dead:
                logger.info("Pruning stale WS connection: %s", cid)
                await self.disconnect(cid)

    async def handle_pong(self, conn_id: str) -> None:
        """Record that the client responded to a ping."""
        async with self._lock:
            conn = self._connections.get(conn_id)
            if conn:
                conn.last_pong = time.monotonic()
