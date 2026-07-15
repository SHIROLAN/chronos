from unittest.mock import AsyncMock, MagicMock

import pytest

from app.replay.aggregate import AggregateRoot
from app.replay.diff_service import DiffService
from app.replay.event_applier import EventApplier
from app.replay.product_aggregate import ProductAggregate
from app.replay.replay_engine import ReplayEngine
from app.replay.replay_service import ReplayService
from app.replay.replay_statistics import ReplayStatistics
from app.replay.state_builder import StateBuilder
from app.repositories.replay_repository import ReplayRepository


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
        before = {"name": "Laptop", "price": 100.0, "stock": 20}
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
        before = {"name": "Laptop", "price": 90.0, "stock": 15}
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


class TestProductAggregate:
    def test_apply_created(self):
        agg = ProductAggregate(product_id="PRD-0001")
        agg.apply(_created_event())
        state = agg.current_state()
        assert state["name"] == "Laptop"
        assert state["price"] == 100.0
        assert state["stock"] == 20
        assert state["deleted"] is False
        assert state["version"] == 1

    def test_apply_updated(self):
        agg = ProductAggregate(product_id="PRD-0001")
        agg.apply(_created_event())
        agg.apply(
            _updated_event(
                before={"name": "Laptop", "price": 100.0, "stock": 20, "category": "electronics", "status": "active"},
                after={"price": 90.0},
            )
        )
        state = agg.current_state()
        assert state["price"] == 90.0
        assert state["name"] == "Laptop"
        assert state["version"] == 2

    def test_apply_deleted(self):
        agg = ProductAggregate(product_id="PRD-0001")
        agg.apply(_created_event())
        agg.apply(_updated_event(version=2))
        agg.apply(_updated_event(version=3, after={"stock": 15}))
        agg.apply(_deleted_event(version=4))
        state = agg.current_state()
        assert state["deleted"] is True
        assert state["version"] == 4

    def test_replay_reconstructs_full_lifecycle(self):
        agg = ProductAggregate(product_id="PRD-0001")
        events = [
            _created_event(),
            _updated_event(version=2, after={"price": 90.0}),
            _updated_event(version=3, after={"stock": 15}),
            _deleted_event(version=4),
        ]
        agg.replay(events)
        state = agg.current_state()
        assert state["deleted"] is True
        assert state["price"] == 90.0
        assert state["stock"] == 15
        assert state["version"] == 4

    def test_replay_version_2(self):
        agg = ProductAggregate(product_id="PRD-0001")
        events = [
            _created_event(),
            _updated_event(version=2, after={"price": 90.0}),
            _updated_event(version=3, after={"stock": 15}),
            _deleted_event(version=4),
        ]
        agg.replay([e for e in events if e["version"] <= 2])
        state = agg.current_state()
        assert state["price"] == 90.0
        assert state["stock"] == 20
        assert state["deleted"] is False
        assert state["version"] == 2

    def test_replay_version_3(self):
        agg = ProductAggregate(product_id="PRD-0001")
        events = [
            _created_event(),
            _updated_event(version=2, after={"price": 90.0}),
            _updated_event(version=3, after={"stock": 15}),
            _deleted_event(version=4),
        ]
        agg.replay([e for e in events if e["version"] <= 3])
        state = agg.current_state()
        assert state["price"] == 90.0
        assert state["stock"] == 15
        assert state["deleted"] is False

    def test_reset(self):
        agg = ProductAggregate(product_id="PRD-0001")
        agg.apply(_created_event())
        assert agg.version == 1
        agg.reset()
        assert agg.version == 0
        assert agg.current_state() == {"deleted": False, "version": 0}

    def test_empty_events(self):
        agg = ProductAggregate(product_id="PRD-0001")
        agg.replay([])
        state = agg.current_state()
        assert state["version"] == 0
        assert state["deleted"] is False

    def test_supported_event_types(self):
        agg = ProductAggregate(product_id="PRD-0001")
        assert "PRODUCT_CREATED" in agg.supported_event_types()
        assert "PRODUCT_UPDATED" in agg.supported_event_types()
        assert "PRODUCT_DELETED" in agg.supported_event_types()

    def test_immutability_preserved(self):
        original_payload = {"name": "Laptop", "price": 100.0, "stock": 20}
        agg = ProductAggregate(product_id="PRD-0001")
        agg.apply(_created_event())
        assert agg.current_state()["name"] == original_payload["name"]


