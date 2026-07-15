from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from prometheus_client import CollectorRegistry

from app.observability.metrics import MetricsRegistry
from app.observability.tracing import TracingProvider, get_tracer
from app.observability.instrumentation import (
    instrument_kafka_consume,
    instrument_kafka_publish,
    instrument_replay,
    instrument_snapshot,
    instrument_cache_operation,
)
from app.observability.middleware import PrometheusMiddleware


class TestMetricsRegistry:
    def test_creates_with_default_registry(self):
        reg = MetricsRegistry()
        assert reg.registry is not None

    def test_creates_with_custom_registry(self):
        custom = CollectorRegistry()
        reg = MetricsRegistry(registry=custom)
        assert reg.registry is custom

    def test_framework_metrics_exist(self):
        reg = MetricsRegistry()
        assert reg.http_requests_total is not None
        assert reg.http_request_duration_seconds is not None
        assert reg.http_requests_in_progress is not None
        assert reg.http_requests_errors_total is not None
        assert reg.http_response_status_total is not None

    def test_kafka_metrics_exist(self):
        reg = MetricsRegistry()
        assert reg.kafka_events_published_total is not None
        assert reg.kafka_events_consumed_total is not None
        assert reg.kafka_publish_latency_seconds is not None
        assert reg.kafka_consumer_latency_seconds is not None
        assert reg.kafka_consumer_errors_total is not None
        assert reg.kafka_dlq_total is not None
        assert reg.kafka_publish_retries_total is not None

    def test_replay_metrics_exist(self):
        reg = MetricsRegistry()
        assert reg.replays_total is not None
        assert reg.replay_duration_seconds is not None
        assert reg.replay_events_processed is not None
        assert reg.replay_snapshot_usage_total is not None
        assert reg.replay_snapshot_misses_total is not None
        assert reg.replay_cache_hits_total is not None

    def test_snapshot_metrics_exist(self):
        reg = MetricsRegistry()
        assert reg.snapshots_created_total is not None
        assert reg.snapshot_duration_seconds is not None
        assert reg.snapshot_size_bytes is not None
        assert reg.snapshot_failures_total is not None

    def test_redis_metrics_exist(self):
        reg = MetricsRegistry()
        assert reg.cache_hits_total is not None
        assert reg.cache_misses_total is not None
        assert reg.cache_hit_ratio is not None
        assert reg.cache_latency_seconds is not None
        assert reg.cache_memory_bytes is not None

    def test_mongodb_metrics_exist(self):
        reg = MetricsRegistry()
        assert reg.mongo_event_store_size is not None
        assert reg.mongo_snapshot_count is not None
        assert reg.mongo_product_count is not None
        assert reg.mongo_query_duration_seconds is not None

    def test_business_metrics_exist(self):
        reg = MetricsRegistry()
        assert reg.products_created_total is not None
        assert reg.products_updated_total is not None
        assert reg.products_deleted_total is not None
        assert reg.rollbacks_total is not None
        assert reg.average_replay_version is not None
        assert reg.events_per_minute is not None
        assert reg.active_products is not None
        assert reg.events_total is not None

    def test_generate_returns_bytes(self):
        reg = MetricsRegistry()
        reg.http_requests_total.labels(
            method="GET", endpoint="/test", status_code="200"
        ).inc()
        output = reg.generate()
        assert isinstance(output, bytes)
        assert b"http_requests_total" in output

    def test_http_counter_increments(self):
        reg = MetricsRegistry()
        reg.http_requests_total.labels(
            method="GET", endpoint="/test", status_code="200"
        ).inc(5)
        from prometheus_client import generate_latest

        output = generate_latest(reg.registry).decode()
        assert "5.0" in output

    def test_histogram_records_values(self):
        reg = MetricsRegistry()
        reg.http_request_duration_seconds.labels(
            method="GET", endpoint="/test"
        ).observe(0.05)
        from prometheus_client import generate_latest

        output = generate_latest(reg.registry).decode()
        assert "http_request_duration_seconds" in output

    def test_gauge_set(self):
        reg = MetricsRegistry()
        reg.cache_hit_ratio.set(0.95)
        from prometheus_client import generate_latest

        output = generate_latest(reg.registry).decode()
        assert "chronos_cache_hit_ratio" in output


class TestTracingProvider:
    def test_setup_creates_provider(self):
        provider = TracingProvider()
        provider.setup(service_name="chronos-test")
        assert provider.is_configured
        provider.shutdown()

    def test_setup_idempotent(self):
        provider = TracingProvider()
        provider.setup(service_name="chronos-test")
        provider.setup(service_name="chronos-test-2")
        assert provider.is_configured
        provider.shutdown()

    def test_shutdown(self):
        provider = TracingProvider()
        provider.setup(service_name="chronos-test")
        provider.shutdown()
        assert not provider.is_configured

    def test_get_tracer(self):
        provider = TracingProvider()
        provider.setup(service_name="chronos-test")
        tracer = get_tracer("test-tracer")
        assert tracer is not None
        provider.shutdown()

    def test_console_export(self):
        provider = TracingProvider()
        provider.setup(
            service_name="chronos-test",
            enable_console_export=True,
        )
        assert provider.is_configured
        provider.shutdown()


