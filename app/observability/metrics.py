from prometheus_client import (
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

HTTP_DURATION_BUCKETS = (
    0.005,
    0.01,
    0.025,
    0.05,
    0.1,
    0.25,
    0.5,
    1.0,
    2.5,
    5.0,
    10.0,
)

KAFKA_DURATION_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0)

REPLAY_DURATION_BUCKETS = (0.01, 0.025, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0, 10.0)


class MetricsRegistry:
    def __init__(self, registry: CollectorRegistry | None = None) -> None:
        self.registry = registry or CollectorRegistry()
        self._build_framework_metrics()
        self._build_kafka_metrics()
        self._build_replay_metrics()
        self._build_snapshot_metrics()
        self._build_redis_metrics()
        self._build_mongodb_metrics()
        self._build_business_metrics()
        self._build_outbox_metrics()
        self._build_circuit_breaker_metrics()
        self._build_auth_metrics()

    def _build_framework_metrics(self) -> None:
        self.http_requests_total = Counter(
            "http_requests_total",
            "Total HTTP requests",
            ["method", "endpoint", "status_code"],
            registry=self.registry,
        )
        self.http_request_duration_seconds = Histogram(
            "http_request_duration_seconds",
            "HTTP request latency in seconds",
            ["method", "endpoint"],
            buckets=HTTP_DURATION_BUCKETS,
            registry=self.registry,
        )
        self.http_requests_in_progress = Gauge(
            "http_requests_in_progress",
            "Number of HTTP requests currently in progress",
            ["method", "endpoint"],
            registry=self.registry,
        )
        self.http_requests_errors_total = Counter(
            "http_requests_errors_total",
            "Total HTTP error responses (4xx/5xx)",
            ["method", "endpoint", "status_code"],
            registry=self.registry,
        )
        self.http_response_status_total = Counter(
            "http_response_status_total",
            "HTTP responses by status code range",
            ["status_range"],
            registry=self.registry,
        )

    def _build_kafka_metrics(self) -> None:
        self.kafka_events_published_total = Counter(
            "kafka_events_published_total",
            "Total Kafka events published",
            ["topic", "event_type"],
            registry=self.registry,
        )
        self.kafka_events_consumed_total = Counter(
            "kafka_events_consumed_total",
            "Total Kafka events consumed",
            ["topic", "event_type"],
            registry=self.registry,
        )
        self.kafka_publish_latency_seconds = Histogram(
            "kafka_publish_latency_seconds",
            "Kafka publish latency in seconds",
            ["topic"],
            buckets=KAFKA_DURATION_BUCKETS,
            registry=self.registry,
        )
        self.kafka_consumer_latency_seconds = Histogram(
            "kafka_consumer_latency_seconds",
            "Kafka consumer processing latency in seconds",
            ["topic"],
            buckets=KAFKA_DURATION_BUCKETS,
            registry=self.registry,
        )
        self.kafka_consumer_errors_total = Counter(
            "kafka_consumer_errors_total",
            "Total Kafka consumer errors",
            ["topic", "reason"],
            registry=self.registry,
        )
        self.kafka_dlq_total = Counter(
            "kafka_dlq_total",
            "Total events sent to dead letter queue",
            ["topic", "reason"],
            registry=self.registry,
        )
        self.kafka_publish_retries_total = Counter(
            "kafka_publish_retries_total",
            "Total Kafka publish retry attempts",
            ["topic", "event_type"],
            registry=self.registry,
        )

    def _build_replay_metrics(self) -> None:
        self.replays_total = Counter(
            "chronos_replays_total",
            "Total replay operations",
            ["scope", "status"],
            registry=self.registry,
        )
        self.replay_duration_seconds = Histogram(
            "chronos_replay_duration_seconds",
            "Replay operation duration in seconds",
            ["scope"],
            buckets=REPLAY_DURATION_BUCKETS,
            registry=self.registry,
        )
        self.replay_events_processed = Counter(
            "chronos_replay_events_processed_total",
            "Total events processed during replays",
            ["scope"],
            registry=self.registry,
        )
        self.replay_snapshot_usage_total = Counter(
            "chronos_replay_snapshot_usage_total",
            "Total replays that used a snapshot",
            ["scope"],
            registry=self.registry,
        )
        self.replay_snapshot_misses_total = Counter(
            "chronos_replay_snapshot_misses_total",
            "Total replay snapshot cache misses",
            registry=self.registry,
        )
        self.replay_cache_hits_total = Counter(
            "chronos_replay_cache_hits_total",
            "Total replay cache hits",
            registry=self.registry,
        )

    def _build_snapshot_metrics(self) -> None:
        self.snapshots_created_total = Counter(
            "chronos_snapshots_created_total",
            "Total snapshots created",
            registry=self.registry,
        )
        self.snapshot_duration_seconds = Histogram(
            "chronos_snapshot_duration_seconds",
            "Snapshot creation duration in seconds",
            buckets=REPLAY_DURATION_BUCKETS,
            registry=self.registry,
        )
        self.snapshot_size_bytes = Histogram(
            "chronos_snapshot_size_bytes",
            "Snapshot size in bytes",
            buckets=(100, 500, 1000, 5000, 10000, 50000, 100000),
            registry=self.registry,
        )
        self.snapshot_failures_total = Counter(
            "chronos_snapshot_failures_total",
            "Total snapshot creation failures",
            registry=self.registry,
        )

    def _build_redis_metrics(self) -> None:
        self.cache_hits_total = Counter(
            "chronos_cache_hits_total",
            "Total Redis cache hits",
            ["cache_type"],
            registry=self.registry,
        )
        self.cache_misses_total = Counter(
            "chronos_cache_misses_total",
            "Total Redis cache misses",
            ["cache_type"],
            registry=self.registry,
        )
        self.cache_hit_ratio = Gauge(
            "chronos_cache_hit_ratio",
            "Current cache hit ratio",
            registry=self.registry,
        )
        self.cache_latency_seconds = Histogram(
            "chronos_cache_latency_seconds",
            "Redis cache operation latency in seconds",
            ["operation"],
            buckets=(0.0005, 0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1),
            registry=self.registry,
        )
        self.cache_memory_bytes = Gauge(
            "chronos_cache_memory_bytes",
            "Redis memory usage in bytes",
            registry=self.registry,
        )

    def _build_mongodb_metrics(self) -> None:
        self.mongo_event_store_size = Gauge(
            "chronos_event_store_size",
            "Number of events in the event store",
            registry=self.registry,
        )
        self.mongo_snapshot_count = Gauge(
            "chronos_snapshot_count",
            "Number of snapshots stored",
            registry=self.registry,
        )
        self.mongo_product_count = Gauge(
            "chronos_product_count",
            "Number of products stored",
            registry=self.registry,
        )
        self.mongo_query_duration_seconds = Histogram(
            "chronos_query_duration_seconds",
            "MongoDB query duration in seconds",
            ["collection", "operation"],
            buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0),
            registry=self.registry,
        )

    def _build_business_metrics(self) -> None:
        self.products_created_total = Counter(
            "chronos_products_created_total",
            "Total products created",
            registry=self.registry,
        )
        self.products_updated_total = Counter(
            "chronos_products_updated_total",
            "Total products updated",
            registry=self.registry,
        )
        self.products_deleted_total = Counter(
            "chronos_products_deleted_total",
            "Total products deleted",
            registry=self.registry,
        )
        self.rollbacks_total = Counter(
            "chronos_rollbacks_total",
            "Total rollback operations",
            registry=self.registry,
        )
        self.average_replay_version = Gauge(
            "chronos_average_replay_version",
            "Average version number in replays",
            registry=self.registry,
        )
        self.events_per_minute = Gauge(
            "chronos_events_per_minute",
            "Events processed per minute",
            registry=self.registry,
        )
        self.active_products = Gauge(
            "chronos_active_products",
            "Number of active (non-deleted) products",
            registry=self.registry,
        )
        self.events_total = Counter(
            "chronos_events_total",
            "Total events processed by type",
            ["event_type"],
            registry=self.registry,
        )

    def generate(self) -> bytes:
        return generate_latest(self.registry)

    def _build_outbox_metrics(self) -> None:
        self.outbox_messages_total = Counter(
            "chronos_outbox_messages_total",
            "Total outbox messages by status",
            ["status"],
            registry=self.registry,
        )
        self.outbox_publish_success_total = Counter(
            "chronos_outbox_publish_success_total",
            "Total successful outbox publishes",
            registry=self.registry,
        )
        self.outbox_publish_failures_total = Counter(
            "chronos_outbox_publish_failures_total",
            "Total failed outbox publishes",
            registry=self.registry,
        )
        self.outbox_pending_gauge = Gauge(
            "chronos_outbox_pending",
            "Number of pending outbox messages",
            registry=self.registry,
        )

    def _build_circuit_breaker_metrics(self) -> None:
        self.circuit_breaker_state = Gauge(
            "chronos_circuit_breaker_state",
            "Circuit breaker state (0=closed, 1=open, 2=half_open)",
            ["name"],
            registry=self.registry,
        )
        self.circuit_breaker_failures_total = Counter(
            "chronos_circuit_breaker_failures_total",
            "Total circuit breaker failures",
            ["name"],
            registry=self.registry,
        )

    def _build_auth_metrics(self) -> None:
        self.auth_login_attempts_total = Counter(
            "chronos_auth_login_attempts_total",
            "Total login attempts",
            ["status"],
            registry=self.registry,
        )
        self.auth_token_refresh_total = Counter(
            "chronos_auth_token_refresh_total",
            "Total token refresh attempts",
            ["status"],
            registry=self.registry,
        )
        self.auth_active_sessions = Gauge(
            "chronos_auth_active_sessions",
            "Number of active user sessions",
            registry=self.registry,
        )


metrics = MetricsRegistry()