class TestAggregateRoot:
    def test_cannot_instantiate_directly(self):
        with pytest.raises(TypeError):
            AggregateRoot(aggregate_id="PRD-0001")

    def test_aggregate_id_property(self):
        agg = ProductAggregate(product_id="PRD-0001")
        assert agg.aggregate_id == "PRD-0001"

    def test_deleted_property(self):
        agg = ProductAggregate(product_id="PRD-0001")
        assert agg.deleted is False


class TestEventApplier:
    def test_apply_created(self):
        agg = ProductAggregate(product_id="PRD-0001")
        applier = EventApplier(agg)
        applier.apply(_created_event())
        assert agg.current_state()["name"] == "Laptop"

    def test_apply_updated(self):
        agg = ProductAggregate(product_id="PRD-0001")
        applier = EventApplier(agg)
        applier.apply(_created_event())
        applier.apply(_updated_event(version=2, after={"price": 90.0}))
        assert agg.current_state()["price"] == 90.0

    def test_apply_deleted(self):
        agg = ProductAggregate(product_id="PRD-0001")
        applier = EventApplier(agg)
        applier.apply(_created_event())
        applier.apply(_deleted_event())
        assert agg.deleted is True

    def test_unknown_event_type_ignored(self):
        agg = ProductAggregate(product_id="PRD-0001")
        applier = EventApplier(agg)
        applier.apply({"event_type": "UNKNOWN", "version": 1, "payload": {}})
        assert agg.version == 0


class TestStateBuilder:
    def test_build_with_events(self):
        builder = StateBuilder()
        events = [_created_event(), _updated_event(version=2, after={"price": 90.0})]
        agg = builder.build("PRD-0001", events)
        state = agg.current_state()
        assert state["price"] == 90.0
        assert state["version"] == 2

    def test_build_with_version_limit(self):
        builder = StateBuilder()
        events = [
            _created_event(),
            _updated_event(version=2, after={"price": 90.0}),
            _updated_event(version=3, after={"stock": 15}),
        ]
        agg = builder.build("PRD-0001", events, up_to_version=2)
        state = agg.current_state()
        assert state["price"] == 90.0
        assert state["stock"] == 20
        assert state["version"] == 2

    def test_build_empty_events(self):
        builder = StateBuilder()
        agg = builder.build("PRD-0001", [])
        assert agg.current_state()["version"] == 0

    def test_build_until_timestamp(self):
        builder = StateBuilder()
        events = [
            _created_event(),
            _updated_event(version=2, after={"price": 90.0}),
            {
                **_updated_event(version=3, after={"stock": 15}),
                "timestamp": "2026-01-01T02:00:00+00:00",
            },
        ]
        agg = builder.build_until_timestamp("PRD-0001", events, "2026-01-01T01:00:00+00:00")
        state = agg.current_state()
        assert state["price"] == 90.0
        assert state["stock"] == 20


class TestDiffService:
    def test_compute_diff(self):
        service = DiffService()
        state_a = {"name": "Laptop", "price": 100.0, "version": 1}
        state_b = {"name": "Laptop", "price": 90.0, "version": 2}
        result = service.compute(state_a, state_b, ["price"])
        assert result["version_a"] == 1
        assert result["version_b"] == 2
        assert "price" in result["changed_fields"]
        assert result["changes"]["price"]["before"] == 100.0
        assert result["changes"]["price"]["after"] == 90.0

    def test_compute_no_changes(self):
        service = DiffService()
        state_a = {"name": "Laptop", "price": 100.0}
        state_b = {"name": "Laptop", "price": 100.0}
        result = service.compute(state_a, state_b, [])
        assert result["changed_fields"] == []


