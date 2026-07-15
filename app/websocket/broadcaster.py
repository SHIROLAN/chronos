import logging
import time
from typing import Any

from app.websocket.events import DashboardEvent
from app.websocket.manager import (
    ConnectionManager,
    connection_manager,
)

logger = logging.getLogger("chronos.broadcaster")


class EventBroadcaster:
    def __init__(
        self,
        manager: ConnectionManager | None = None,
    ) -> None:
        self._manager = manager or connection_manager
        self._broadcast_count: int = 0
        self._last_broadcast: float = 0.0

    async def broadcast_event(
        self, event: DashboardEvent
    ) -> int:
        start = time.monotonic()
        self._broadcast_count += 1
        self._last_broadcast = time.monotonic()
        message = event.to_dict()
        sent = await self._manager.broadcast(message)
        duration_ms = round(
            (time.monotonic() - start) * 1000, 2
        )
        logger.debug(
            "BROADCAST",
            extra={
                "event_type": event.event_type,
                "sent_to": sent,
                "duration_ms": duration_ms,
            },
        )
        return sent

    async def broadcast_room(
        self, room: str, event: DashboardEvent
    ) -> int:
        message = event.to_dict()
        return await self._manager.broadcast_room(
            room, message
        )

    @property
    def broadcast_count(self) -> int:
        return self._broadcast_count

    @property
    def last_broadcast(self) -> float:
        return self._last_broadcast

    def stats(self) -> dict[str, Any]:
        return {
            "total_broadcasts": self._broadcast_count,
            "last_broadcast": self._last_broadcast,
            "active_connections": (
                self._manager.active_count
            ),
        }


broadcaster = EventBroadcaster()
