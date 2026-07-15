from unittest.mock import AsyncMock, patch

import pytest

from app.events import BaseEvent
from app.kafka.producer import KafkaProducerService


@pytest.fixture
def producer():
    return KafkaProducerService()


def test_not_connected_by_default(producer):
    assert producer.is_connected is False


@pytest.mark.asyncio
async def test_publish_returns_false_when_not_connected(producer):
    event = BaseEvent(event_id="e1", event_type="TEST")
    result = await producer.publish(event)
    assert result is False


@pytest.mark.asyncio
async def test_publish_success(producer):
    producer._producer = AsyncMock()
    producer._producer.send_and_wait = AsyncMock()
    event = BaseEvent(event_id="e1", event_type="TEST", aggregate_id="PRD-001")
    result = await producer.publish(event)
    assert result is True
    producer._producer.send_and_wait.assert_awaited_once()


@pytest.mark.asyncio
async def test_publish_failure(producer):
    producer._producer = AsyncMock()
    producer._producer.send_and_wait.side_effect = Exception("Kafka down")
    event = BaseEvent(event_id="e1", event_type="TEST")
    result = await producer.publish(event)
    assert result is False


@pytest.mark.asyncio
async def test_connect_disconnect(producer):
    with patch("app.kafka.producer.AIOKafkaProducer") as MockKafka:
        instance = AsyncMock()
        MockKafka.return_value = instance

        await producer.connect()
        assert producer.is_connected
        instance.start.assert_awaited_once()

        await producer.disconnect()
        assert not producer.is_connected
        instance.stop.assert_awaited_once()
