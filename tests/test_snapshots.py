import time

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.snapshots.snapshot_config import SnapshotConfig
from app.snapshots.snapshot_serializer import SnapshotSerializer
from app.snapshots.snapshot_builder import SnapshotBuilder
from app.snapshots.snapshot_engine import SnapshotEngine
from app.snapshots.snapshot_service import SnapshotService
from app.repositories.snapshot_repository import SnapshotRepository
from app.repositories.replay_repository import ReplayRepository
from app.repositories.event_repository import EventRepository
from app.replay.product_aggregate import ProductAggregate
from app.replay.replay_engine import ReplayEngine
from app.replay.replay_statistics import ReplayStatistics


def _created_event(
    product_id: str = "PRD-0001",
    version: int = 1,
    name: str = "Laptop",
    price: float = 100.0,
    stock: int = 20,
    category: str = "electronics",
) -> dict:
    return {
        "event_id": f"evt-{version}",
        "event_type": "PRODUCT_CREATED",
        "aggregate_type": "Product",
        "aggregate_id": product_id,
        "version": version,
        "timestamp": "2026-01-01T00:00:00+00:00",
        "payload": {
            "name": name,
            "description": "",
            "price": price,
            "stock": stock,
            "category": category,
            "status": "active",
        },
        "metadata": {},
        "correlation_id": "corr-001",
        "trace_id": "trace-001",
    }


def _updated_event(
    product_id: str = "PRD-0001",
    version: int = 2,
    before: dict | None = None,
    after: dict | None = None,
) -> dict:
    if before is None:
        before = {
            "name": "Laptop",
            "price": 100.0,
            "stock": 20,
        }
    if after is None:
        after = {"price": 90.0}
    return {
        "event_id": f"evt-{version}",
        "event_type": "PRODUCT_UPDATED",
        "aggregate_type": "Product",
        "aggregate_id": product_id,
        "version": version,
        "timestamp": "2026-01-01T01:00:00+00:00",
        "payload": {"before": before, "after": after},
        "metadata": {},
        "correlation_id": "corr-001",
        "trace_id": "trace-001",
    }


def _deleted_event(
    product_id: str = "PRD-0001",
    version: int = 4,
    before: dict | None = None,
) -> dict:
    if before is None:
        before = {
            "name": "Laptop",
            "price": 90.0,
            "stock": 15,
        }
    return {
        "event_id": f"evt-{version}",
        "event_type": "PRODUCT_DELETED",
        "aggregate_type": "Product",
        "aggregate_id": product_id,
        "version": version,
        "timestamp": "2026-01-01T03:00:00+00:00",
        "payload": {"before": before},
        "metadata": {},
        "correlation_id": "corr-001",
        "trace_id": "trace-001",
    }


class AsyncIteratorMock:
    def __init__(self, items):
        self._items = iter(items)

    def __aiter__(self):
        return self

    async def __anext__(self):
        try:
            return next(self._items)
        except StopIteration:
            raise StopAsyncIteration


class TestSnapshotConfig:
    def test_default_config(self):
        config = SnapshotConfig()
        assert config.INTERVAL == 5
        assert config.ENABLED is True
        assert config.VALIDATE_INTEGRITY is False

    def test_should_snapshot(self):
        config = SnapshotConfig(INTERVAL=5)
        assert config.should_snapshot is True

    def test_should_not_snapshot_when_disabled(self):
        config = SnapshotConfig(ENABLED=False)
        assert config.should_snapshot is False

    def test_should_not_snapshot_when_interval_zero(self):
        config = SnapshotConfig(INTERVAL=0)
        assert config.should_snapshot is False


class TestSnapshotSerializer:
    def test_serialize(self):
        serializer = SnapshotSerializer()
        state = {"name": "Laptop", "price": 100.0}
        result = serializer.serialize(state)
        assert isinstance(result, str)
        assert "Laptop" in result

    def test_hash_state(self):
        serializer = SnapshotSerializer()
        state = {"name": "Laptop", "price": 100.0}
        h1 = serializer.hash_state(state)
        h2 = serializer.hash_state(state)
        assert h1 == h2
        assert len(h1) == 64

    def test_hash_deterministic(self):
        serializer = SnapshotSerializer()
        state = {"name": "Laptop", "price": 100.0}
        h1 = serializer.hash_state(state)
        state2 = {"price": 100.0, "name": "Laptop"}
        h2 = serializer.hash_state(state2)
        assert h1 == h2

    def test_hash_differs_for_different_state(self):
        serializer = SnapshotSerializer()
        h1 = serializer.hash_state({"price": 100.0})
        h2 = serializer.hash_state({"price": 200.0})
        assert h1 != h2

    def test_to_json_safe(self):
        from datetime import datetime, timezone

        serializer = SnapshotSerializer()
        state = {
            "created_at": datetime(
                2026, 1, 1, tzinfo=timezone.utc
            ),
            "price": 100.0,
        }
        result = serializer.to_json_safe(state)
        assert isinstance(result, dict)
        assert isinstance(result["created_at"], str)


