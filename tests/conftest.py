from datetime import UTC
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.auth.dependencies import get_current_active_user
from app.auth.rbac import Role
from app.core.dependencies import get_mongo_manager, get_redis_manager
from app.db.mongodb import MongoManager

_patches: list[patch] = []


def _start_patches(mock_mongo, mock_redis):
    _patches.clear()

    mongo_targets = [
        "app.db.mongodb.mongo_manager",
        "app.core.dependencies.mongo_manager",
        "app.core.lifespan.mongo_manager",
        "app.repositories.snapshot_repository.mongo_manager",
        "app.repositories.replay_repository.mongo_manager",
        "app.repositories.event_repository.mongo_manager",
        "app.repositories.product_repository.mongo_manager",
        "app.outbox.repository.mongo_manager",
    ]
    for t in mongo_targets:
        p = patch(t, mock_mongo)
        p.start()
        _patches.append(p)

    redis_targets = [
        "app.db.redis.redis_manager",
        "app.core.dependencies.redis_manager",
        "app.core.lifespan.redis_manager",
        "app.cache.redis_cache.redis_manager",
        "app.repositories.redis_repository.redis_manager",
    ]
    for t in redis_targets:
        p = patch(t, mock_redis)
        p.start()
        _patches.append(p)

    async_patches = {
        "app.outbox.publisher.OutboxPublisher.start": AsyncMock(),
        "app.outbox.publisher.OutboxPublisher.stop": AsyncMock(),
        "app.kafka.producer.KafkaProducerService.connect": AsyncMock(),
        "app.kafka.producer.KafkaProducerService.disconnect": AsyncMock(),
        "app.workers.consumer_worker.ConsumerWorker.start": AsyncMock(),
        "app.workers.consumer_worker.ConsumerWorker.stop": AsyncMock(),
        "app.consumer.kafka_consumer.KafkaConsumerService.connect": AsyncMock(),
        "app.consumer.kafka_consumer.KafkaConsumerService.disconnect": AsyncMock(),
        "app.consumer.kafka_consumer.KafkaConsumerService.commit": AsyncMock(),
        "app.observability.tracing.tracing_provider": MagicMock(shutdown=MagicMock()),
    }
    for t, new_val in async_patches.items():
        p = patch(t, new=new_val)
        p.start()
        _patches.append(p)

    obj_patches = {
        "app.kafka.producer.AIOKafkaProducer": MagicMock(),
        "app.consumer.kafka_consumer.AIOKafkaConsumer": MagicMock(),
    }
    for t, new_val in obj_patches.items():
        p = patch(t, new_val)
        p.start()
        _patches.append(p)


def _stop_patches():
    for p in _patches:
        try:
            p.stop()
        except RuntimeError:
            pass
    _patches.clear()


@pytest.fixture
def mock_collection():
    col = MagicMock()
    col.find_one = AsyncMock(return_value=None)
    col.find_one_and_update = AsyncMock(return_value={"sequence": 1})
    col.insert_one = AsyncMock()
    col.update_one = AsyncMock()
    col.delete_one = AsyncMock()
    col.aggregate = MagicMock(
        return_value=AsyncMock(
            to_list=AsyncMock(return_value=[])
        )
    )
    return col


@pytest.fixture
def mock_cursor():
    cursor = MagicMock()
    cursor.sort.return_value = cursor
    cursor.skip.return_value = cursor
    cursor.limit.return_value = cursor
    cursor.__aiter__.return_value = iter([])
    return cursor


@pytest.fixture
def mock_database(mock_collection, mock_cursor):
    db = MagicMock()
    db.__getitem__.return_value = mock_collection
    db.get_collection.return_value = mock_collection
    return db


@pytest.fixture
def mock_mongo_manager(mock_database):
    mm = MagicMock(spec=MongoManager)
    mm.database = mock_database
    mm.client = MagicMock()
    mm.connect = AsyncMock()
    mm.disconnect = AsyncMock()
    mm.create_indexes = AsyncMock()
    mm.ping = AsyncMock(return_value=True)
    return mm


@pytest.fixture
def mock_redis_manager():
    rm = MagicMock()
    rm.connect = AsyncMock()
    rm.disconnect = AsyncMock()
    rm.ping = AsyncMock(return_value=True)
    return rm


@pytest.fixture
def mock_kafka_producer_instance():
    producer = AsyncMock()
    producer.connect = AsyncMock()
    producer.disconnect = AsyncMock()
    producer.publish = AsyncMock(return_value=True)
    producer.is_connected = True
    return producer


@pytest.fixture
def mock_kafka_consumer_instance():
    consumer = AsyncMock()
    consumer.connect = AsyncMock()
    consumer.disconnect = AsyncMock()
    consumer.poll = AsyncMock(return_value={})
    consumer.commit = AsyncMock()
    consumer.is_connected = True
    return consumer


@pytest.fixture
def auth_admin():
    return {"user_id": "admin", "role": Role.ADMIN}


@pytest.fixture
def auth_auditor():
    return {"user_id": "auditor", "role": Role.AUDITOR}


@pytest.fixture
def auth_viewer():
    return {"user_id": "viewer", "role": Role.VIEWER}


@pytest.fixture
def client(mock_mongo_manager, mock_redis_manager, auth_admin):
    _start_patches(mock_mongo_manager, mock_redis_manager)
    try:
        from app.main import create_application

        application = create_application()
        application.dependency_overrides[get_mongo_manager] = lambda: mock_mongo_manager
        application.dependency_overrides[get_redis_manager] = lambda: mock_redis_manager

        application.dependency_overrides[get_current_active_user] = lambda: auth_admin

        with TestClient(application) as c:
            yield c
    finally:
        _stop_patches()


@pytest.fixture
def product_data():
    return {
        "name": "Test Product",
        "description": "A test product",
        "price": 29.99,
        "stock": 100,
        "category": "electronics",
    }


@pytest.fixture
def valid_event():
    from datetime import datetime

    return {
        "event_id": "evt-001",
        "event_type": "PRODUCT_CREATED",
        "aggregate_type": "Product",
        "aggregate_id": "PRD-0001",
        "version": 1,
        "timestamp": datetime.now(UTC).isoformat(),
        "correlation_id": "corr-001",
        "trace_id": "trace-001",
        "user_id": "system",
        "payload": {"name": "Test"},
        "metadata": {},
    }