class TestReplayStatistics:
    def test_statistics_model(self):
        stats = ReplayStatistics(version=5, events_processed=5, replay_time_ms=12.5, reconstructed=True)
        assert stats.version == 5
        assert stats.events_processed == 5
        assert stats.replay_time_ms == 12.5
        assert stats.reconstructed is True

    def test_statistics_defaults(self):
        stats = ReplayStatistics()
        assert stats.version == 0
        assert stats.events_processed == 0
        assert stats.replay_time_ms == 0.0
        assert stats.reconstructed is False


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


class TestReplayRepository:
    @pytest.mark.asyncio
    async def test_all_events(self):
        repo = ReplayRepository()
        docs = [
            {"_id": "1", "event_id": "e1", "version": 1, "aggregate_id": "PRD-0001"},
            {"_id": "2", "event_id": "e2", "version": 2, "aggregate_id": "PRD-0001"},
        ]
        mock_collection = MagicMock()
        mock_cursor = MagicMock()
        mock_collection.find.return_value = mock_cursor
        mock_cursor.sort.return_value = mock_cursor
        mock_cursor.__aiter__ = lambda self: AsyncIteratorMock(docs)
        repo._events = mock_collection

        result = await repo.all_events("PRD-0001")
        assert len(result) == 2
        assert "_id" not in result[0]
        mock_collection.find.assert_called_once_with({"aggregate_id": "PRD-0001"})

    @pytest.mark.asyncio
    async def test_latest_version(self):
        repo = ReplayRepository()
        mock_collection = MagicMock()
        mock_cursor = MagicMock()
        mock_collection.find.return_value = mock_cursor
        mock_cursor.sort.return_value = mock_cursor
        mock_cursor.limit.return_value = mock_cursor
        mock_cursor.to_list = AsyncMock(return_value=[{"version": 5}])
        repo._events = mock_collection

        result = await repo.latest_version("PRD-0001")
        assert result == 5
        mock_cursor.to_list.assert_called_once_with(length=1)

    @pytest.mark.asyncio
    async def test_latest_version_empty(self):
        repo = ReplayRepository()
        mock_collection = MagicMock()
        mock_cursor = MagicMock()
        mock_collection.find.return_value = mock_cursor
        mock_cursor.sort.return_value = mock_cursor
        mock_cursor.limit.return_value = mock_cursor
        mock_cursor.to_list = AsyncMock(return_value=[])
        repo._events = mock_collection

        result = await repo.latest_version("PRD-0001")
        assert result == 0

    @pytest.mark.asyncio
    async def test_events_until_version(self):
        repo = ReplayRepository()
        docs = [
            {"_id": "1", "event_id": "e1", "version": 1, "aggregate_id": "PRD-0001"},
        ]
        mock_collection = MagicMock()
        mock_cursor = MagicMock()
        mock_collection.find.return_value = mock_cursor
        mock_cursor.sort.return_value = mock_cursor
        mock_cursor.__aiter__ = lambda self: AsyncIteratorMock(docs)
        repo._events = mock_collection

        result = await repo.events_until_version("PRD-0001", 1)
        assert len(result) == 1
        mock_collection.find.assert_called_once_with(
            {"aggregate_id": "PRD-0001", "version": {"$lte": 1}}
        )

    @pytest.mark.asyncio
    async def test_latest_event(self):
        repo = ReplayRepository()
        mock_collection = MagicMock()
        mock_cursor = MagicMock()
        mock_collection.find.return_value = mock_cursor
        mock_cursor.sort.return_value = mock_cursor
        mock_cursor.limit.return_value = mock_cursor
        mock_cursor.to_list = AsyncMock(
            return_value=[{"_id": "1", "event_id": "e1", "version": 1}]
        )
        repo._events = mock_collection

        result = await repo.latest_event("PRD-0001")
        assert result is not None
        assert result["event_id"] == "e1"
        assert "_id" not in result

    @pytest.mark.asyncio
    async def test_latest_event_empty(self):
        repo = ReplayRepository()
        mock_collection = MagicMock()
        mock_cursor = MagicMock()
        mock_collection.find.return_value = mock_cursor
        mock_cursor.sort.return_value = mock_cursor
        mock_cursor.limit.return_value = mock_cursor
        mock_cursor.to_list = AsyncMock(return_value=[])
        repo._events = mock_collection

        result = await repo.latest_event("PRD-0001")
        assert result is None