class TestSnapshotBuilder:
    def test_build(self):
        serializer = SnapshotSerializer()
        builder = SnapshotBuilder(serializer)
        agg = ProductAggregate(product_id="PRD-0001")
        agg.apply(_created_event())
        agg.apply(
            _updated_event(version=2, after={"price": 90.0})
        )

        snapshot = builder.build(
            aggregate_id="PRD-0001",
            aggregate=agg,
            version=2,
            event_count=2,
        )

        assert snapshot["aggregate_id"] == "PRD-0001"
        assert snapshot["aggregate_type"] == "Product"
        assert snapshot["version"] == 2
        assert snapshot["event_count"] == 2
        assert snapshot["state"]["price"] == 90.0
        assert len(snapshot["state_hash"]) == 64
        assert snapshot["snapshot_size"] > 0


class TestSnapshotRepository:
    @pytest.mark.asyncio
    async def test_get_latest_snapshot(self):
        repo = SnapshotRepository()
        mock_collection = MagicMock()
        mock_cursor = MagicMock()
        mock_collection.find.return_value = mock_cursor
        mock_cursor.sort.return_value = mock_cursor
        mock_cursor.limit.return_value = mock_cursor
        mock_cursor.to_list = AsyncMock(
            return_value=[
                {
                    "snapshot_id": "snap-001",
                    "aggregate_id": "PRD-0001",
                    "version": 50,
                    "state": {"name": "Laptop"},
                }
            ]
        )
        repo._snapshots = mock_collection

        result = await repo.get_latest_snapshot(
            "PRD-0001"
        )
        assert result is not None
        assert result["version"] == 50
        assert "_id" not in result

    @pytest.mark.asyncio
    async def test_get_latest_snapshot_empty(self):
        repo = SnapshotRepository()
        mock_collection = MagicMock()
        mock_cursor = MagicMock()
        mock_collection.find.return_value = mock_cursor
        mock_cursor.sort.return_value = mock_cursor
        mock_cursor.limit.return_value = mock_cursor
        mock_cursor.to_list = AsyncMock(return_value=[])
        repo._snapshots = mock_collection

        result = await repo.get_latest_snapshot(
            "PRD-0001"
        )
        assert result is None

    @pytest.mark.asyncio
    async def test_get_snapshot_at_or_before(self):
        repo = SnapshotRepository()
        mock_collection = MagicMock()
        mock_cursor = MagicMock()
        mock_collection.find.return_value = mock_cursor
        mock_cursor.sort.return_value = mock_cursor
        mock_cursor.limit.return_value = mock_cursor
        mock_cursor.to_list = AsyncMock(
            return_value=[
                {
                    "snapshot_id": "snap-002",
                    "aggregate_id": "PRD-0001",
                    "version": 50,
                    "state": {"name": "Laptop"},
                }
            ]
        )
        repo._snapshots = mock_collection

        result = await repo.get_snapshot_at_or_before(
            "PRD-0001", 75
        )
        assert result is not None
        assert result["version"] == 50

    @pytest.mark.asyncio
    async def test_latest_version(self):
        repo = SnapshotRepository()
        mock_collection = MagicMock()
        mock_cursor = MagicMock()
        mock_collection.find.return_value = mock_cursor
        mock_cursor.sort.return_value = mock_cursor
        mock_cursor.limit.return_value = mock_cursor
        mock_cursor.to_list = AsyncMock(
            return_value=[{"version": 100}]
        )
        repo._snapshots = mock_collection

        result = await repo.latest_version("PRD-0001")
        assert result == 100

    @pytest.mark.asyncio
    async def test_latest_version_empty(self):
        repo = SnapshotRepository()
        mock_collection = MagicMock()
        mock_cursor = MagicMock()
        mock_collection.find.return_value = mock_cursor
        mock_cursor.sort.return_value = mock_cursor
        mock_cursor.limit.return_value = mock_cursor
        mock_cursor.to_list = AsyncMock(return_value=[])
        repo._snapshots = mock_collection

        result = await repo.latest_version("PRD-0001")
        assert result is None


