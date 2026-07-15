import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.consumer.consumer_service import ConsumerService
from app.consumer.kafka_consumer import KafkaConsumerService
from app.consumer.offset_manager import OffsetManager


@pytest.fixture
def mock_consumer():
    consumer = MagicMock(spec=KafkaConsumerService)
    consumer.connect = AsyncMock()
    consumer.disconnect = AsyncMock()
    consumer.poll = AsyncMock(return_value={})
    consumer.commit = AsyncMock()
    consumer.is_connected = True
    return consumer


@pytest.fixture
def mock_handler():
    return AsyncMock(return_value=True)


class TestConsumerService:
    @pytest.mark.asyncio
    async def test_start_connects_and_subscribes(self, mock_consumer, mock_handler):
        service = ConsumerService(
            kafka_consumer=mock_consumer,
            topics=["product-events"],
            event_handler=mock_handler,
        )
        await service.start()
        mock_consumer.connect.assert_awaited_once_with(["product-events"])

    @pytest.mark.asyncio
    async def test_stop_commits_and_disconnects(self, mock_consumer, mock_handler):
        service = ConsumerService(
            kafka_consumer=mock_consumer,
            topics=["product-events"],
            event_handler=mock_handler,
        )
        await service.stop()
        mock_consumer.commit.assert_awaited_once()
        mock_consumer.disconnect.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_process_one_no_messages(self, mock_consumer, mock_handler):
        service = ConsumerService(
            kafka_consumer=mock_consumer,
            topics=["product-events"],
            event_handler=mock_handler,
        )
        count = await service.process_one(timeout_ms=100)
        assert count == 0
        mock_consumer.commit.assert_not_called()

    @pytest.mark.asyncio
    async def test_process_one_with_messages(self, mock_consumer, mock_handler):
        from aiokafka import ConsumerRecord
        from aiokafka.structs import TopicPartition

        record = ConsumerRecord(
            topic="product-events",
            partition=0,
            offset=10,
            timestamp=0,
            timestamp_type=0,
            key=None,
            value=json.dumps(
                {
                    "event_id": "evt-001",
                    "event_type": "PRODUCT_CREATED",
                    "aggregate_id": "PRD-001",
                    "version": 1,
                }
            ).encode("utf-8"),
            headers=(),
            checksum=None,
            serialized_key_size=0,
            serialized_value_size=0,
        )

        tp = TopicPartition("product-events", 0)
        mock_consumer.poll.return_value = {tp: [record]}

        service = ConsumerService(
            kafka_consumer=mock_consumer,
            topics=["product-events"],
            event_handler=mock_handler,
        )
        count = await service.process_one(timeout_ms=100)
        assert count == 1
        mock_handler.assert_awaited_once()
        mock_consumer.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_process_one_handler_exception(
        self, mock_consumer, mock_handler
    ):
        from aiokafka import ConsumerRecord
        from aiokafka.structs import TopicPartition

        mock_handler.side_effect = Exception("handler error")

        record = ConsumerRecord(
            topic="product-events",
            partition=0,
            offset=10,
            timestamp=0,
            timestamp_type=0,
            key=None,
            value=json.dumps({"event_id": "evt-001"}).encode("utf-8"),
            headers=(),
            checksum=None,
            serialized_key_size=0,
            serialized_value_size=0,
        )
        tp = TopicPartition("product-events", 0)
        mock_consumer.poll.return_value = {tp: [record]}

        service = ConsumerService(
            kafka_consumer=mock_consumer,
            topics=["product-events"],
            event_handler=mock_handler,
        )
        count = await service.process_one(timeout_ms=100)
        assert count == 0
        mock_consumer.commit.assert_awaited_once()


class TestOffsetManager:
    def test_record_and_get(self):
        om = OffsetManager()
        om.record("events", 0, 10)
        om.record("events", 0, 5)
        assert om.get_last_committed("events", 0) == 10

    def test_get_nonexistent(self):
        om = OffsetManager()
        assert om.get_last_committed("unknown", 0) is None

    def test_reset(self):
        om = OffsetManager()
        om.record("events", 0, 10)
        om.reset()
        assert om.get_last_committed("events", 0) is None

    def test_offsets_property(self):
        om = OffsetManager()
        om.record("events", 0, 10)
        om.record("other", 1, 20)
        assert om.offsets == {"events:0": 10, "other:1": 20}
