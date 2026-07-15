import logging
import time
from typing import Any

from app.observability.instrumentation import instrument_replay
from app.observability.metrics import metrics as prom_metrics
from app.replay.product_aggregate import ProductAggregate
from app.replay.replay_statistics import ReplayStatistics
from app.replay.state_builder import StateBuilder
from app.repositories.replay_repository import ReplayRepository
from app.repositories.snapshot_repository import (
    SnapshotRepository,
)
from app.snapshots.snapshot_serializer import SnapshotSerializer

logger = logging.getLogger("chronos.replay_engine")


class ReplayEngine:
    def __init__(
        self,
        repository: ReplayRepository,
        snapshot_repository: SnapshotRepository | None = None,
        cache_service: Any | None = None,
    ) -> None:
        self._repository = repository
        self._snapshot_repo = snapshot_repository
        self._cache = cache_service
        self._state_builder = StateBuilder()
        self._serializer = SnapshotSerializer()

    async def replay_all(
        self, product_id: str
    ) -> tuple[ProductAggregate, ReplayStatistics]:
        start = time.monotonic()
        logger.info(
            "REPLAY_STARTED",
            extra={"aggregate": product_id, "scope": "all"},
        )
        try:
            cached_state = await self._get_cached_replay(
                product_id, -1
            )
            if cached_state is not None:
                aggregate = ProductAggregate(
                    product_id=product_id
                )
                aggregate._state = cached_state
                aggregate._version = cached_state.get(
                    "version", 0
                )
                if cached_state.get("deleted"):
                    aggregate._deleted = True
                cache_time = round(
                    (time.monotonic() - start) * 1000, 2
                )
                stats = ReplayStatistics(
                    version=aggregate.version,
                    events_processed=0,
                    replay_time_ms=cache_time,
                    reconstructed=True,
                    cache_hit=True,
                    cache_time_ms=cache_time,
                )
                return aggregate, stats

            if self._snapshot_repo is not None:
                snap = (
                    await self._snapshot_repo.get_latest_snapshot(
                        product_id
                    )
                )
                if snap:
                    result = (
                        await self._replay_from_snapshot(
                            product_id, snap, start
                        )
                    )
                    await self._cache_replay_result(
                        product_id, result
                    )
                    return result

            events = await self._repository.all_events(
                product_id
            )
            aggregate = self._state_builder.build(
                product_id, events
            )
            stats = self._build_stats(
                aggregate, events, start
            )
            self._log_completed(product_id, events, stats)
            await self._cache_replay_result(
                product_id, (aggregate, stats)
            )
            return aggregate, stats
        except Exception as exc:
            self._log_failed(product_id, exc)
            raise

    async def replay_to_version(
        self, product_id: str, version: int
    ) -> tuple[ProductAggregate, ReplayStatistics]:
        start = time.monotonic()
        logger.info(
            "REPLAY_STARTED",
            extra={
                "aggregate": product_id,
                "version": version,
            },
        )
        try:
            cached_state = await self._get_cached_replay(
                product_id, version
            )
            if cached_state is not None:
                aggregate = ProductAggregate(
                    product_id=product_id
                )
                aggregate._state = cached_state
                aggregate._version = cached_state.get(
                    "version", 0
                )
                if cached_state.get("deleted"):
                    aggregate._deleted = True
                cache_time = round(
                    (time.monotonic() - start) * 1000, 2
                )
                stats = ReplayStatistics(
                    version=aggregate.version,
                    events_processed=0,
                    replay_time_ms=cache_time,
                    reconstructed=True,
                    cache_hit=True,
                    cache_time_ms=cache_time,
                )
                return aggregate, stats

            if self._snapshot_repo is not None:
                snap = (
                    await self._snapshot_repo.get_snapshot_at_or_before(
                        product_id, version
                    )
                )
                if snap:
                    snap_version = snap.get("version", 0)
                    if snap_version >= version:
                        aggregate = (
                            self._state_builder.build(
                                product_id,
                                [],
                            )
                        )
                        aggregate._state = snap["state"]
                        aggregate._version = snap_version
                        if snap["state"].get("deleted"):
                            aggregate._deleted = True
                        stats = ReplayStatistics(
                            version=snap_version,
                            events_processed=0,
                            replay_time_ms=round(
                                (time.monotonic() - start)
                                * 1000,
                                2,
                            ),
                            reconstructed=True,
                            snapshot_used=True,
                            snapshot_version=snap_version,
                            speed_improvement="full",
                        )
                        result = (aggregate, stats)
                        await self._cache_replay_result(
                            product_id, result
                        )
                        return result
                    return (
                        await self._replay_from_snapshot_version(
                            product_id, snap, version, start
                        )
                    )

            events = (
                await self._repository.events_until_version(
                    product_id, version
                )
            )
            aggregate = self._state_builder.build(
                product_id, events, up_to_version=version
            )
            stats = self._build_stats(
                aggregate, events, start
            )
            self._log_completed(product_id, events, stats)
            await self._cache_replay_result(
                product_id, (aggregate, stats)
            )
            return aggregate, stats
        except Exception as exc:
            self._log_failed(product_id, exc)
            raise

    async def _replay_from_snapshot(
        self,
        product_id: str,
        snap: dict[str, Any],
        start: float,
    ) -> tuple[ProductAggregate, ReplayStatistics]:
        snap_version = snap.get("version", 0)
        logger.info(
            "SNAPSHOT_LOADED",
            extra={
                "aggregate": product_id,
                "version": snap_version,
            },
        )
        aggregate = ProductAggregate(product_id=product_id)
        aggregate._state = snap["state"]
        aggregate._version = snap_version
        if snap["state"].get("deleted"):
            aggregate._deleted = True
        events = (
            await self._repository.events_after_version(
                product_id, snap_version
            )
        )
        for event in events:
            aggregate.apply(event)
        all_events_count = (
            await self._repository.all_events(product_id)
        )
        total = len(all_events_count)
        replayed = len(events)
        speed = ""
        if total > 0 and replayed > 0:
            factor = total // replayed
            speed = f"{factor}x"
        stats = ReplayStatistics(
            version=aggregate.version,
            events_processed=replayed,
            replay_time_ms=round(
                (time.monotonic() - start) * 1000, 2
            ),
            reconstructed=True,
            snapshot_used=True,
            snapshot_version=snap_version,
            speed_improvement=speed,
        )
        self._log_completed(product_id, events, stats)
        return aggregate, stats

    async def _replay_from_snapshot_version(
        self,
        product_id: str,
        snap: dict[str, Any],
        target_version: int,
        start: float,
    ) -> tuple[ProductAggregate, ReplayStatistics]:
        snap_version = snap.get("version", 0)
        logger.info(
            "SNAPSHOT_LOADED",
            extra={
                "aggregate": product_id,
                "version": snap_version,
                "target": target_version,
            },
        )
        aggregate = ProductAggregate(product_id=product_id)
        aggregate._state = snap["state"]
        aggregate._version = snap_version
        if snap["state"].get("deleted"):
            aggregate._deleted = True
        events = (
            await self._repository.events_after_version(
                product_id, snap_version
            )
        )
        for event in events:
            if event.get("version", 0) > target_version:
                break
            aggregate.apply(event)
        replayed = sum(
            1
            for e in events
            if snap_version < e.get("version", 0) <= target_version
        )
        total_events = (
            await self._repository.all_events(product_id)
        )
        total = len(total_events)
        speed = ""
        if total > 0 and replayed > 0:
            factor = total // replayed
            speed = f"{factor}x"
        stats = ReplayStatistics(
            version=aggregate.version,
            events_processed=replayed,
            replay_time_ms=round(
                (time.monotonic() - start) * 1000, 2
            ),
            reconstructed=True,
            snapshot_used=True,
            snapshot_version=snap_version,
            speed_improvement=speed,
        )
        self._log_completed(product_id, events, stats)
        result = (aggregate, stats)
        await self._cache_replay_result(product_id, result)
        return aggregate, stats

    async def replay_to_timestamp(
        self, product_id: str, timestamp: str
    ) -> tuple[ProductAggregate, ReplayStatistics]:
        start = time.monotonic()
        logger.info(
            "REPLAY_STARTED",
            extra={
                "aggregate": product_id,
                "timestamp": timestamp,
            },
        )
        try:
            events = (
                await self._repository.events_until_timestamp(
                    product_id, timestamp
                )
            )
            aggregate = (
                self._state_builder.build_until_timestamp(
                    product_id, events, timestamp
                )
            )
            stats = self._build_stats(
                aggregate, events, start
            )
            self._log_completed(product_id, events, stats)
            return aggregate, stats
        except Exception as exc:
            self._log_failed(product_id, exc)
            raise

    async def current_state(
        self, product_id: str
    ) -> tuple[ProductAggregate, ReplayStatistics]:
        return await self.replay_all(product_id)

    async def compare_versions(
        self, product_id: str, version_a: int, version_b: int
    ) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
        agg_a, _ = await self.replay_to_version(
            product_id, version_a
        )
        agg_b, _ = await self.replay_to_version(
            product_id, version_b
        )
        state_a = agg_a.current_state()
        state_b = agg_b.current_state()
        diffs: list[str] = []
        all_keys = set(state_a.keys()) | set(state_b.keys())
        for key in sorted(all_keys):
            val_a = state_a.get(key)
            val_b = state_b.get(key)
            if val_a != val_b:
                diffs.append(key)
        return state_a, state_b, diffs

    async def _get_cached_replay(
        self, aggregate_id: str, version: int
    ) -> dict[str, Any] | None:
        if self._cache is None:
            return None
        try:
            if version == -1:
                return await self._cache.get_current_replay(
                    aggregate_id
                )
            return await self._cache.get_replay(
                aggregate_id, version
            )
        except Exception:
            return None

    async def _cache_replay_result(
        self,
        aggregate_id: str,
        result: tuple[ProductAggregate, ReplayStatistics],
    ) -> None:
        if self._cache is None:
            return
        try:
            aggregate, _stats = result
            state = aggregate.current_state()
            state["version"] = aggregate.version
            await self._cache.cache_replay(
                aggregate_id, state, aggregate.version
            )
        except Exception:
            logger.warning(
                "CACHE_WRITE_FAILED",
                extra={"aggregate": aggregate_id},
            )

    def _build_stats(
        self,
        aggregate: ProductAggregate,
        events: list[dict[str, Any]],
        start: float,
    ) -> ReplayStatistics:
        return ReplayStatistics(
            version=aggregate.version,
            events_processed=len(events),
            replay_time_ms=round(
                (time.monotonic() - start) * 1000, 2
            ),
            reconstructed=len(events) > 0,
        )

    def _log_completed(
        self,
        product_id: str,
        events: list[dict[str, Any]],
        stats: ReplayStatistics,
    ) -> None:
        from app.api.routes.system import record_replay_time

        record_replay_time(stats.replay_time_ms)
        scope = "version" if stats.version else "all"
        prom_metrics.replays_total.labels(
            scope=scope, status="success",
        ).inc()
        prom_metrics.replay_duration_seconds.labels(
            scope=scope,
        ).observe(stats.replay_time_ms / 1000.0)
        prom_metrics.replay_events_processed.labels(
            scope=scope,
        ).inc(stats.events_processed)
        if stats.snapshot_used:
            prom_metrics.replay_snapshot_usage_total.labels(
                scope=scope,
            ).inc()
        if stats.cache_hit:
            prom_metrics.replay_cache_hits_total.inc()
        if stats.version > 0:
            cur = prom_metrics.average_replay_version._value.get()
            prom_metrics.average_replay_version.set(
                (cur + stats.version) / 2.0
            )
        logger.info(
            "REPLAY_COMPLETED",
            extra={
                "aggregate": product_id,
                "events": len(events),
                "time_ms": stats.replay_time_ms,
                "snapshot_used": stats.snapshot_used,
            },
        )

    def _log_failed(
        self, product_id: str, exc: Exception
    ) -> None:
        logger.exception(
            "REPLAY_FAILED",
            extra={
                "aggregate": product_id,
                "reason": str(exc),
            },
        )