class TestSnapshotEngine:
    def test_should_snapshot_at_interval(self):
        engine = SnapshotEngine(
            snapshot_repository=MagicMock(),
            replay_repository=MagicMock(),
            event_repository=MagicMock(),
        )
        assert engine.should_snapshot(10) is True
        assert engine.should_snapshot(5) is True
        assert engine.should_snapshot(7) is False
        assert engine.should_snapshot(0) is False

    @pytest.mark.asyncio
    async def test_create_snapshot(self):
        mock_snapshot_repo = AsyncMock(spec=SnapshotRepository)
        mock_replay_repo = AsyncMock(spec=ReplayRepository)
        mock_event_repo = AsyncMock(spec=EventRepository)

        saved_doc = {
            "snapshot_id": "snap-001",
            "aggregate_id": "PRD-0001",
            "version": 2,
            "state": {"price": 90.0, "name": "Laptop"},
            "state_hash": "abc123",
            "snapshot_size": 100,
            "created_at": "2026-01-01T00:00:00",
        }

        mock_snapshot_repo.get_latest_snapshot = AsyncMock(
            return_value=None
        )
        mock_snapshot_repo.create_snapshot = AsyncMock(
            return_value=saved_doc
        )
        mock_replay_repo.all_events = AsyncMock(
            return_value=[
                _created_event(),
                _updated_event(
                    version=2, after={"price": 90.0}
                ),
            ]
        )

        engine = SnapshotEngine(
            snapshot_repository=mock_snapshot_repo,
            replay_repository=mock_replay_repo,
            event_repository=mock_event_repo,
        )

        result = await engine.create_snapshot("PRD-0001")
        assert result is not None
        assert result["version"] == 2
        assert result["state"]["price"] == 90.0
        mock_snapshot_repo.create_snapshot.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_snapshot_skip_when_up_to_date(
        self,
    ):
        mock_snapshot_repo = AsyncMock(spec=SnapshotRepository)
        mock_replay_repo = AsyncMock(spec=ReplayRepository)
        mock_event_repo = AsyncMock(spec=EventRepository)

        existing = {
            "version": 5,
            "state": {"name": "Laptop"},
        }
        mock_snapshot_repo.get_latest_snapshot = AsyncMock(
            return_value=existing
        )
        mock_replay_repo.all_events = AsyncMock(
            return_value=[
                _created_event(version=1),
                _updated_event(
                    version=2, after={"price": 90.0}
                ),
                _updated_event(
                    version=3, after={"stock": 15}
                ),
                _updated_event(
                    version=4, after={"price": 80.0}
                ),
                _updated_event(
                    version=5, after={"price": 70.0}
                ),
            ]
        )

        engine = SnapshotEngine(
            snapshot_repository=mock_snapshot_repo,
            replay_repository=mock_replay_repo,
            event_repository=mock_event_repo,
        )

        result = await engine.create_snapshot("PRD-0001")
        assert result is not None
        assert result["version"] == 5
        mock_snapshot_repo.create_snapshot.assert_not_called()


