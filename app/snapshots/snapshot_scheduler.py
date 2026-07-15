import asyncio
import contextlib
import logging

from app.repositories.event_repository import EventRepository
from app.snapshots.snapshot_engine import SnapshotEngine

logger = logging.getLogger("chronos.snapshot_scheduler")


class SnapshotScheduler:
    def __init__(
        self,
        snapshot_engine: SnapshotEngine,
        event_repository: EventRepository,
        interval_seconds: int = 3600,
    ) -> None:
        self._engine = snapshot_engine
        self._event_repo = event_repository
        self._interval = interval_seconds
        self._task: asyncio.Task[None] | None = None
        self._running = False

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._loop())
        logger.info(
            "Snapshot scheduler started",
            extra={"interval_seconds": self._interval},
        )

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
        logger.info("Snapshot scheduler stopped")

    async def _loop(self) -> None:
        while self._running:
            try:
                await self._check_and_create()
            except Exception:
                logger.exception(
                    "Snapshot scheduler check failed"
                )
            await asyncio.sleep(self._interval)

    async def _check_and_create(self) -> None:
        from app.db.mongodb import mongo_manager

        products = mongo_manager.database["products"]
        cursor = products.find({}, {"product_id": 1}).limit(
            100
        )
        async for doc in cursor:
            product_id = doc.get("product_id", "")
            if not product_id:
                continue
            try:
                latest_event = (
                    await self._event_repo.latest_version(
                        product_id
                    )
                )
                if latest_event == 0:
                    continue
                latest_snapshot = (
                    await self._engine._snapshot_repo.latest_version(
                        product_id
                    )
                )
                if latest_snapshot is None:
                    if self._engine.should_snapshot(
                        latest_event
                    ):
                        await self._engine.create_snapshot(
                            product_id
                        )
                else:
                    gap = latest_event - latest_snapshot
                    target = latest_event + gap
                    if self._engine.should_snapshot(target):
                        await self._engine.create_snapshot(
                            product_id
                        )
            except Exception:
                logger.exception(
                    "Error checking snapshot for aggregate",
                    extra={"aggregate": product_id},
                )