class TestReplayEngine:
    @pytest.mark.asyncio
    async def test_replay_all(self):
        mock_repo = AsyncMock(spec=ReplayRepository)
        mock_repo.all_events = AsyncMock(return_value=[
            _created_event(),
            _updated_event(version=2, after={"price": 90.0}),
        ])
        engine = ReplayEngine(repository=mock_repo)
        agg, stats = await engine.replay_all("PRD-0001")
        assert agg.current_state()["price"] == 90.0
        assert stats.events_processed == 2
        assert stats.reconstructed is True

    @pytest.mark.asyncio
    async def test_replay_to_version(self):
        mock_repo = AsyncMock(spec=ReplayRepository)
        mock_repo.events_until_version = AsyncMock(return_value=[
            _created_event(),
            _updated_event(version=2, after={"price": 90.0}),
        ])
        engine = ReplayEngine(repository=mock_repo)
        agg, stats = await engine.replay_to_version("PRD-0001", 2)
        assert agg.current_state()["price"] == 90.0
        assert stats.version == 2

    @pytest.mark.asyncio
    async def test_replay_to_timestamp(self):
        mock_repo = AsyncMock(spec=ReplayRepository)
        mock_repo.events_until_timestamp = AsyncMock(return_value=[
            _created_event(),
            _updated_event(version=2, after={"price": 90.0}),
        ])
        engine = ReplayEngine(repository=mock_repo)
        agg, stats = await engine.replay_to_timestamp("PRD-0001", "2026-01-01T01:00:00+00:00")
        assert agg.current_state()["price"] == 90.0

    @pytest.mark.asyncio
    async def test_compare_versions(self):
        mock_repo = AsyncMock(spec=ReplayRepository)
        mock_repo.events_until_version = AsyncMock(side_effect=[
            [_created_event()],
            [_created_event(), _updated_event(version=2, after={"price": 90.0})],
        ])
        engine = ReplayEngine(repository=mock_repo)
        state_a, state_b, diffs = await engine.compare_versions("PRD-0001", 1, 2)
        assert "price" in diffs
        assert state_a["price"] == 100.0
        assert state_b["price"] == 90.0


class TestReplayService:
    @pytest.mark.asyncio
    async def test_get_current_state(self):
        mock_engine = AsyncMock()
        mock_agg = ProductAggregate(product_id="PRD-0001")
        mock_agg.apply(_created_event())
        mock_engine.current_state = AsyncMock(return_value=(
            mock_agg,
            ReplayStatistics(version=1, events_processed=1, replay_time_ms=5.0, reconstructed=True),
        ))
        service = ReplayService(replay_engine=mock_engine, diff_service=DiffService())
        state, stats = await service.get_current_state("PRD-0001")
        assert state["name"] == "Laptop"

    @pytest.mark.asyncio
    async def test_get_current_state_not_found(self):
        mock_engine = AsyncMock()
        mock_agg = ProductAggregate(product_id="PRD-0001")
        mock_engine.current_state = AsyncMock(return_value=(
            mock_agg,
            ReplayStatistics(),
        ))
        service = ReplayService(replay_engine=mock_engine, diff_service=DiffService())
        from app.exceptions import ProductNotFoundException
        with pytest.raises(ProductNotFoundException):
            await service.get_current_state("PRD-9999")

    @pytest.mark.asyncio
    async def test_compare_versions(self):
        mock_engine = AsyncMock()
        mock_engine.compare_versions = AsyncMock(return_value=(
            {"name": "Laptop", "price": 100.0, "version": 1},
            {"name": "Laptop", "price": 90.0, "version": 2},
            ["price"],
        ))
        service = ReplayService(replay_engine=mock_engine, diff_service=DiffService())
        result = await service.compare_versions("PRD-0001", 1, 2)
        assert "price" in result["changed_fields"]


