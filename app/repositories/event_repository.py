import logging
from datetime import UTC, datetime
from typing import Any

from app.db.mongodb import mongo_manager

logger = logging.getLogger("chronos.event_repository")


class EventRepository:
    def __init__(self) -> None:
        self._events: Any = None
        self._failed_events: Any = None

    @property
    def events(self) -> Any:
        if self._events is None:
            self._events = mongo_manager.database["events"]
        return self._events

    @property
    def failed_events(self) -> Any:
        if self._failed_events is None:
            self._failed_events = mongo_manager.database["failed_events"]
        return self._failed_events

    async def save_event(
        self, event: dict[str, Any], partition: int, offset: int
    ) -> bool:
        doc = {
            **event,
            "processed_at": datetime.now(UTC).isoformat(),
            "partition": partition,
            "offset": offset,
        }
        try:
            await self.events.insert_one(doc)
            return True
        except Exception:
            logger.exception(f"Failed to save event {event.get('event_id')}")
            return False

    async def exists(self, event_id: str) -> bool:
        count = await self.events.count_documents({"event_id": event_id})
        return count > 0

    async def get_event(self, event_id: str) -> dict[str, Any] | None:
        doc = await self.events.find_one({"event_id": event_id})
        if doc:
            doc["_id"] = str(doc["_id"])
        return doc

    async def get_events(
        self,
        page: int = 1,
        limit: int = 20,
        event_type: str | None = None,
        aggregate_id: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
    ) -> dict[str, Any]:
        query: dict[str, Any] = {}
        if event_type:
            query["event_type"] = event_type
        if aggregate_id:
            query["aggregate_id"] = aggregate_id
        if date_from or date_to:
            query["timestamp"] = {}
            if date_from:
                query["timestamp"]["$gte"] = date_from
            if date_to:
                query["timestamp"]["$lte"] = date_to

        total = await self.events.count_documents(query)
        cursor = (
            self.events.find(query)
            .sort("timestamp", -1)
            .skip((page - 1) * limit)
            .limit(limit)
        )
        items: list[dict[str, Any]] = []
        async for doc in cursor:
            doc["_id"] = str(doc["_id"])
            items.append(doc)

        return {
            "items": items,
            "total": total,
            "page": page,
            "limit": limit,
            "pages": (total + limit - 1) // limit if total > 0 else 0,
        }

    async def get_events_by_aggregate(
        self, aggregate_id: str
    ) -> list[dict[str, Any]]:
        cursor = self.events.find({"aggregate_id": aggregate_id}).sort("version", 1)
        return [{**d, "_id": str(d["_id"])} async for d in cursor]

    async def count(self) -> int:
        return await self.events.count_documents({})

    async def latest_version(self, aggregate_id: str) -> int:
        cursor = (
            self.events.find({"aggregate_id": aggregate_id})
            .sort("version", -1)
            .limit(1)
        )
        docs = await cursor.to_list(length=1)
        return docs[0].get("version", 0) if docs else 0

    async def save_failed_event(
        self,
        event: dict[str, Any],
        reason: str,
        stacktrace: str | None = None,
    ) -> None:
        doc = {
            "event": event,
            "reason": reason,
            "stacktrace": stacktrace,
            "failed_at": datetime.now(UTC).isoformat(),
            "retry_count": 0,
        }
        try:
            await self.failed_events.insert_one(doc)
        except Exception:
            logger.exception("Failed to save failed event")
