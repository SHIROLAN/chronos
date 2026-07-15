from typing import Any
from uuid import uuid4

from fastapi import Request

from app.cache.cache_metrics import cache_metrics
from app.cache.redis_cache import RedisCache
from app.cache.replay_cache import ReplayCache
from app.cache.snapshot_cache import SnapshotCache
from app.consumer.consumer_service import ConsumerService
from app.consumer.kafka_consumer import KafkaConsumerService
from app.core.config import get_settings
from app.db.mongodb import MongoManager, mongo_manager
from app.db.redis import RedisManager, redis_manager
from app.diff.compare_service import CompareService
from app.diff.diff_engine import DiffEngine
from app.dlq.dlq_publisher import DLQPublisher
from app.handlers.product_event_handler import ProductEventHandler
from app.kafka.config import KafkaConfig
from app.kafka.producer import KafkaProducerService
from app.kafka.topics import TOPIC_PRODUCT_EVENTS
from app.outbox.publisher import OutboxPublisher
from app.outbox.repository import OutboxRepository
from app.outbox.service import OutboxService
from app.replay.diff_service import DiffService
from app.replay.replay_engine import ReplayEngine
from app.replay.replay_service import ReplayService
from app.repositories.event_repository import EventRepository
from app.repositories.product_repository import ProductRepository
from app.repositories.replay_repository import ReplayRepository
from app.repositories.snapshot_repository import (
    SnapshotRepository,
)
from app.retry.retry_policy import RetryPolicy
from app.rollback.restore_builder import RestoreBuilder
from app.rollback.rollback_service import RollbackService
from app.services.cache_service import ReplayCacheService
from app.services.product_service import ProductService
from app.snapshots.snapshot_engine import SnapshotEngine
from app.snapshots.snapshot_service import SnapshotService
from app.validators.event_validator import EventValidator
from app.websocket.broadcaster import EventBroadcaster, broadcaster


def get_mongo_manager() -> MongoManager:
    return mongo_manager


def get_redis_manager() -> RedisManager:
    return redis_manager


def get_kafka_config() -> KafkaConfig:
    settings = get_settings()
    return KafkaConfig(
        bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
        group_id=settings.KAFKA_GROUP_ID,
    )


def get_product_repository() -> ProductRepository:
    return ProductRepository()


_kafka_producer_instance: KafkaProducerService | None = None


def get_kafka_producer() -> KafkaProducerService:
    global _kafka_producer_instance
    if _kafka_producer_instance is None:
        _kafka_producer_instance = KafkaProducerService(
            config=get_kafka_config()
        )
    return _kafka_producer_instance


_outbox_repository: OutboxRepository | None = None
_outbox_service: OutboxService | None = None
_outbox_publisher: OutboxPublisher | None = None


def get_outbox_repository() -> OutboxRepository:
    global _outbox_repository
    if _outbox_repository is None:
        _outbox_repository = OutboxRepository()
    return _outbox_repository


def get_outbox_service() -> OutboxService:
    global _outbox_service
    if _outbox_service is None:
        _outbox_service = OutboxService(
            repository=get_outbox_repository(),
        )
    return _outbox_service


def get_outbox_publisher() -> OutboxPublisher:
    global _outbox_publisher
    if _outbox_publisher is None:
        settings = get_settings()
        _outbox_publisher = OutboxPublisher(
            kafka_producer=get_kafka_producer(),
            repository=get_outbox_repository(),
            poll_interval=settings.OUTBOX_POLL_INTERVAL,
            batch_size=settings.OUTBOX_BATCH_SIZE,
        )
    return _outbox_publisher


_product_service: ProductService | None = None


def get_product_service() -> ProductService:
    global _product_service
    if _product_service is None:
        _product_service = ProductService(
            repository=get_product_repository(),
            kafka_producer=get_kafka_producer(),
            outbox_service=get_outbox_service(),
        )
    return _product_service


def get_event_repository() -> EventRepository:
    return EventRepository()


def get_event_validator() -> EventValidator:
    return EventValidator()


def get_dlq_publisher() -> DLQPublisher:
    return DLQPublisher()


def get_retry_policy() -> RetryPolicy:
    return RetryPolicy()


def get_product_event_handler() -> ProductEventHandler:
    return ProductEventHandler(
        event_repository=get_event_repository(),
        event_validator=get_event_validator(),
        dlq_publisher=get_dlq_publisher(),
        retry_policy=get_retry_policy(),
    )


def get_kafka_consumer() -> KafkaConsumerService:
    return KafkaConsumerService(config=get_kafka_config())


def get_consumer_service() -> ConsumerService:
    return ConsumerService(
        kafka_consumer=get_kafka_consumer(),
        topics=[TOPIC_PRODUCT_EVENTS],
        event_handler=get_product_event_handler().handle,
    )


def get_request_context(request: Request) -> dict[str, Any]:
    correlation_id = request.headers.get(
        "X-Correlation-ID"
    ) or str(uuid4())
    trace_id = request.headers.get("X-Trace-ID") or str(
        uuid4()
    )
    user_id = request.headers.get("X-User-ID")
    return {
        "correlation_id": correlation_id,
        "trace_id": trace_id,
        "user_id": user_id,
    }


def get_replay_repository() -> ReplayRepository:
    return ReplayRepository()


def get_snapshot_repository() -> SnapshotRepository:
    return SnapshotRepository()


def get_replay_engine() -> ReplayEngine:
    return ReplayEngine(
        repository=get_replay_repository(),
        snapshot_repository=get_snapshot_repository(),
        cache_service=get_replay_cache_service(),
    )


def get_diff_service() -> DiffService:
    return DiffService()


def get_replay_service() -> ReplayService:
    return ReplayService(
        replay_engine=get_replay_engine(),
        diff_service=get_diff_service(),
    )


def get_snapshot_engine() -> SnapshotEngine:
    return SnapshotEngine(
        snapshot_repository=get_snapshot_repository(),
        replay_repository=get_replay_repository(),
        event_repository=get_event_repository(),
        cache_service=get_replay_cache_service(),
    )


def get_snapshot_service() -> SnapshotService:
    return SnapshotService(
        snapshot_engine=get_snapshot_engine(),
    )


def get_redis_cache() -> RedisCache:
    return RedisCache()


def get_snapshot_cache() -> SnapshotCache:
    return SnapshotCache(redis=get_redis_cache())


def get_replay_cache() -> ReplayCache:
    return ReplayCache(redis=get_redis_cache())


def get_replay_cache_service() -> ReplayCacheService:
    return ReplayCacheService(
        snapshot_cache=get_snapshot_cache(),
        replay_cache=get_replay_cache(),
    )


def get_cache_metrics() -> dict[str, Any]:
    return cache_metrics.to_dict()


def get_diff_engine() -> DiffEngine:
    return DiffEngine()


def get_compare_service() -> CompareService:
    return CompareService(
        replay_engine=get_replay_engine(),
        diff_engine=get_diff_engine(),
    )


def get_restore_builder() -> RestoreBuilder:
    return RestoreBuilder()


def get_rollback_service() -> RollbackService:
    return RollbackService(
        replay_engine=get_replay_engine(),
        restore_builder=get_restore_builder(),
        kafka_producer=get_kafka_producer(),
    )


def get_broadcaster() -> EventBroadcaster:
    return broadcaster
