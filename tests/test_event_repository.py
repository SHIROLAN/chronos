from unittest.mock import AsyncMock, MagicMock

import pytest

from app.repositories.event_repository import EventRepository


@pytest.fixture
def repo():
    return EventRepository()


@pytest.fixture
def mock_events():
    return MagicMock()


@pytest.fixture
def mock_failed():
    return AsyncMock()


@pytest.fixture
def mock_cursor():
    cursor = MagicMock()
    cursor.sort.return_value = cursor
    cursor.skip.return_value = cursor
    cursor.limit.return_value = cursor
    cursor.__aiter__.return_value = iter([])
    return cursor


@pytest.fixture
def repo_with_mocks(repo, mock_events, mock_failed):
    repo._events = mock_events
    repo._failed_events = mock_failed
    return repo


@pytest.mark.asyncio
async def test_save_event(repo_with_mocks, mock_events):
    mock_events.insert_one = AsyncMock()
    result = await repo_with_mocks.save_event(
        {"event_id": "evt-001", "event_type": "TEST"}, partition=0, offset=10
    )
    assert result is True
    mock_events.insert_one.assert_awaited_once()
    args, _ = mock_events.insert_one.await_args
    assert args[0]["event_id"] == "evt-001"
    assert args[0]["partition"] == 0
    assert args[0]["offset"] == 10
    assert "processed_at" in args[0]


@pytest.mark.asyncio
async def test_save_event_failure(repo_with_mocks, mock_events):
    mock_events.insert_one = AsyncMock(side_effect=Exception("DB error"))
    result = await repo_with_mocks.save_event(
        {"event_id": "evt-001"}, partition=0, offset=10
    )
    assert result is False


@pytest.mark.asyncio
async def test_exists_true(repo_with_mocks, mock_events):
    mock_events.count_documents = AsyncMock(return_value=1)
    assert await repo_with_mocks.exists("evt-001") is True


@pytest.mark.asyncio
async def test_exists_false(repo_with_mocks, mock_events):
    mock_events.count_documents = AsyncMock(return_value=0)
    assert await repo_with_mocks.exists("evt-001") is False


@pytest.mark.asyncio
async def test_get_event(repo_with_mocks, mock_events):
    mock_events.find_one = AsyncMock(
        return_value={"_id": "abc123", "event_id": "evt-001"}
    )
    event = await repo_with_mocks.get_event("evt-001")
    assert event["event_id"] == "evt-001"
    assert event["_id"] == "abc123"


@pytest.mark.asyncio
async def test_get_event_not_found(repo_with_mocks, mock_events):
    mock_events.find_one = AsyncMock(return_value=None)
    event = await repo_with_mocks.get_event("evt-999")
    assert event is None


@pytest.mark.asyncio
async def test_get_events_pagination(repo_with_mocks, mock_events, mock_cursor):
    mock_cursor.__aiter__.return_value = iter([
        {"_id": "1", "event_id": "evt-001"},
        {"_id": "2", "event_id": "evt-002"},
    ])
    mock_events.find.return_value = mock_cursor
    mock_events.count_documents = AsyncMock(return_value=25)

    result = await repo_with_mocks.get_events(page=1, limit=10)
    assert result["total"] == 25
    assert len(result["items"]) == 2
    assert result["page"] == 1
    assert result["limit"] == 10
    assert result["pages"] == 3


@pytest.mark.asyncio
async def test_get_events_by_aggregate(repo_with_mocks, mock_events, mock_cursor):
    mock_cursor.__aiter__.return_value = iter([
        {"_id": "1", "event_id": "evt-001", "aggregate_id": "PRD-001", "version": 1},
        {"_id": "2", "event_id": "evt-002", "aggregate_id": "PRD-001", "version": 2},
    ])
    mock_events.find.return_value = mock_cursor

    events = await repo_with_mocks.get_events_by_aggregate("PRD-001")
    assert len(events) == 2
    assert events[0]["version"] == 1
    assert events[1]["version"] == 2


@pytest.mark.asyncio
async def test_count(repo_with_mocks, mock_events):
    mock_events.count_documents = AsyncMock(return_value=42)
    assert await repo_with_mocks.count() == 42


@pytest.mark.asyncio
async def test_latest_version(repo_with_mocks, mock_events):
    mock_cursor = MagicMock()
    mock_cursor.sort.return_value = mock_cursor
    mock_cursor.limit.return_value = mock_cursor
    mock_cursor.to_list = AsyncMock(return_value=[{"version": 5}])
    mock_events.find.return_value = mock_cursor

    assert await repo_with_mocks.latest_version("PRD-001") == 5


@pytest.mark.asyncio
async def test_latest_version_empty(repo_with_mocks, mock_events):
    mock_cursor = MagicMock()
    mock_cursor.sort.return_value = mock_cursor
    mock_cursor.limit.return_value = mock_cursor
    mock_cursor.to_list = AsyncMock(return_value=[])
    mock_events.find.return_value = mock_cursor

    assert await repo_with_mocks.latest_version("PRD-999") == 0


@pytest.mark.asyncio
async def test_save_failed_event(repo_with_mocks, mock_failed):
    mock_failed.insert_one = AsyncMock()
    await repo_with_mocks.save_failed_event(
        {"event_id": "evt-001"}, reason="validation error"
    )
    mock_failed.insert_one.assert_awaited_once()