class TestReplayAPI:
    def _mock_replay_deps(self):

        mock_service = AsyncMock()

        agg = ProductAggregate(product_id="PRD-0001")
        agg.apply(_created_event())
        mock_service.get_current_state = AsyncMock(return_value=(
            agg.current_state(),
            ReplayStatistics(version=1, events_processed=1, replay_time_ms=5.0, reconstructed=True),
        ))

        agg_v2 = ProductAggregate(product_id="PRD-0001")
        agg_v2.apply(_created_event())
        agg_v2.apply(_updated_event(version=2, after={"price": 90.0}))
        mock_service.get_state_at_version = AsyncMock(return_value=(
            agg_v2.current_state(),
            ReplayStatistics(version=2, events_processed=2, replay_time_ms=8.0, reconstructed=True),
        ))

        mock_service.get_state_at_timestamp = AsyncMock(return_value=(
            agg_v2.current_state(),
            ReplayStatistics(version=2, events_processed=2, replay_time_ms=8.0, reconstructed=True),
        ))

        mock_service.get_timeline = AsyncMock(return_value=[
            _created_event(),
            _updated_event(version=2, after={"price": 90.0}),
        ])

        mock_service.compare_versions = AsyncMock(return_value={
            "version_a": 1,
            "version_b": 2,
            "changed_fields": ["price"],
            "changes": {"price": {"before": 100.0, "after": 90.0}},
        })

        return mock_service

    def test_get_current_state(self, client):
        mock_service = self._mock_replay_deps()
        from app.core.dependencies import get_replay_service
        client.app.dependency_overrides[get_replay_service] = lambda: mock_service
        resp = client.get("/api/v1/products/PRD-0001/state")
        assert resp.status_code == 200
        data = resp.json()
        assert data["state"]["name"] == "Laptop"
        assert data["statistics"]["reconstructed"] is True

    def test_get_state_at_version(self, client):
        mock_service = self._mock_replay_deps()
        from app.core.dependencies import get_replay_service
        client.app.dependency_overrides[get_replay_service] = lambda: mock_service
        resp = client.get("/api/v1/products/PRD-0001/state/version/2")
        assert resp.status_code == 200
        data = resp.json()
        assert data["state"]["price"] == 90.0

    def test_invalid_version(self, client):
        mock_service = self._mock_replay_deps()
        from app.core.dependencies import get_replay_service
        client.app.dependency_overrides[get_replay_service] = lambda: mock_service
        resp = client.get("/api/v1/products/PRD-0001/state/version/0")
        assert resp.status_code == 400

    def test_get_state_at_timestamp(self, client):
        mock_service = self._mock_replay_deps()
        from app.core.dependencies import get_replay_service
        client.app.dependency_overrides[get_replay_service] = lambda: mock_service
        resp = client.get(
            "/api/v1/products/PRD-0001/state/time",
            params={"timestamp": "2026-01-01T01:00:00+00:00"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["state"]["price"] == 90.0

    def test_get_timeline(self, client):
        mock_service = self._mock_replay_deps()
        from app.core.dependencies import get_replay_service
        client.app.dependency_overrides[get_replay_service] = lambda: mock_service
        resp = client.get("/api/v1/products/PRD-0001/timeline")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 2
        assert data[0]["event_type"] == "PRODUCT_CREATED"

    def test_compare_versions(self, client):
        from app.core.dependencies import get_compare_service
        mock_service = AsyncMock()
        mock_service.compare_versions = AsyncMock(return_value={
            "version_a": 1, "version_b": 2,
            "changed_fields": ["price"], "changes": {"price": {"before": 100.0, "after": 90.0}},
        })
        client.app.dependency_overrides[get_compare_service] = lambda: mock_service
        resp = client.get(
            "/api/v1/products/PRD-0001/compare",
            params={"from": 1, "to": 2},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "price" in data["changed_fields"]
