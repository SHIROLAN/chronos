import asyncio
import logging

from app.consumer.consumer_service import ConsumerService

logger = logging.getLogger("chronos.consumer_worker")


class ConsumerWorker:
    def __init__(
        self,
        consumer_service: ConsumerService,
        poll_interval_ms: int = 1000,
    ) -> None:
        self.consumer_service = consumer_service
        self.poll_interval_ms = poll_interval_ms
        self._running = False
        self._task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        await self.consumer_service.start()
        self._running = True
        self._task = asyncio.create_task(self._run())
        logger.info("Consumer worker started")

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        await self.consumer_service.stop()
        logger.info("Consumer worker stopped")

    async def _run(self) -> None:
        while self._running:
            try:
                processed = await self.consumer_service.process_one(
                    self.poll_interval_ms
                )
                if processed:
                    logger.debug("Processed messages", extra={"count": processed})
            except asyncio.CancelledError:
                break
            except Exception:
                logger.exception("Error in consumer worker loop")
                await asyncio.sleep(1)