class TestInstrumentation:
    def test_kafka_publish_instruments_success(self):
        with instrument_kafka_publish("test-topic", "PRODUCT_CREATED"):
            pass
        from app.observability.metrics import metrics

        assert (
            metrics.kafka_events_published_total.labels(
                topic="test-topic", event_type="PRODUCT_CREATED"
            )._value.get()
            >= 1
        )

    def test_kafka_publish_instruments_error(self):
        with pytest.raises(RuntimeError):
            with instrument_kafka_publish("test-topic", "PRODUCT_CREATED"):
                raise RuntimeError("test error")
        from app.observability.metrics import metrics

        assert (
            metrics.kafka_consumer_errors_total.labels(
                topic="test-topic", reason="RuntimeError"
            )._value.get()
            >= 1
        )

    def test_kafka_consume_instruments_success(self):
        with instrument_kafka_consume("test-topic", "PRODUCT_UPDATED"):
            pass
        from app.observability.metrics import metrics

        assert (
            metrics.kafka_events_consumed_total.labels(
                topic="test-topic", event_type="PRODUCT_UPDATED"
            )._value.get()
            >= 1
        )

    def test_replay_instruments_success(self):
        ctx = instrument_replay(scope="full")
        ctx.events_processed = 10
        ctx.snapshot_used = True
        ctx.__exit__(None, None, None)
        from app.observability.metrics import metrics

        assert (
            metrics.replays_total.labels(
                scope="full", status="success"
            )._value.get()
            >= 1
        )

    def test_replay_instruments_error(self):
        ctx = instrument_replay(scope="full")
        with pytest.raises(Exception):
            ctx.__enter__()
            raise Exception("replay error")
        ctx.__exit__(Exception, Exception("replay error"), None)
        from app.observability.metrics import metrics

        assert (
            metrics.replays_total.labels(
                scope="full", status="error"
            )._value.get()
            >= 1
        )

    def test_snapshot_instruments_success(self):
        ctx = instrument_snapshot()
        ctx.__enter__()
        ctx.size_bytes = 1024
        ctx.__exit__(None, None, None)
        from app.observability.metrics import metrics

        assert (
            metrics.snapshots_created_total._value.get() >= 1
        )

    def test_snapshot_instruments_failure(self):
        ctx = instrument_snapshot()
        ctx.__enter__()
        ctx.__exit__(Exception, Exception("snap error"), None)
        from app.observability.metrics import metrics

        assert (
            metrics.snapshot_failures_total._value.get() >= 1
        )

    def test_cache_instruments_hit(self):
        with instrument_cache_operation("get", hit=True, cache_type="redis"):
            pass
        from app.observability.metrics import metrics

        assert (
            metrics.cache_hits_total.labels(
                cache_type="redis"
            )._value.get()
            >= 1
        )

    def test_cache_instruments_miss(self):
        with instrument_cache_operation("get", hit=False, cache_type="redis"):
            pass
        from app.observability.metrics import metrics

        assert (
            metrics.cache_misses_total.labels(
                cache_type="redis"
            )._value.get()
            >= 1
        )

    def test_cache_instruments_latency(self):
        with instrument_cache_operation("get", hit=None, cache_type="redis"):
            pass
        from app.observability.metrics import metrics

        assert (
            metrics.cache_latency_seconds.labels(
                operation="get"
            )._sum.get()
            >= 0
        )


class TestPrometheusEndpoint:
    def test_metrics_endpoint_returns_prometheus_format(
        self, client: TestClient
    ):
        response = client.get("/metrics")
        assert response.status_code == 200
        content = response.text
        assert "http_requests_total" in content
        assert "chronos_" in content

    def test_metrics_endpoint_is_plaintext(
        self, client: TestClient
    ):
        response = client.get("/metrics")
        assert "text/plain" in response.headers["content-type"]


class TestCorrelationMiddleware:
    def test_generates_correlation_id(self, client: TestClient):
        response = client.get("/health")
        assert "X-Correlation-ID" in response.headers
        assert len(response.headers["X-Correlation-ID"]) > 0

    def test_preserves_correlation_id(self, client: TestClient):
        response = client.get(
            "/health",
            headers={"X-Correlation-ID": "test-corr-123"},
        )
        assert response.headers["X-Correlation-ID"] == "test-corr-123"


class TestBenchmarkEndpoint:
    def test_benchmark_returns_metrics(self, client: TestClient):
        response = client.get("/api/v1/system/benchmark")
        assert response.status_code == 200
        data = response.json()
        assert "average_replay_ms" in data
        assert "average_snapshot_ms" in data
        assert "cache_hit_ratio" in data
        assert "events_processed" in data


