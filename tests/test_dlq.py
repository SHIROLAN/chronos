from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.dlq.dlq_publisher import DLQPublisher


@pytest.fixture
def dlq():
    return DLQPublisher()


@pytest.mark.asyncio
async def test_publish_saves_to_failed_events(dlq):
    mock_failed = AsyncMock()
    mock_failed.insert_one = AsyncMock()
    mock_db = MagicMock()
    mock_db.__getitem__.return_value = mock_failed

    with patch("app.dlq.dlq_publisher.mongo_manager") as mm:
        mm.database = mock_db
        await dlq.publish(
            {"event_id": "evt-001"},
            reason="Validation error",
            stacktrace="traceback...",
        )
        mock_failed.insert_one.assert_awaited_once()
        args, _ = mock_failed.insert_one.await_args
        assert args[0]["event"]["event_id"] == "evt-001"
        assert args[0]["reason"] == "Validation error"
        assert args[0]["stacktrace"] == "traceback..."
        assert "failed_at" in args[0]


@pytest.mark.asyncio
async def test_publish_handles_db_error_gracefully(dlq):
    mock_failed = AsyncMock()
    mock_failed.insert_one.side_effect = Exception("DB error")
    mock_db = MagicMock()
    mock_db.__getitem__.return_value = mock_failed

    with patch("app.dlq.dlq_publisher.mongo_manager") as mm:
        mm.database = mock_db
        await dlq.publish({"event_id": "evt-001"}, reason="error")
