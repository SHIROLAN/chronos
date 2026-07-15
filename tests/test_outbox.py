"""Tests for Outbox Pattern."""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.outbox.models import OutboxMessage, OutboxStatus
from app.outbox.repository import OutboxRepository
from app.outbox.service import OutboxService


class TestOutboxMessage:
    def test_message_creation(self):
        msg = OutboxMessage(
            aggregate_id="prod-1",
            event_type="ProductCreated",
            payload={"key": "value"},
            topic="product-events",
        )
        assert msg.status == OutboxStatus.PENDING
        assert msg.attempts == 0
        assert msg.aggregate_id == "prod-1"
        assert msg.event_type == "ProductCreated"
        assert msg.topic == "product-events"

    def test_message_with_correlation(self):
        msg = OutboxMessage(
            aggregate_id="prod-1",
            event_type="ProductCreated",
            payload={},
            topic="product-events",
            correlation_id="corr-123",
            user_id="user-1",
        )
        assert msg.correlation_id == "corr-123"
        assert msg.user_id == "user-1"

    def test_message_status_enum(self):
        assert OutboxStatus.PENDING == "PENDING"
        assert OutboxStatus.SENT == "SENT"
        assert OutboxStatus.FAILED == "FAILED"

    def test_message_serialization(self):
        msg = OutboxMessage(
            aggregate_id="prod-1",
            event_type="ProductCreated",
            payload={"data": 123},
            topic="product-events",
        )
        data = msg.model_dump()
        assert data["aggregate_id"] == "prod-1"
        assert data["status"] == "PENDING"
        restored = OutboxMessage(**data)
        assert restored.aggregate_id == msg.aggregate_id


class TestOutboxRepository:
    @pytest.mark.asyncio
    async def test_save(self):
        repo = OutboxRepository()
        msg = OutboxMessage(
            aggregate_id="prod-1",
            event_type="ProductCreated",
            payload={},
            topic="product-events",
        )
        with patch("app.outbox.repository.mongo_manager") as mock_mongo:
            mock_mongo.database.__getitem__ = MagicMock(
                return_value=AsyncMock(insert_one=AsyncMock())
            )
            result = await repo.save(msg)
            assert result == msg.id

    @pytest.mark.asyncio
    async def test_get_pending(self):
        repo = OutboxRepository()
        with patch("app.outbox.repository.mongo_manager") as mock_mongo:
            mock_cursor = AsyncMock()
            mock_cursor.to_list = AsyncMock(return_value=[])
            mock_col = MagicMock()
            mock_col.find.return_value.sort.return_value.limit.return_value = mock_cursor
            mock_mongo.database.__getitem__ = MagicMock(return_value=mock_col)
            result = await repo.get_pending()
            assert result == []

    @pytest.mark.asyncio
    async def test_mark_sent(self):
        repo = OutboxRepository()
        with patch("app.outbox.repository.mongo_manager") as mock_mongo:
            mock_col = AsyncMock(update_one=AsyncMock())
            mock_mongo.database.__getitem__ = MagicMock(return_value=mock_col)
            await repo.mark_sent("msg-1")
            mock_col.update_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_mark_failed(self):
        repo = OutboxRepository()
        with patch("app.outbox.repository.mongo_manager") as mock_mongo:
            mock_col = AsyncMock()
            mock_col.find_one_and_update = AsyncMock(
                return_value={"attempts": 3, "status": "PENDING"}
            )
            mock_col.update_one = AsyncMock()
            mock_mongo.database.__getitem__ = MagicMock(return_value=mock_col)
            result = await repo.mark_failed("msg-1", "timeout error")
            assert isinstance(result, OutboxStatus)

    @pytest.mark.asyncio
    async def test_mark_failed_max_attempts(self):
        repo = OutboxRepository()
        with patch("app.outbox.repository.mongo_manager") as mock_mongo:
            mock_col = AsyncMock()
            mock_col.find_one_and_update = AsyncMock(
                return_value={"attempts": 5, "status": "PENDING"}
            )
            mock_col.update_one = AsyncMock()
            mock_mongo.database.__getitem__ = MagicMock(return_value=mock_col)
            result = await repo.mark_failed("msg-1", "error", max_attempts=5)
            assert result == OutboxStatus.FAILED

    @pytest.mark.asyncio
    async def test_get_stats(self):
        repo = OutboxRepository()
        with patch("app.outbox.repository.mongo_manager") as mock_mongo:
            mock_col = AsyncMock()
            mock_col.aggregate = MagicMock(return_value=AsyncMock(
                to_list=AsyncMock(return_value=[
                    {"_id": "PENDING", "count": 5},
                    {"_id": "SENT", "count": 10},
                ])
            ))
            mock_mongo.database.__getitem__ = MagicMock(return_value=mock_col)
            stats = await repo.get_stats()
            assert stats["pending"] == 5
            assert stats["sent"] == 10
            assert stats["total"] == 15


class TestOutboxService:
    @pytest.mark.asyncio
    async def test_store_event(self):
        mock_repo = AsyncMock()
        mock_repo.save = AsyncMock(return_value="msg-123")
        service = OutboxService(repository=mock_repo)

        mock_event = MagicMock()
        mock_event.to_dict.return_value = {"event_id": "e1"}
        mock_event.event_type = "ProductCreated"
        mock_event.aggregate_id = "prod-1"

        msg_id = await service.store_event(mock_event)
        assert msg_id == "msg-123"
        mock_repo.save.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_pending(self):
        mock_repo = AsyncMock()
        mock_repo.get_pending = AsyncMock(return_value=[])
        service = OutboxService(repository=mock_repo)
        result = await service.get_pending()
        assert result == []

    @pytest.mark.asyncio
    async def test_mark_sent(self):
        mock_repo = AsyncMock()
        service = OutboxService(repository=mock_repo)
        await service.mark_sent("msg-1")
        mock_repo.mark_sent.assert_called_once_with("msg-1")

    @pytest.mark.asyncio
    async def test_mark_failed(self):
        mock_repo = AsyncMock()
        service = OutboxService(repository=mock_repo)
        await service.mark_failed("msg-1", "error", 5)
        mock_repo.mark_failed.assert_called_once_with("msg-1", "error", 5)

    @pytest.mark.asyncio
    async def test_get_stats(self):
        mock_repo = AsyncMock()
        mock_repo.get_stats = AsyncMock(return_value={"pending": 0, "sent": 0, "failed": 0, "total": 0})
        service = OutboxService(repository=mock_repo)
        stats = await service.get_stats()
        assert stats["total"] == 0

    @pytest.mark.asyncio
    async def test_cleanup_old(self):
        mock_repo = AsyncMock()
        mock_repo.cleanup_old = AsyncMock(return_value=3)
        service = OutboxService(repository=mock_repo)
        deleted = await service.cleanup_old(7)
        assert deleted == 3

    @pytest.mark.asyncio
    async def test_store_raw(self):
        mock_repo = AsyncMock()
        mock_repo.save = AsyncMock(return_value="msg-raw")
        service = OutboxService(repository=mock_repo)
        msg_id = await service.store_raw(
            payload={"data": 1},
            topic="test-topic",
            event_type="TestEvent",
            aggregate_id="agg-1",
        )
        assert msg_id == "msg-raw"