class TestHealthEndpointEnhanced:
    def test_health_returns_all_services(self, client: TestClient):
        response = client.get("/health")
        assert response.status_code in (200, 503)
        data = response.json()
        assert "status" in data
        assert "mongo" in data
        assert "redis" in data
        assert "kafka" in data
        assert "consumer" in data
        assert "producer" in data
        assert "snapshot_engine" in data

    def test_health_status_values(self, client: TestClient):
        response = client.get("/health")
        data = response.json()
        assert data["status"] in ("healthy", "degraded")
        assert data["mongo"] in ("UP", "DOWN")
        assert data["redis"] in ("UP", "DOWN")
        assert data["kafka"] in ("UP", "DOWN")
        assert data["consumer"] in ("RUNNING", "STOPPED")
        assert data["producer"] in (
            "RUNNING",
            "DISCONNECTED",
            "UNAVAILABLE",
        )
        assert data["snapshot_engine"] in ("ACTIVE", "INACTIVE")


class TestGlobalMetricsSingleton:
    def test_global_metrics_exists(self):
        from app.observability.metrics import metrics

        assert metrics is not None
        assert isinstance(metrics, MetricsRegistry)

    def test_global_metrics_has_registry(self):
        from app.observability.metrics import metrics

        assert hasattr(metrics.registry, "collect")


class TestBusinessMetricsRecording:
    def test_product_created_metric(self):
        from app.observability.metrics import metrics

        before = metrics.products_created_total._value.get()
        metrics.products_created_total.inc()
        after = metrics.products_created_total._value.get()
        assert after == before + 1

    def test_product_updated_metric(self):
        from app.observability.metrics import metrics

        before = metrics.products_updated_total._value.get()
        metrics.products_updated_total.inc()
        after = metrics.products_updated_total._value.get()
        assert after == before + 1

    def test_product_deleted_metric(self):
        from app.observability.metrics import metrics

        before = metrics.products_deleted_total._value.get()
        metrics.products_deleted_total.inc()
        after = metrics.products_deleted_total._value.get()
        assert after == before + 1

    def test_rollback_metric(self):
        from app.observability.metrics import metrics

        before = metrics.rollbacks_total._value.get()
        metrics.rollbacks_total.inc()
        after = metrics.rollbacks_total._value.get()
        assert after == before + 1

    def test_events_total_by_type(self):
        from app.observability.metrics import metrics

        metrics.events_total.labels(
            event_type="PRODUCT_CREATED"
        ).inc(5)
        assert (
            metrics.events_total.labels(
                event_type="PRODUCT_CREATED"
            )._value.get()
            >= 5
        )


class TestKafkaMetricsRecording:
    def test_dlq_counter(self):
        from app.observability.metrics import metrics

        metrics.kafka_dlq_total.labels(
            topic="test", reason="test"
        ).inc()
        assert (
            metrics.kafka_dlq_total.labels(
                topic="test", reason="test"
            )._value.get()
            >= 1
        )

    def test_publish_counter(self):
        from app.observability.metrics import metrics

        metrics.kafka_events_published_total.labels(
            topic="test", event_type="TEST"
        ).inc()
        assert (
            metrics.kafka_events_published_total.labels(
                topic="test", event_type="TEST"
            )._value.get()
            >= 1
        )

    def test_consume_counter(self):
        from app.observability.metrics import metrics

        metrics.kafka_events_consumed_total.labels(
            topic="test", event_type="TEST"
        ).inc()
        assert (
            metrics.kafka_events_consumed_total.labels(
                topic="test", event_type="TEST"
            )._value.get()
            >= 1
        )

    def test_publish_retry_counter(self):
        from app.observability.metrics import metrics

        metrics.kafka_publish_retries_total.labels(
            topic="test", event_type="TEST"
        ).inc()
        assert (
            metrics.kafka_publish_retries_total.labels(
                topic="test", event_type="TEST"
            )._value.get()
            >= 1
        )


class TestReplayMetricsRecording:
    def test_replay_duration_histogram(self):
        from app.observability.metrics import metrics

        metrics.replay_duration_seconds.labels(
            scope="full"
        ).observe(0.15)
        assert (
            metrics.replay_duration_seconds.labels(
                scope="full"
            )._sum.get()
            >= 0.15
        )

    def test_replay_snapshot_usage(self):
        from app.observability.metrics import metrics

        before = metrics.replay_snapshot_usage_total.labels(
            scope="full"
        )._value.get()
        metrics.replay_snapshot_usage_total.labels(
            scope="full"
        ).inc()
        after = metrics.replay_snapshot_usage_total.labels(
            scope="full"
        )._value.get()
        assert after == before + 1

    def test_replay_cache_hits(self):
        from app.observability.metrics import metrics

        before = metrics.replay_cache_hits_total._value.get()
        metrics.replay_cache_hits_total.inc()
        after = metrics.replay_cache_hits_total._value.get()
        assert after == before + 1
