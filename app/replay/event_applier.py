import logging
from typing import Any

from app.replay.aggregate import AggregateRoot

logger = logging.getLogger("chronos.event_applier")


class EventApplier:
    def __init__(self, aggregate: AggregateRoot) -> None:
        self._aggregate = aggregate
        self._handlers: dict[str, Any] = {
            "PRODUCT_CREATED": self._apply_created,
            "PRODUCT_UPDATED": self._apply_updated,
            "PRODUCT_DELETED": self._apply_deleted,
            "PRODUCT_RESTORED": self._apply_restored,
        }

    def apply(self, event: dict[str, Any]) -> None:
        event_type = event.get("event_type", "")
        handler = self._handlers.get(event_type)
        if handler is None:
            logger.warning(f"No handler for event type: {event_type}")
            return
        handler(event)
        self._aggregate._version = event.get("version", self._aggregate._version + 1)

    def _apply_created(self, event: dict[str, Any]) -> None:
        payload = event.get("payload", {})
        self._aggregate._state = {
            "product_id": event.get("aggregate_id", ""),
            "name": payload.get("name", ""),
            "description": payload.get("description", ""),
            "price": payload.get("price", 0.0),
            "stock": payload.get("stock", 0),
            "category": payload.get("category", ""),
            "status": payload.get("status", "active"),
        }
        self._aggregate._deleted = False

    def _apply_updated(self, event: dict[str, Any]) -> None:
        payload = event.get("payload", {})
        after = payload.get("after", {})
        self._aggregate._state.update(after)

    def _apply_deleted(self, event: dict[str, Any]) -> None:
        self._aggregate._deleted = True

    def _apply_restored(self, event: dict[str, Any]) -> None:
        payload = event.get("payload", {})
        state = payload.get("state", {})
        self._aggregate._state.update(state)
        self._aggregate._deleted = False