class TestReplayEngineWithSnapshots:
    @pytest.mark.asyncio
    async def test_replay_uses_snapshot(self):
        mock_snapshot_repo = AsyncMock()
        mock_replay_repo = AsyncMock()

        mock_snapshot_repo.get_latest_snapshot = AsyncMock(
            return_value=None
        )
        mock_snapshot_repo.get_snapshot_at_or_before = AsyncMock(
            return_value={
                "aggregate_id": "PRD-0001",
                "version": 5,
                "state": {
                    "product_id": "PRD-0001",
                    "name": "Laptop",
                    "price": 90.0,
                    "stock": 15,
                    "category": "electronics",
                    "status": "active",
                    "deleted": False,
                    "version": 5,
                },
            }
        )

        remaining_events = [
            _updated_event(
                version=6,
                before={
                    "name": "Laptop",
                    "price": 90.0,
                    "stock": 15,
                },
                after={"price": 80.0},
            ),
        ]
        mock_replay_repo.events_after_version = AsyncMock(
            return_value=remaining_events
        )
        mock_replay_repo.all_events = AsyncMock(
            return_value=remaining_events
        )

        engine = ReplayEngine(
            repository=mock_replay_repo,
            snapshot_repository=mock_snapshot_repo,
        )

        agg, stats = await engine.replay_to_version(
            "PRD-0001", 6
        )
        assert stats.snapshot_used is True
        assert stats.snapshot_version == 5
        assert agg.current_state()["price"] == 80.0

    @pytest.mark.asyncio
    async def test_replay_without_snapshot(self):
        mock_snapshot_repo = AsyncMock()
        mock_replay_repo = AsyncMock()

        mock_snapshot_repo.get_latest_snapshot = AsyncMock(
            return_value=None
        )
        mock_snapshot_repo.get_snapshot_at_or_before = AsyncMock(
            return_value=None
        )
        events = [
            _created_event(),
            _updated_event(
                version=2, after={"price": 90.0}
            ),
        ]
        mock_replay_repo.events_until_version = AsyncMock(
            return_value=events
        )
        mock_replay_repo.all_events = AsyncMock(
            return_value=events
        )

        engine = ReplayEngine(
            repository=mock_replay_repo,
            snapshot_repository=mock_snapshot_repo,
        )

        agg, stats = await engine.replay_to_version(
            "PRD-0001", 2
        )
        assert stats.snapshot_used is False
        assert agg.current_state()["price"] == 90.0


class TestSnapshotService:
    @pytest.mark.asyncio
    async def test_create_manual_snapshot(self):
        mock_engine = AsyncMock()
        mock_engine.create_snapshot = AsyncMock(
            return_value={
                "snapshot_id": "snap-001",
                "aggregate_id": "PRD-0001",
                "version": 50,
                "state_hash": "abc123",
                "snapshot_size": 1024,
            }
        )

        service = SnapshotService(
            snapshot_engine=mock_engine
        )
        result = await service.create_manual_snapshot(
            "PRD-0001"
        )
        assert result["status"] == "created"
        assert result["version"] == 50

    @pytest.mark.asyncio
    async def test_get_latest_snapshot(self):
        mock_repo = AsyncMock()
        mock_repo.get_latest_snapshot = AsyncMock(
            return_value={
                "snapshot_id": "snap-001",
                "aggregate_id": "PRD-0001",
                "version": 50,
                "created_at": "2026-01-01T00:00:00",
                "event_count": 50,
                "state_hash": "abc123",
                "snapshot_size": 1024,
            }
        )
        mock_engine = AsyncMock()
        mock_engine._snapshot_repo = mock_repo

        service = SnapshotService(
            snapshot_engine=mock_engine
        )
        result = await service.get_latest_snapshot(
            "PRD-0001"
        )
        assert result is not None
        assert result["version"] == 50


