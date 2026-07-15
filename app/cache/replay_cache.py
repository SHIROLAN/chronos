import logging
import time
from typing import Any

from app.cache.cache_keys import CacheKeys
from app.cache.cache_metrics import cache_metrics
from app.cache.redis_cache import RedisCache
from app.observability.instrumentation import instrument_cache_operation

logger = logging.getLogger("chronos.replay_cache")


class ReplayCache:
    def __init__(self, redis: RedisCache) -> None:
        self._redis = redis

    async def cache_replay(
        self,
        aggregate_id: str,
        state: dict[str, Any],
        version: int,
        ttl: int = CacheKeys.REPLAY_TTL_SECONDS,
    ) -> bool:
        start = time.monotonic()
        key = CacheKeys.replay_state(aggregate_id, version)
        current_key = CacheKeys.replay_current(aggregate_id)

        payload = {
            "state": state,
            "version": version,
            "cached_at": time.time(),
        }
        result = await self._redis.set_json(
            key, payload, ttl=ttl
        )
        await self._redis.set_json(
            current_key, payload, ttl=ttl
        )

        cache_time = (time.monotonic() - start) * 1000
        cache_metrics.record_operation(0, cache_time)
        logger.info(
            "CACHE_UPDATED "
            f"Replay={aggregate_id} "
            f"Version={version}",
        )
        return result

    async def get_replay(
        self, aggregate_id: str, version: int
    ) -> dict[str, Any] | None:
        start = time.monotonic()
        key = CacheKeys.replay_state(aggregate_id, version)
        result = await self._redis.get_json(key)
        cache_time = (time.monotonic() - start) * 1000
        cache_metrics.record_operation(0, cache_time)

        if result is not None:
            cache_metrics.record_hit(is_replay=True)
            with instrument_cache_operation("get", hit=True, cache_type="replay"):
                pass
            logger.info(
                "CACHE_HIT "
                f"Aggregate={aggregate_id} "
                f"Version={version}",
            )
            return result.get("state")
        cache_metrics.record_miss()
        with instrument_cache_operation("get", hit=False, cache_type="replay"):
            pass
        logger.info(
            "CACHE_MISS "
            f"Replay=Building State "
            f"Aggregate={aggregate_id}",
        )
        return None

    async def get_current_replay(
        self, aggregate_id: str
    ) -> dict[str, Any] | None:
        key = CacheKeys.replay_current(aggregate_id)
        result = await self._redis.get_json(key)
        if result is not None:
            cache_metrics.record_hit(is_replay=True)
            return result.get("state")
        cache_metrics.record_miss()
        return None

    async def invalidate_replay(
        self, aggregate_id: str
    ) -> int:
        pattern = f"replay:{aggregate_id}:*"
        deleted = await self._redis.delete_pattern(pattern)
        logger.info(
            "CACHE_INVALIDATED "
            f"Replay={aggregate_id} "
            f"Deleted={deleted}",
        )
        return deleted

    async def invalidate_version(
        self, aggregate_id: str, version: int
    ) -> bool:
        key = CacheKeys.replay_state(aggregate_id, version)
        return await self._redis.delete(key)
