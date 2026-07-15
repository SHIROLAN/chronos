import logging
from typing import Any

from app.snapshots.snapshot_engine import SnapshotEngine

logger = logging.getLogger("chronos.snapshot_service")


class SnapshotService:
    def __init__(
        self,
        snapshot_engine: SnapshotEngine,
    ) -> None:
        self._engine = snapshot_engine

    async def create_manual_snapshot(
        self, product_id: str
    ) -> dict[str, Any]:
        snapshot = await self._engine.create_snapshot(
            product_id
        )
        if snapshot is None:
            return {
                "status": "no_events",
                "aggregate_id": product_id,
            }
        return {
            "status": "created",
            "snapshot_id": snapshot.get("snapshot_id", ""),
            "aggregate_id": product_id,
            "version": snapshot.get("version", 0),
            "state_hash": snapshot.get("state_hash", ""),
            "snapshot_size": snapshot.get("snapshot_size", 0),
        }

    async def get_latest_snapshot(
        self, product_id: str
    ) -> dict[str, Any] | None:
        snapshot = (
            await self._engine._snapshot_repo.get_latest_snapshot(
                product_id
            )
        )
        if snapshot is None:
            return None
        return {
            "snapshot_id": snapshot.get("snapshot_id", ""),
            "aggregate_id": product_id,
            "aggregate_type": snapshot.get(
                "aggregate_type", "Product"
            ),
            "version": snapshot.get("version", 0),
            "created_at": snapshot.get("created_at", ""),
            "event_count": snapshot.get("event_count", 0),
            "state_hash": snapshot.get("state_hash", ""),
            "snapshot_size": snapshot.get("snapshot_size", 0),
        }

    async def get_snapshot_history(
        self, product_id: str
    ) -> list[dict[str, Any]]:
        snapshots = (
            await self._engine._snapshot_repo.list_snapshots(
                product_id
            )
        )
        return [
            {
                "snapshot_id": s.get("snapshot_id", ""),
                "version": s.get("version", 0),
                "created_at": s.get("created_at", ""),
                "event_count": s.get("event_count", 0),
                "state_hash": s.get("state_hash", ""),
                "snapshot_size": s.get("snapshot_size", 0),
            }
            for s in snapshots
        ]

    async def get_statistics(self) -> dict[str, Any]:
        total = await self._engine._snapshot_repo.count()
        if total == 0:
            return {
                "total_snapshots": 0,
                "average_snapshot_size": "0 KB",
                "largest_snapshot": "0 KB",
                "average_replay_events": 0,
            }
        all_snapshots = await self._snapshots_list_all()
        sizes = [
            s.get("snapshot_size", 0) for s in all_snapshots
        ]
        event_counts = [
            s.get("event_count", 0) for s in all_snapshots
        ]
        avg_size = (
            sum(sizes) / len(sizes) if sizes else 0
        )
        max_size = max(sizes) if sizes else 0
        avg_events = (
            sum(event_counts) / len(event_counts)
            if event_counts
            else 0
        )
        return {
            "total_snapshots": total,
            "average_snapshot_size": f"{avg_size / 1024:.1f} KB",
            "largest_snapshot": f"{max_size / 1024:.1f} KB",
            "average_replay_events": round(avg_events),
        }

    async def _snapshots_list_all(
        self,
    ) -> list[dict[str, Any]]:
        return (
            await self._engine._snapshot_repo.list_snapshots(
                aggregate_id=""
            )
        )
