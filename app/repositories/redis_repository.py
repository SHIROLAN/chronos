import json
import logging
from typing import Any

import redis.asyncio as aioredis

from app.db.redis import redis_manager

logger = logging.getLogger("chronos.redis_repository")


class RedisRepository:
    def __init__(self) -> None:
        self._client: aioredis.Redis | None = None

    @property
    def client(self) -> aioredis.Redis:
        if self._client is None:
            self._client = redis_manager.client
        return self._client

    async def get(self, key: str) -> str | None:
        try:
            return await self.client.get(key)
        except Exception:
            logger.warning(
                "REDIS_GET_FAILED", extra={"key": key}
            )
            return None

    async def set(
        self,
        key: str,
        value: str,
        ttl: int | None = None,
    ) -> bool:
        try:
            if ttl:
                await self.client.setex(key, ttl, value)
            else:
                await self.client.set(key, value)
            return True
        except Exception:
            logger.warning(
                "REDIS_SET_FAILED", extra={"key": key}
            )
            return False

    async def delete(self, key: str) -> bool:
        try:
            await self.client.delete(key)
            return True
        except Exception:
            logger.warning(
                "REDIS_DELETE_FAILED", extra={"key": key}
            )
            return False

    async def delete_pattern(self, pattern: str, batch_size: int = 100) -> int:
        try:
            total = 0
            keys: list[bytes] = []
            async for key in self.client.scan_iter(match=pattern):
                keys.append(key)
                if len(keys) >= batch_size:
                    total += await self.client.delete(*keys)
                    keys.clear()
            if keys:
                total += await self.client.delete(*keys)
            return total
        except Exception:
            logger.warning(
                "REDIS_DELETE_PATTERN_FAILED",
                extra={"pattern": pattern},
            )
            return 0

    async def exists(self, key: str) -> bool:
        try:
            return bool(await self.client.exists(key))
        except Exception:
            return False

    async def ttl(self, key: str) -> int:
        try:
            return await self.client.ttl(key)
        except Exception:
            return -1

    async def get_json(
        self, key: str
    ) -> dict[str, Any] | None:
        raw = await self.get(key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            return None

    async def set_json(
        self,
        key: str,
        value: dict[str, Any],
        ttl: int | None = None,
    ) -> bool:
        try:
            serialized = json.dumps(
                value, default=str, separators=(",", ":")
            )
            return await self.set(key, serialized, ttl=ttl)
        except (TypeError, ValueError):
            return False

    async def ping(self) -> bool:
        try:
            return await redis_manager.ping()
        except Exception:
            return False

    async def info_memory(self) -> dict[str, Any]:
        try:
            return await self.client.info("memory")
        except Exception:
            return {}
