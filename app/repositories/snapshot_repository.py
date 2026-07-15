import logging
from datetime import UTC, datetime
from typing import Any

from app.db.mongodb import mongo_manager

logger = logging.getLogger("chronos.snapshot_repository")


class SnapshotRepository:
    def __init__(self) -> None:
        self._snapshots: Any = None

    @property
    def snapshots(self) -> Any:
        if self._snapshots is None:
            self._snapshots = mongo_manager.database["snapshots"]
        return self._snapshots

    async def create_snapshot(
        self, snapshot: dict[str, Any]
    ) -> dict[str, Any]:
        doc = {
            **snapshot,
            "created_at": datetime.now(UTC).isoformat(),
        }
        try:
            await self.snapshots.insert_one(doc)
            return doc
        except Exception:
            logger.exception(
                "Failed to create snapshot",
                extra={
                    "aggregate_id": snapshot.get("aggregate_id"),
                    "version": snapshot.get("version"),
                },
            )
            raise

    async def get_latest_snapshot(
        self, aggregate_id: str
    ) -> dict[str, Any] | None:
        cursor = (
            self.snapshots.find({"aggregate_id": aggregate_id})
            .sort("version", -1)
            .limit(1)
        )
        docs = await cursor.to_list(length=1)
        if docs:
            doc = docs[0]
            doc.pop("_id", None)
            return doc
        return None

    async def get_snapshot_by_version(
        self, aggregate_id: str, version: int
    ) -> dict[str, Any] | None:
        doc = await self.snapshots.find_one(
            {"aggregate_id": aggregate_id, "version": version}
        )
        if doc:
            doc.pop("_id", None)
            return doc
        return None

    async def list_snapshots(
        self, aggregate_id: str
    ) -> list[dict[str, Any]]:
        cursor = self.snapshots.find(
            {"aggregate_id": aggregate_id}
        ).sort("version", -1)
        results: list[dict[str, Any]] = []
        async for doc in cursor:
            doc.pop("_id", None)
            results.append(doc)
        return results

    async def delete_snapshot(self, snapshot_id: str) -> bool:
        result = await self.snapshots.delete_one(
            {"snapshot_id": snapshot_id}
        )
        return result.deleted_count > 0

    async def count(self, aggregate_id: str | None = None) -> int:
        query: dict[str, Any] = {}
        if aggregate_id:
            query["aggregate_id"] = aggregate_id
        return await self.snapshots.count_documents(query)

    async def latest_version(
        self, aggregate_id: str
    ) -> int | None:
        cursor = (
            self.snapshots.find({"aggregate_id": aggregate_id})
            .sort("version", -1)
            .limit(1)
        )
        docs = await cursor.to_list(length=1)
        return docs[0].get("version") if docs else None

    async def get_snapshot_at_or_before(
        self, aggregate_id: str, version: int
    ) -> dict[str, Any] | None:
        cursor = (
            self.snapshots.find(
                {
                    "aggregate_id": aggregate_id,
                    "version": {"$lte": version},
                }
            )
            .sort("version", -1)
            .limit(1)
        )
        docs = await cursor.to_list(length=1)
        if docs:
            doc = docs[0]
            doc.pop("_id", None)
            return doc
        return None