class TestSnapshotAPI:
    def test_create_snapshot(self, client):
        mock_service = AsyncMock()
        mock_service.create_manual_snapshot = AsyncMock(
            return_value={
                "status": "created",
                "snapshot_id": "snap-001",
                "aggregate_id": "PRD-0001",
                "version": 50,
                "state_hash": "abc123",
                "snapshot_size": 1024,
            }
        )
        client.app.dependency_overrides[
            get_snapshot_service_dep
        ] = lambda: mock_service
        resp = client.post("/api/v1/snapshots/PRD-0001")
        assert resp.status_code == 201
        data = resp.json()
        assert data["status"] == "created"
        assert data["version"] == 50

    def test_get_latest_snapshot(self, client):
        mock_service = AsyncMock()
        mock_service.get_latest_snapshot = AsyncMock(
            return_value={
                "snapshot_id": "snap-001",
                "aggregate_id": "PRD-0001",
                "version": 50,
                "created_at": "2026-01-01T00:00:00",
                "event_count": 50,
                "state_hash": "abc123",
                "snapshot_size": 1024,
            }
        )
        client.app.dependency_overrides[
            get_snapshot_service_dep
        ] = lambda: mock_service
        resp = client.get("/api/v1/snapshots/PRD-0001")
        assert resp.status_code == 200
        data = resp.json()
        assert data["version"] == 50

    def test_get_latest_snapshot_not_found(self, client):
        mock_service = AsyncMock()
        mock_service.get_latest_snapshot = AsyncMock(
            return_value=None
        )
        client.app.dependency_overrides[
            get_snapshot_service_dep
        ] = lambda: mock_service
        resp = client.get("/api/v1/snapshots/PRD-9999")
        assert resp.status_code == 404

    def test_get_snapshot_history(self, client):
        mock_service = AsyncMock()
        mock_service.get_snapshot_history = AsyncMock(
            return_value=[
                {
                    "snapshot_id": "snap-001",
                    "version": 100,
                    "created_at": "2026-01-01T00:00:00",
                    "event_count": 100,
                    "state_hash": "abc",
                    "snapshot_size": 2048,
                },
                {
                    "snapshot_id": "snap-002",
                    "version": 50,
                    "created_at": "2026-01-01T00:00:00",
                    "event_count": 50,
                    "state_hash": "def",
                    "snapshot_size": 1024,
                },
            ]
        )
        client.app.dependency_overrides[
            get_snapshot_service_dep
        ] = lambda: mock_service
        resp = client.get(
            "/api/v1/snapshots/PRD-0001/history"
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 2
        assert data[0]["version"] == 100

    def test_get_snapshot_statistics(self, client):
        mock_service = AsyncMock()
        mock_service.get_statistics = AsyncMock(
            return_value={
                "total_snapshots": 21,
                "average_snapshot_size": "7.0 KB",
                "largest_snapshot": "12.0 KB",
                "average_replay_events": 13,
            }
        )
        client.app.dependency_overrides[
            get_snapshot_service_dep
        ] = lambda: mock_service
        resp = client.get("/api/v1/snapshots/stats")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_snapshots"] == 21


from app.core.dependencies import (
    get_snapshot_service as get_snapshot_service_dep,
)


class TestReplayStatistics:
    def test_statistics_with_snapshot_fields(self):
        stats = ReplayStatistics(
            version=100,
            events_processed=10,
            replay_time_ms=5.0,
            reconstructed=True,
            snapshot_used=True,
            snapshot_version=90,
            speed_improvement="10x",
        )
        assert stats.snapshot_used is True
        assert stats.snapshot_version == 90
        assert stats.speed_improvement == "10x"

    def test_statistics_defaults(self):
        stats = ReplayStatistics()
        assert stats.snapshot_used is False
        assert stats.snapshot_version == 0
        assert stats.speed_improvement == ""


class TestReplayRepository:
    @pytest.mark.asyncio
    async def test_events_after_version(self):
        repo = ReplayRepository()
        docs = [
            {
                "_id": "1",
                "event_id": "e6",
                "version": 6,
                "aggregate_id": "PRD-0001",
            },
            {
                "_id": "2",
                "event_id": "e7",
                "version": 7,
                "aggregate_id": "PRD-0001",
            },
        ]
        mock_collection = MagicMock()
        mock_cursor = MagicMock()
        mock_collection.find.return_value = mock_cursor
        mock_cursor.sort.return_value = mock_cursor
        mock_cursor.__aiter__ = lambda self: AsyncIteratorMock(
            docs
        )
        repo._events = mock_collection

        result = await repo.events_after_version(
            "PRD-0001", 5
        )
        assert len(result) == 2
        assert result[0]["version"] == 6
        mock_collection.find.assert_called_once_with(
            {
                "aggregate_id": "PRD-0001",
                "version": {"$gt": 5},
            }
        )


class TestSnapshotBenchmark:
    def test_snapshot_speed_comparison(self):
        events_2000 = [_created_event(version=1)]
        for i in range(2, 2001):
            events_2000.append(
                _updated_event(
                    version=i,
                    after={"price": 100.0 + i},
                )
            )

        start_slow = time.monotonic()
        agg = ProductAggregate(product_id="PRD-0001")
        agg.replay(events_2000)
        slow_time = (
            (time.monotonic() - start_slow) * 1000
        )

        snapshot_state = agg.current_state()

        start_fast = time.monotonic()
        agg2 = ProductAggregate(product_id="PRD-0001")
        agg2._state = dict(snapshot_state)
        agg2._version = 2000
        fast_time = (
            (time.monotonic() - start_fast) * 1000
        )

        ratio = (
            slow_time / fast_time
            if fast_time > 0
            else float("inf")
        )
        assert ratio >= 1.0
