import logging
from typing import Any

from app.db.mongodb import mongo_manager

logger = logging.getLogger("chronos.replay_repository")


class ReplayRepository:
    def __init__(self) -> None:
        self._events: Any = None

    @property
    def events(self) -> Any:
        if self._events is None:
            self._events = mongo_manager.database["events"]
        return self._events

    async def all_events(
        self, aggregate_id: str
    ) -> list[dict[str, Any]]:
        cursor = self.events.find(
            {"aggregate_id": aggregate_id}
        ).sort("version", 1)
        return [
            {k: v for k, v in d.items() if k != "_id"}
            async for d in cursor
        ]

    async def events_until_version(
        self, aggregate_id: str, version: int
    ) -> list[dict[str, Any]]:
        cursor = self.events.find(
            {
                "aggregate_id": aggregate_id,
                "version": {"$lte": version},
            }
        ).sort("version", 1)
        return [
            {k: v for k, v in d.items() if k != "_id"}
            async for d in cursor
        ]

    async def events_after_version(
        self, aggregate_id: str, version: int
    ) -> list[dict[str, Any]]:
        cursor = self.events.find(
            {
                "aggregate_id": aggregate_id,
                "version": {"$gt": version},
            }
        ).sort("version", 1)
        return [
            {k: v for k, v in d.items() if k != "_id"}
            async for d in cursor
        ]

    async def events_until_timestamp(
        self, aggregate_id: str, timestamp: str
    ) -> list[dict[str, Any]]:
        cursor = self.events.find(
            {
                "aggregate_id": aggregate_id,
                "timestamp": {"$lte": timestamp},
            }
        ).sort("version", 1)
        return [
            {k: v for k, v in d.items() if k != "_id"}
            async for d in cursor
        ]

    async def latest_event(
        self, aggregate_id: str
    ) -> dict[str, Any] | None:
        cursor = (
            self.events.find({"aggregate_id": aggregate_id})
            .sort("version", -1)
            .limit(1)
        )
        docs = await cursor.to_list(length=1)
        if docs:
            doc = docs[0]
            return {k: v for k, v in doc.items() if k != "_id"}
        return None

    async def latest_version(
        self, aggregate_id: str
    ) -> int:
        cursor = (
            self.events.find({"aggregate_id": aggregate_id})
            .sort("version", -1)
            .limit(1)
        )
        docs = await cursor.to_list(length=1)
        return docs[0].get("version", 0) if docs else 0
