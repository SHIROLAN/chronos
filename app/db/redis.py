import logging
from typing import Any

import redis.asyncio as aioredis

logger = logging.getLogger("chronos.redis")


class RedisManager:
    """Manages Redis async connections and lifecycle."""

    def __init__(self) -> None:
        self._client: aioredis.Redis | None = None

    async def connect(self, host: str, port: int, db: int) -> None:
        """Establish connection to Redis."""
        self._client = aioredis.Redis(
            host=host,
            port=port,
            db=db,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5,
        )
        logger.info(
            "Connected to Redis",
            extra={"host": host, "port": port, "db": db},
        )

    async def disconnect(self) -> None:
        """Close Redis connection."""
        if self._client:
            await self._client.aclose()
            self._client = None
            logger.info("Disconnected from Redis")

    @property
    def client(self) -> aioredis.Redis:
        if self._client is None:
            raise RuntimeError("Redis client is not initialized. Call connect() first.")
        return self._client

    async def ping(self) -> bool:
        """Ping Redis to verify connection health."""
        try:
            if self._client is None:
                return False
            return await self._client.ping()
        except Exception:
            logger.exception("Redis ping failed")
            return False


redis_manager = RedisManager()
