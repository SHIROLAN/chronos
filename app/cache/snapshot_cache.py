import logging
from datetime import UTC, datetime
from typing import Any

from app.cache.cache_keys import CacheKeys
from app.cache.redis_cache import RedisCache

logger = logging.getLogger("chronos.snapshot_cache")


class SnapshotCache:
    def __init__(self, redis: RedisCache) -> None:
        self._redis = redis

    async def cache_snapshot(
        self,
        aggregate_id: str,
        snapshot: dict[str, Any],
    ) -> bool:
        version = snapshot.get("version", 0)
        metadata = {
            "version": version,
            "snapshot_id": snapshot.get("snapshot_id", ""),
            "created_at": snapshot.get(
                "created_at",
                datetime.now(UTC).isoformat(),
            ),
        }
        key = CacheKeys.snapshot_index(aggregate_id)
        version_key = CacheKeys.latest_version(aggregate_id)
        aggregate_key = CacheKeys.aggregate_metadata(
            aggregate_id
        )

        await self._redis.set_json(key, metadata)
        await self._redis.set(version_key, str(version))
        aggregate_meta = {
            "latest_version": version,
            "deleted": snapshot.get("state", {}).get(
                "deleted", False
            ),
            "updated_at": datetime.now(UTC).isoformat(),
        }
        await self._redis.set_json(aggregate_key, aggregate_meta)

        logger.info(
            "CACHE_UPDATED "
            f"Snapshot={version} "
            f"Aggregate={aggregate_id}",
        )
        return True

    async def get_snapshot_metadata(
        self, aggregate_id: str
    ) -> dict[str, Any] | None:
        key = CacheKeys.snapshot_index(aggregate_id)
        return await self._redis.get_json(key)

    async def get_latest_version(
        self, aggregate_id: str
    ) -> int | None:
        key = CacheKeys.latest_version(aggregate_id)
        raw = await self._redis.get(key)
        if raw is None:
            return None
        try:
            return int(raw)
        except (ValueError, TypeError):
            return None

    async def get_aggregate_metadata(
        self, aggregate_id: str
    ) -> dict[str, Any] | None:
        key = CacheKeys.aggregate_metadata(aggregate_id)
        return await self._redis.get_json(key)

    async def invalidate_snapshot(
        self, aggregate_id: str
    ) -> bool:
        key = CacheKeys.snapshot_index(aggregate_id)
        version_key = CacheKeys.latest_version(aggregate_id)
        aggregate_key = CacheKeys.aggregate_metadata(
            aggregate_id
        )
        await self._redis.delete(key)
        await self._redis.delete(version_key)
        await self._redis.delete(aggregate_key)
        logger.info(
            "CACHE_INVALIDATED "
            f"Aggregate={aggregate_id}",
        )
        return True
