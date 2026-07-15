import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import get_settings
from app.core.logging import setup_logging
from app.db.mongodb import mongo_manager
from app.db.redis import redis_manager

logger = logging.getLogger("chronos.lifespan")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()

    setup_logging(settings.LOG_LEVEL)
    logger.info(
        "Starting Chronos",
        extra={
            "version": settings.APP_VERSION,
            "environment": settings.ENVIRONMENT,
        },
    )

    try:
        await mongo_manager.connect(
            uri=settings.MONGO_URI,
            database_name=settings.MONGO_DB,
        )
        await mongo_manager.create_indexes()
    except Exception:
        logger.exception(
            "Failed to connect to MongoDB during startup"
        )
        raise

    try:
        await redis_manager.connect(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
        )
    except Exception:
        logger.exception(
            "Failed to connect to Redis during startup"
        )
        raise

    consumer_worker: object | None = None
    try:
        from app.core.dependencies import (
            get_consumer_service,
        )
        from app.workers.consumer_worker import (
            ConsumerWorker,
        )

        consumer_service = get_consumer_service()
        consumer_worker = ConsumerWorker(consumer_service)
        await consumer_worker.start()
        logger.info("Consumer worker started")
    except Exception:
        logger.exception(
            "Failed to start consumer worker (non-fatal)"
        )

    snapshot_scheduler: object | None = None
    try:
        from app.core.dependencies import (
            get_event_repository,
            get_snapshot_engine,
        )
        from app.snapshots.snapshot_config import (
            snapshot_config,
        )
        from app.snapshots.snapshot_scheduler import (
            SnapshotScheduler,
        )

        if snapshot_config.should_snapshot:
            engine = get_snapshot_engine()
            event_repo = get_event_repository()
            snapshot_scheduler = SnapshotScheduler(
                snapshot_engine=engine,
                event_repository=event_repo,
                interval_seconds=3600,
            )
            await snapshot_scheduler.start()
            logger.info("Snapshot scheduler started")
    except Exception:
        logger.exception(
            "Failed to start snapshot scheduler (non-fatal)"
        )

    outbox_publisher: object | None = None
    try:
        from app.core.dependencies import (
            get_outbox_publisher,
        )

        outbox_publisher = get_outbox_publisher()
        await outbox_publisher.start()
        logger.info("Outbox publisher started")
    except Exception:
        logger.exception(
            "Failed to start outbox publisher (non-fatal)"
        )

    try:
        from app.auth.router import _seed_default_users
        await _seed_default_users()
    except Exception:
        logger.exception("Failed to seed default users (non-fatal)")

    logger.info("Chronos started successfully")

    yield

    logger.info("Chronos shutting down gracefully...")

    if outbox_publisher:
        try:
            await outbox_publisher.stop()
            logger.info("Outbox publisher stopped")
        except Exception:
            logger.exception("Error stopping outbox publisher")

    if snapshot_scheduler:
        try:
            await snapshot_scheduler.stop()
        except Exception:
            logger.exception(
                "Error stopping snapshot scheduler"
            )

    if consumer_worker:
        try:
            await consumer_worker.stop()
        except Exception:
            logger.exception(
                "Error stopping consumer worker"
            )

    from app.observability.tracing import tracing_provider
    try:
        tracing_provider.shutdown()
        logger.info("Tracing provider shut down")
    except Exception:
        logger.exception("Error stopping tracing provider")

    await mongo_manager.disconnect()
    await redis_manager.disconnect()

    logger.info("Chronos shut down complete")
