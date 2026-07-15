from unittest.mock import AsyncMock, MagicMock

import pytest

from app.handlers.product_event_handler import ProductEventHandler


@pytest.fixture
def mock_repo():
    repo = MagicMock()
    repo.save_event = AsyncMock(return_value=True)
    repo.exists = AsyncMock(return_value=False)
    return repo


@pytest.fixture
def mock_validator():
    validator = MagicMock()
    validator.validate = MagicMock()
    return validator


@pytest.fixture
def mock_dlq():
    dlq = MagicMock()
    dlq.publish = AsyncMock()
    return dlq


@pytest.fixture
def mock_retry():
    retry = MagicMock()
    retry.execute = AsyncMock()
    return retry


@pytest.fixture
def handler(mock_repo, mock_validator, mock_dlq, mock_retry):
    return ProductEventHandler(
        event_repository=mock_repo,
        event_validator=mock_validator,
        dlq_publisher=mock_dlq,
        retry_policy=mock_retry,
    )


class TestProductEventHandler:
    @pytest.mark.asyncio
    async def test_handle_valid_event(self, handler, mock_repo, mock_retry):
        mock_retry.execute.return_value = True
        event = {
            "event_id": "evt-001",
            "event_type": "PRODUCT_CREATED",
            "aggregate_id": "PRD-001",
            "version": 1,
        }
        result = await handler.handle(event, partition=0, offset=10)
        assert result is True
        mock_retry.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_handle_duplicate_event(self, handler, mock_repo):
        mock_repo.exists.return_value = True
        event = {
            "event_id": "evt-001",
            "event_type": "PRODUCT_CREATED",
            "aggregate_id": "PRD-001",
            "version": 1,
        }
        result = await handler.handle(event, partition=0, offset=10)
        assert result is True
        mock_repo.save_event.assert_not_called()

    @pytest.mark.asyncio
    async def test_handle_validation_failure(self, handler, mock_validator, mock_dlq):
        from app.exceptions import EventValidationError

        mock_validator.validate.side_effect = EventValidationError(
            "Invalid event", errors=["event_id is required"]
        )
        event = {"event_type": "INVALID"}
        result = await handler.handle(event, partition=0, offset=10)
        assert result is False
        mock_dlq.publish.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_handle_persistence_failure(
        self, handler, mock_retry, mock_dlq
    ):
        mock_retry.execute.side_effect = RuntimeError("persistence failed")
        event = {
            "event_id": "evt-001",
            "event_type": "PRODUCT_CREATED",
            "aggregate_id": "PRD-001",
            "version": 1,
        }
        result = await handler.handle(event, partition=0, offset=10)
        assert result is False
        mock_dlq.publish.assert_awaited_once()
