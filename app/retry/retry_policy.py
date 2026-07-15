import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Any, TypeVar

from app.retry.backoff import exponential_backoff

logger = logging.getLogger("chronos.retry")

T = TypeVar("T")


class RetryPolicy:
    def __init__(
        self,
        max_retries: int = 3,
        base_delay: float = 0.1,
        max_delay: float = 10.0,
        jitter: bool = True,
    ) -> None:
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.jitter = jitter

    async def execute(
        self,
        operation: Callable[..., Awaitable[T]],
        *args: Any,
        **kwargs: Any,
    ) -> T:
        last_exception: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                return await operation(*args, **kwargs)
            except Exception as e:
                last_exception = e
                if attempt < self.max_retries:
                    delay = exponential_backoff(
                        attempt, self.base_delay, self.max_delay, self.jitter
                    )
                    logger.warning(
                        "Retry %d/%d failed. Retrying in %.2fs: %s",
                        attempt,
                        self.max_retries,
                        delay,
                        e,
                    )
                    await asyncio.sleep(delay)
                else:
                    logger.error(
                        "All %d retry attempts exhausted: %s",
                        self.max_retries,
                        e,
                    )
        raise last_exception  # type: ignore[misc]
