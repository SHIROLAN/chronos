import logging
import time
from collections import deque
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger("chronos.ws_manager")

MAX_EVENT_HISTORY = 100


class ConnectionManager:
    def __init__(self) -> None:
        self.active_connections: dict[str, WebSocket] = {}
        self.connection_metadata: dict[str, dict[str, Any]] = {}
        self.event_history: deque[dict[str, Any]] = deque(
            maxlen=MAX_EVENT_HISTORY
        )
        self._connection_count: int = 0
        self._total_messages: int = 0

    async def connect(
        self,
        websocket: WebSocket,
        client_id: str,
        room: str = "default",
    ) -> None:
        await websocket.accept()
        self.active_connections[client_id] = websocket
        self.connection_metadata[client_id] = {
            "room": room,
            "connected_at": time.time(),
            "messages_received": 0,
        }
        self._connection_count += 1
        logger.info(
            "WS_CONNECTED",
            extra={
                "client_id": client_id,
                "room": room,
                "total": len(self.active_connections),
            },
        )

    def disconnect(self, client_id: str) -> None:
        self.active_connections.pop(client_id, None)
        meta = self.connection_metadata.pop(client_id, {})
        if meta:
            logger.info(
                "WS_DISCONNECTED",
                extra={
                    "client_id": client_id,
                    "room": meta.get("room"),
                    "total": len(self.active_connections),
                },
            )

    async def broadcast(
        self, message: dict[str, Any]
    ) -> int:
        self._total_messages += 1
        self.event_history.append(message)
        sent = 0
        disconnected: list[str] = []
        for client_id, conn in list(
            self.active_connections.items()
        ):
            try:
                await conn.send_json(message)
                sent += 1
                meta = self.connection_metadata.get(
                    client_id, {}
                )
                meta["messages_received"] = (
                    meta.get("messages_received", 0) + 1
                )
            except Exception:
                logger.warning(
                    "WS_SEND_FAILED",
                    extra={"client_id": client_id},
                )
                disconnected.append(client_id)
        for cid in disconnected:
            self.disconnect(cid)
        return sent

    async def broadcast_room(
        self, room: str, message: dict[str, Any]
    ) -> int:
        self.event_history.append(message)
        sent = 0
        disconnected: list[str] = []
        for client_id, conn in list(
            self.active_connections.items()
        ):
            meta = self.connection_metadata.get(client_id, {})
            if meta.get("room") != room:
                continue
            try:
                await conn.send_json(message)
                sent += 1
                meta["messages_received"] = (
                    meta.get("messages_received", 0) + 1
                )
            except Exception:
                disconnected.append(client_id)
        for cid in disconnected:
            self.disconnect(cid)
        return sent

    async def send_history(
        self, websocket: WebSocket
    ) -> int:
        sent = 0
        for event in self.event_history:
            try:
                await websocket.send_json(event)
                sent += 1
            except Exception:
                break
        return sent

    @property
    def active_count(self) -> int:
        return len(self.active_connections)

    @property
    def total_connections(self) -> int:
        return self._connection_count

    @property
    def total_messages(self) -> int:
        return self._total_messages

    def get_connection_info(
        self,
    ) -> dict[str, Any]:
        rooms: dict[str, int] = {}
        for meta in self.connection_metadata.values():
            room = meta.get("room", "default")
            rooms[room] = rooms.get(room, 0) + 1
        return {
            "active_connections": self.active_count,
            "total_connections": self.total_connections,
            "total_messages": self.total_messages,
            "rooms": rooms,
            "history_size": len(self.event_history),
        }


connection_manager = ConnectionManager()
