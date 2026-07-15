import logging
from typing import Any

from app.cache.cache_metrics import cache_metrics
from app.cache.replay_cache import ReplayCache
from app.cache.snapshot_cache import SnapshotCache

logger = logging.getLogger("chronos.cache_service")


class ReplayCacheService:
    def __init__(
        self,
        snapshot_cache: SnapshotCache,
        replay_cache: ReplayCache,
    ) -> None:
        self._snapshot_cache = snapshot_cache
        self._replay_cache = replay_cache

    async def cache_snapshot(
        self,
        aggregate_id: str,
        snapshot: dict[str, Any],
    ) -> bool:
        return await self._snapshot_cache.cache_snapshot(
            aggregate_id, snapshot
        )

    async def get_snapshot_metadata(
        self, aggregate_id: str
    ) -> dict[str, Any] | None:
        return await self._snapshot_cache.get_snapshot_metadata(
            aggregate_id
        )

    async def get_latest_snapshot_version(
        self, aggregate_id: str
    ) -> int | None:
        return await self._snapshot_cache.get_latest_version(
            aggregate_id
        )

    async def cache_replay(
        self,
        aggregate_id: str,
        state: dict[str, Any],
        version: int,
    ) -> bool:
        return await self._replay_cache.cache_replay(
            aggregate_id, state, version
        )

    async def get_replay(
        self, aggregate_id: str, version: int
    ) -> dict[str, Any] | None:
        return await self._replay_cache.get_replay(
            aggregate_id, version
        )

    async def get_current_replay(
        self, aggregate_id: str
    ) -> dict[str, Any] | None:
        return await self._replay_cache.get_current_replay(
            aggregate_id
        )

    async def invalidate_replay(
        self, aggregate_id: str
    ) -> int:
        return await self._replay_cache.invalidate_replay(
            aggregate_id
        )

    async def invalidate_snapshot(
        self, aggregate_id: str
    ) -> bool:
        return await self._snapshot_cache.invalidate_snapshot(
            aggregate_id
        )

    async def warm_cache(
        self, aggregate_id: str, state: dict[str, Any], version: int
    ) -> None:
        await self.cache_replay(aggregate_id, state, version)
        logger.info(
            "CACHE_WARMED "
            f"Aggregate={aggregate_id} "
            f"Version={version}",
        )

    def stats(self) -> dict[str, Any]:
        return cache_metrics.to_dict()
