from fastapi import WebSocket
from typing import Dict, Set
import json
import asyncio
import structlog

logger = structlog.get_logger()


class ConnectionManager:
    """Manages WebSocket connections with topic-based subscriptions."""

    def __init__(self):
        # topic -> set of websockets
        self._subscriptions: Dict[str, Set[WebSocket]] = {}
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, topic: str = "global"):
        await websocket.accept()
        async with self._lock:
            if topic not in self._subscriptions:
                self._subscriptions[topic] = set()
            self._subscriptions[topic].add(websocket)
        logger.info("ws_connected", topic=topic, total=len(self._subscriptions.get(topic, set())))

    async def disconnect(self, websocket: WebSocket, topic: str = "global"):
        async with self._lock:
            if topic in self._subscriptions:
                self._subscriptions[topic].discard(websocket)
        logger.info("ws_disconnected", topic=topic)

    async def broadcast(self, message: dict, topic: str = "global"):
        """Broadcast a message to all subscribers of a topic."""
        payload = json.dumps(message, default=str)
        if topic not in self._subscriptions:
            return

        dead = set()
        for websocket in list(self._subscriptions.get(topic, set())):
            try:
                await websocket.send_text(payload)
            except Exception:
                dead.add(websocket)

        async with self._lock:
            for ws in dead:
                self._subscriptions.get(topic, set()).discard(ws)

    async def broadcast_all(self, message: dict):
        """Broadcast to every connected client."""
        payload = json.dumps(message, default=str)
        dead = set()

        for topic, sockets in list(self._subscriptions.items()):
            for websocket in list(sockets):
                try:
                    await websocket.send_text(payload)
                except Exception:
                    dead.add((topic, websocket))

        async with self._lock:
            for topic, ws in dead:
                self._subscriptions.get(topic, set()).discard(ws)


manager = ConnectionManager()
