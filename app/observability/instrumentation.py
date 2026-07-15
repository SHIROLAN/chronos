from __future__ import annotations

import logging
import time
from typing import Any

from app.observability.metrics import metrics

logger = logging.getLogger("chronos.instrumentation")


def instrument_kafka_publish(
    topic: str, event_type: str
) -> _PublishContext:
    return _PublishContext(topic, event_type)


class _PublishContext:
    def __init__(self, topic: str, event_type: str) -> None:
        self.topic = topic
        self.event_type = event_type
        self.start: float = 0.0

    def __enter__(self) -> _PublishContext:
        self.start = time.perf_counter()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: Any,
    ) -> None:
        duration = time.perf_counter() - self.start
        metrics.kafka_publish_latency_seconds.labels(
            topic=self.topic,
        ).observe(duration)

        if exc_type is None:
            metrics.kafka_events_published_total.labels(
                topic=self.topic,
                event_type=self.event_type,
            ).inc()
        else:
            metrics.kafka_consumer_errors_total.labels(
                topic=self.topic,
                reason=exc_type.__name__,
            ).inc()


def instrument_kafka_consume(
    topic: str, event_type: str
) -> _ConsumeContext:
    return _ConsumeContext(topic, event_type)


class _ConsumeContext:
    def __init__(self, topic: str, event_type: str) -> None:
        self.topic = topic
        self.event_type = event_type
        self.start: float = 0.0

    def __enter__(self) -> _ConsumeContext:
        self.start = time.perf_counter()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: Any,
    ) -> None:
        duration = time.perf_counter() - self.start
        metrics.kafka_consumer_latency_seconds.labels(
            topic=self.topic,
        ).observe(duration)

        if exc_type is None:
            metrics.kafka_events_consumed_total.labels(
                topic=self.topic,
                event_type=self.event_type,
            ).inc()
        else:
            metrics.kafka_consumer_errors_total.labels(
                topic=self.topic,
                reason=exc_type.__name__,
            ).inc()


def instrument_replay(
    scope: str = "full",
) -> _ReplayContext:
    return _ReplayContext(scope)


class _ReplayContext:
    def __init__(self, scope: str) -> None:
        self.scope = scope
        self.start: float = 0.0
        self.events_processed: int = 0
        self.snapshot_used: bool = False
        self.success: bool = False

    def __enter__(self) -> _ReplayContext:
        self.start = time.perf_counter()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: Any,
    ) -> None:
        duration = time.perf_counter() - self.start
        self.success = exc_type is None
        status = "success" if self.success else "error"

        metrics.replays_total.labels(
            scope=self.scope, status=status,
        ).inc()
        metrics.replay_duration_seconds.labels(
            scope=self.scope,
        ).observe(duration)
        metrics.replay_events_processed.labels(
            scope=self.scope,
        ).inc(self.events_processed)

        if self.snapshot_used:
            metrics.replay_snapshot_usage_total.labels(
                scope=self.scope,
            ).inc()


def instrument_snapshot() -> _SnapshotContext:
    return _SnapshotContext()


class _SnapshotContext:
    def __init__(self) -> None:
        self.start: float = 0.0
        self.success: bool = False
        self.size_bytes: int = 0

    def __enter__(self) -> _SnapshotContext:
        self.start = time.perf_counter()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: Any,
    ) -> None:
        duration = time.perf_counter() - self.start
        self.success = exc_type is None

        metrics.snapshot_duration_seconds.observe(duration)
        if self.success:
            metrics.snapshots_created_total.inc()
            if self.size_bytes > 0:
                metrics.snapshot_size_bytes.observe(self.size_bytes)
        else:
            metrics.snapshot_failures_total.inc()


def instrument_cache_operation(
    operation: str, hit: bool | None = None, cache_type: str = "redis"
) -> _CacheContext:
    return _CacheContext(operation, hit, cache_type)


class _CacheContext:
    def __init__(
        self, operation: str, hit: bool | None, cache_type: str
    ) -> None:
        self.operation = operation
        self.hit = hit
        self.cache_type = cache_type
        self.start: float = 0.0

    def __enter__(self) -> _CacheContext:
        self.start = time.perf_counter()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: Any,
    ) -> None:
        duration = time.perf_counter() - self.start
        metrics.cache_latency_seconds.labels(
            operation=self.operation,
        ).observe(duration)

        if self.hit is True:
            metrics.cache_hits_total.labels(cache_type=self.cache_type).inc()
        elif self.hit is False:
            metrics.cache_misses_total.labels(cache_type=self.cache_type).inc()

        total_hits = metrics.cache_hits_total._metrics.get(
            "redis", {}
        )
        if hasattr(metrics.cache_hits_total, "_metrics"):
            try:
                hit_val = metrics.cache_hits_total.labels(cache_type="redis")._value.get()
                miss_val = metrics.cache_misses_total.labels(cache_type="redis")._value.get()
                total = hit_val + miss_val
                if total > 0:
                    metrics.cache_hit_ratio.set(hit_val / total)
            except Exception:
                pass
