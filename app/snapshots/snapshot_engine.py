import logging
import time
from typing import Any

from app.observability.metrics import metrics as prom_metrics
from app.replay.product_aggregate import ProductAggregate
from app.repositories.event_repository import EventRepository
from app.repositories.replay_repository import ReplayRepository
from app.repositories.snapshot_repository import SnapshotRepository
from app.snapshots.snapshot_builder import SnapshotBuilder
from app.snapshots.snapshot_config import snapshot_config
from app.snapshots.snapshot_serializer import SnapshotSerializer

logger = logging.getLogger("chronos.snapshot_engine")


class SnapshotEngine:
    def __init__(
        self,
        snapshot_repository: SnapshotRepository,
        replay_repository: ReplayRepository,
        event_repository: EventRepository,
        cache_service: Any | None = None,
    ) -> None:
        self._snapshot_repo = snapshot_repository
        self._replay_repo = replay_repository
        self._event_repo = event_repository
        self._cache = cache_service
        self._serializer = SnapshotSerializer()
        self._builder = SnapshotBuilder(self._serializer)

    def should_snapshot(
        self, current_version: int
    ) -> bool:
        if not snapshot_config.should_snapshot:
            return False
        if current_version == 0:
            return False
        return (
            current_version % snapshot_config.INTERVAL == 0
        )

    async def build_snapshot(
        self, product_id: str
    ) -> dict[str, Any] | None:
        events = await self._replay_repo.all_events(
            product_id
        )
        if not events:
            return None
        aggregate = ProductAggregate(product_id=product_id)
        aggregate.replay(events)
        version = aggregate.version
        snapshot = self._builder.build(
            aggregate_id=product_id,
            aggregate=aggregate,
            version=version,
            event_count=len(events),
        )
        return snapshot

    async def create_snapshot(
        self, product_id: str
    ) -> dict[str, Any] | None:
        start = time.monotonic()
        snapshot = await self.build_snapshot(product_id)
        if snapshot is None:
            return None
        latest = await self._snapshot_repo.get_latest_snapshot(
            product_id
        )
        if (
            latest
            and latest.get("version", 0) >= snapshot["version"]
        ):
            logger.info(
                "SNAPSHOT_SKIPPED Reason=UpToDate",
                extra={
                    "aggregate": product_id,
                    "version": snapshot["version"],
                },
            )
            return latest
        saved = await self._snapshot_repo.create_snapshot(
            snapshot
        )
        duration_ms = round(
            (time.monotonic() - start) * 1000, 2
        )
        prom_metrics.snapshots_created_total.inc()
        prom_metrics.snapshot_duration_seconds.observe(
            duration_ms / 1000.0
        )
        snapshot_size = snapshot.get("snapshot_size", 0)
        if snapshot_size > 0:
            prom_metrics.snapshot_size_bytes.observe(
                float(snapshot_size)
            )
        from app.api.routes.system import record_snapshot_time

        record_snapshot_time(duration_ms)
        logger.info(
            "SNAPSHOT_CREATED "
            f"Aggregate={product_id} "
            f"Version={snapshot['version']} "
            f"Duration={duration_ms}ms "
            f"Size={snapshot['snapshot_size']}B",
            extra={
                "aggregate": product_id,
                "version": snapshot["version"],
                "duration_ms": duration_ms,
            },
        )
        await self._warm_cache(product_id, saved)
        return saved

    async def _warm_cache(
        self, product_id: str, snapshot: dict[str, Any]
    ) -> None:
        if self._cache is None:
            return
        try:
            await self._cache.cache_snapshot(
                product_id, snapshot
            )
        except Exception:
            logger.warning(
                "CACHE_WARM_FAILED",
                extra={"aggregate": product_id},
            )

    async def restore_snapshot(
        self,
        product_id: str,
        target_version: int,
    ) -> tuple[dict[str, Any], int]:
        snapshot = (
            await self._snapshot_repo.get_snapshot_at_or_before(
                product_id, target_version
            )
        )
        if snapshot is None:
            return {}, 0
        return snapshot["state"], snapshot["version"]

    async def validate_snapshot(
        self, snapshot_id: str
    ) -> bool:
        snapshot = await self._snapshot_repo.get_snapshot_by_version(
            aggregate_id=snapshot_id,
            version=0,
        )
        if snapshot is None:
            return False
        aggregate_id = snapshot.get("aggregate_id", "")
        version = snapshot.get("version", 0)
        events = await self._replay_repo.events_until_version(
            aggregate_id, version
        )
        if not events:
            return False
        agg = ProductAggregate(product_id=aggregate_id)
        agg.replay(events)
        reconstructed_hash = self._serializer.hash_state(
            agg.current_state()
        )
        return reconstructed_hash == snapshot.get(
            "state_hash", ""
        )
