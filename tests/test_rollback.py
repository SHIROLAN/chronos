import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.diff.compare_service import CompareService
from app.diff.diff_engine import DiffEngine
from app.diff.json_diff import compute_json_patch
from app.events import ProductRestoredEvent
from app.exceptions import (
    InvalidRollbackException,
    InvalidVersionException,
    ProductNotFoundException,
)
from app.rollback.restore_builder import RestoreBuilder
from app.rollback.rollback_engine import RollbackEngine
from app.rollback.rollback_service import RollbackService


# ---------------------------------------------------------------------------
# JSON Diff Tests
# ---------------------------------------------------------------------------

class TestJsonDiff:
    def test_no_changes(self):
        a = {"name": "foo", "price": 100}
        b = {"name": "foo", "price": 100}
        assert compute_json_patch(a, b) == []

    def test_replace_field(self):
        a = {"name": "foo", "price": 100}
        b = {"name": "foo", "price": 90}
        patches = compute_json_patch(a, b)
        assert patches == [{"op": "replace", "path": "/price", "value": 90}]

    def test_add_field(self):
        a = {"name": "foo"}
        b = {"name": "foo", "price": 100}
        patches = compute_json_patch(a, b)
        assert patches == [{"op": "add", "path": "/price", "value": 100}]

    def test_remove_field(self):
        a = {"name": "foo", "price": 100}
        b = {"name": "foo"}
        patches = compute_json_patch(a, b)
        assert patches == [{"op": "remove", "path": "/price"}]

    def test_nested_objects(self):
        a = {"details": {"color": "red", "size": "M"}}
        b = {"details": {"color": "blue", "size": "M"}}
        patches = compute_json_patch(a, b)
        assert {"op": "replace", "path": "/details/color", "value": "blue"} in patches

    def test_list_replacement(self):
        a = {"tags": ["a", "b"]}
        b = {"tags": ["a", "c"]}
        patches = compute_json_patch(a, b)
        assert patches == [{"op": "replace", "path": "/tags", "value": ["a", "c"]}]


# ---------------------------------------------------------------------------
# DiffEngine Tests
# ---------------------------------------------------------------------------

class TestDiffEngine:
    def test_compare_states_no_changes(self):
        engine = DiffEngine()
        result = engine.compare_states(
            {"name": "foo", "version": 1},
            {"name": "foo", "version": 2},
            1, 2,
        )
        assert result["changed_fields"] == ["version"]

    def test_compare_states_with_changes(self):
        engine = DiffEngine()
        result = engine.compare_states(
            {"name": "foo", "price": 100, "stock": 10},
            {"name": "bar", "price": 90, "stock": 10},
            2, 3,
        )
        assert "name" in result["changed_fields"]
        assert "price" in result["changed_fields"]
        assert "stock" not in result["changed_fields"]
        assert result["changes"]["price"] == {"before": 100, "after": 90}

    def test_json_patch_output(self):
        engine = DiffEngine()
        patches = engine.json_patch(
            {"price": 100, "stock": 10},
            {"price": 90, "stock": 15},
        )
        assert len(patches) == 2


# ---------------------------------------------------------------------------
# RestoreBuilder Tests
# ---------------------------------------------------------------------------

class TestRestoreBuilder:
    def test_build_restore_event(self):
        builder = RestoreBuilder()
        event = builder.build_restore_event(
            aggregate_id="PRD-001",
            restored_state={"name": "Laptop", "price": 100},
            restored_from_version=2,
            new_version=6,
            reason="Incorrect update",
            user_id="admin",
        )
        assert isinstance(event, ProductRestoredEvent)
        assert event.event_type == "PRODUCT_RESTORED"
        assert event.aggregate_id == "PRD-001"
        assert event.version == 6
        assert event.payload["restored_from_version"] == 2
        assert event.payload["reason"] == "Incorrect update"
        assert event.payload["state"]["name"] == "Laptop"
        assert event.metadata["restored_from"] == 2
        assert event.metadata["new_version"] == 6

    def test_build_event_preserves_audit_trail(self):
        builder = RestoreBuilder()
        event = builder.build_restore_event(
            aggregate_id="PRD-001",
            restored_state={"name": "Laptop"},
            restored_from_version=2,
            new_version=6,
            reason="Manual rollback",
            correlation_id="corr-abc",
            trace_id="trace-xyz",
            user_id="admin",
        )
        assert event.correlation_id == "corr-abc"
        assert event.trace_id == "trace-xyz"
        assert event.user_id == "admin"
        assert "timestamp" in event.metadata


# ---------------------------------------------------------------------------
# RollbackEngine Tests
# ---------------------------------------------------------------------------

class TestRollbackEngine:
    @pytest.fixture
    def mock_replay_engine(self):
        engine = AsyncMock()
        engine.compare_versions = AsyncMock()
        return engine

    @pytest.fixture
    def engine(self, mock_replay_engine):
        return RollbackEngine(
            replay_engine=mock_replay_engine,
            restore_builder=RestoreBuilder(),
        )

    @pytest.fixture
    def mock_aggregate(self):
        agg = MagicMock()
        agg.version = 5
        agg.deleted = False
        agg.current_state.return_value = {
            "name": "Laptop",
            "price": 90,
            "stock": 10,
            "deleted": False,
            "version": 5,
        }
        return agg

    @pytest.mark.asyncio
    async def test_validate_rollback_valid(self, engine, mock_replay_engine, mock_aggregate):
        mock_replay_engine.current_state = AsyncMock(return_value=(mock_aggregate, None))
        mock_aggregate2 = MagicMock()
        mock_aggregate2.current_state.return_value = {
            "name": "Laptop", "price": 100, "deleted": False, "version": 2,
        }
        mock_replay_engine.replay_to_version = AsyncMock(return_value=(mock_aggregate2, None))
        result = await engine.validate_rollback("PRD-001", 2)
        assert result is None

    @pytest.mark.asyncio
    async def test_validate_rollback_invalid_version(self, engine, mock_replay_engine, mock_aggregate):
        with pytest.raises(InvalidVersionException):
            await engine.validate_rollback("PRD-001", 0)

    @pytest.mark.asyncio
    async def test_validate_rollback_target_equal_to_current(self, engine, mock_replay_engine, mock_aggregate):
        mock_replay_engine.current_state = AsyncMock(return_value=(mock_aggregate, None))
        with pytest.raises(InvalidRollbackException):
            await engine.validate_rollback("PRD-001", 5)

    @pytest.mark.asyncio
    async def test_validate_rollback_target_greater_than_current(self, engine, mock_replay_engine, mock_aggregate):
        mock_replay_engine.current_state = AsyncMock(return_value=(mock_aggregate, None))
        with pytest.raises(InvalidRollbackException):
            await engine.validate_rollback("PRD-001", 10)

    @pytest.mark.asyncio
    async def test_dry_run_returns_changes(self, engine, mock_replay_engine, mock_aggregate):
        mock_replay_engine.current_state = AsyncMock(return_value=(mock_aggregate, None))
        mock_aggregate2 = MagicMock()
        mock_aggregate2.current_state.return_value = {
            "name": "Laptop", "price": 100, "stock": 20, "deleted": False, "version": 2,
        }
        mock_replay_engine.replay_to_version = AsyncMock(return_value=(mock_aggregate2, None))
        result = await engine.dry_run("PRD-001", 2)
        assert result["can_restore"] is True
        assert result["target_version"] == 2
        assert result["current_version"] == 5
        assert "price" in result["changes"]
        assert result["changes"]["price"]["before"] == 90
        assert result["changes"]["price"]["after"] == 100

    @pytest.mark.asyncio
    async def test_rollback_to_version_creates_event(self, engine, mock_replay_engine, mock_aggregate):
        mock_replay_engine.current_state = AsyncMock(return_value=(mock_aggregate, None))
        mock_aggregate2 = MagicMock()
        mock_aggregate2.version = 2
        mock_aggregate2.current_state.return_value = {
            "name": "Laptop", "price": 100, "stock": 20, "deleted": False, "version": 2,
        }
        mock_replay_engine.replay_to_version = AsyncMock(return_value=(mock_aggregate2, None))
        result = await engine.rollback_to_version(
            "PRD-001", 2, reason="Test rollback",
        )
        assert result["aggregate_id"] == "PRD-001"
        assert result["restored_from_version"] == 2
        assert result["new_version"] == 6
        assert result["restore_event"].event_type == "PRODUCT_RESTORED"
        assert result["restored_state"]["price"] == 100

    @pytest.mark.asyncio
    async def test_rollback_restores_deleted_entity(self, engine, mock_replay_engine):
        mock_current = MagicMock()
        mock_current.version = 4
        mock_current.deleted = True
        mock_current.current_state.return_value = {
            "name": "", "deleted": True, "version": 4,
        }
        mock_target = MagicMock()
        mock_target.version = 2
        mock_target.deleted = False
        mock_target.current_state.return_value = {
            "name": "Laptop", "price": 100, "deleted": False, "version": 2,
        }
        mock_replay_engine.current_state = AsyncMock(return_value=(mock_current, None))
        mock_replay_engine.replay_to_version = AsyncMock(return_value=(mock_target, None))
        result = await engine.rollback_to_version("PRD-001", 2)
        assert result["restore_event"].payload["state"]["deleted"] is False

    @pytest.mark.asyncio
    async def test_multiple_rollbacks_increment_version(self, engine, mock_replay_engine, mock_aggregate):
        mock_replay_engine.current_state = AsyncMock(return_value=(mock_aggregate, None))
        mock_target = MagicMock()
        mock_target.version = 2
        mock_target.current_state.return_value = {
            "name": "Laptop", "price": 100, "deleted": False, "version": 2,
        }
        mock_replay_engine.replay_to_version = AsyncMock(return_value=(mock_target, None))
        result1 = await engine.rollback_to_version("PRD-001", 2)
        assert result1["new_version"] == 6
        mock_aggregate.version = 6
        mock_replay_engine.current_state = AsyncMock(return_value=(mock_aggregate, None))
        result2 = await engine.rollback_to_version("PRD-001", 2)
        assert result2["new_version"] == 7


# ---------------------------------------------------------------------------
# RollbackService Tests
# ---------------------------------------------------------------------------

class TestRollbackService:
    @pytest.fixture
    def mock_replay_engine(self):
        engine = AsyncMock()
        engine.compare_versions = AsyncMock()
        return engine

    @pytest.fixture
    def service(self, mock_replay_engine, mock_kafka_producer_instance):
        return RollbackService(
            replay_engine=mock_replay_engine,
            restore_builder=RestoreBuilder(),
            kafka_producer=mock_kafka_producer_instance,
        )

    @pytest.mark.asyncio
    async def test_execute_rollback_publishes_event(self, service, mock_replay_engine, mock_kafka_producer_instance):
        mock_agg = MagicMock()
        mock_agg.version = 5
        mock_agg.deleted = False
        mock_agg.current_state.return_value = {
            "name": "Laptop", "price": 90, "deleted": False, "version": 5,
        }
        mock_replay_engine.current_state = AsyncMock(return_value=(mock_agg, None))
        mock_target = MagicMock()
        mock_target.version = 2
        mock_target.current_state.return_value = {
            "name": "Laptop", "price": 100, "deleted": False, "version": 2,
        }
        mock_replay_engine.replay_to_version = AsyncMock(return_value=(mock_target, None))
        result = await service.execute_rollback(
            aggregate_id="PRD-001",
            target_version=2,
            reason="Test",
            user_id="admin",
        )
        assert result["event_published"] is True
        assert result["new_version"] == 6
        mock_kafka_producer_instance.publish.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_preview_rollback_no_event_created(self, service, mock_replay_engine):
        mock_agg = MagicMock()
        mock_agg.version = 5
        mock_agg.deleted = False
        mock_agg.current_state.return_value = {
            "name": "Laptop", "price": 90, "deleted": False, "version": 5,
        }
        mock_replay_engine.current_state = AsyncMock(return_value=(mock_agg, None))
        mock_target = MagicMock()
        mock_target.current_state.return_value = {
            "name": "Laptop", "price": 100, "deleted": False, "version": 2,
        }
        mock_replay_engine.replay_to_version = AsyncMock(return_value=(mock_target, None))
        result = await service.preview_rollback("PRD-001", 2)
        assert result["can_restore"] is True
        assert "changes" in result

    @pytest.mark.asyncio
    async def test_rollback_kafka_failure_raises(self, service, mock_replay_engine, mock_kafka_producer_instance):
        mock_kafka_producer_instance.publish = AsyncMock(return_value=False)
        mock_agg = MagicMock()
        mock_agg.version = 5
        mock_agg.deleted = False
        mock_agg.current_state.return_value = {
            "name": "Laptop", "price": 90, "deleted": False, "version": 5,
        }
        mock_replay_engine.current_state = AsyncMock(return_value=(mock_agg, None))
        mock_target = MagicMock()
        mock_target.version = 2
        mock_target.current_state.return_value = {
            "name": "Laptop", "price": 100, "deleted": False, "version": 2,
        }
        mock_replay_engine.replay_to_version = AsyncMock(return_value=(mock_target, None))
        with pytest.raises(Exception):
            await service.execute_rollback("PRD-001", 2)


# ---------------------------------------------------------------------------
# ProductRestoredEvent Tests
# ---------------------------------------------------------------------------

class TestProductRestoredEvent:
    def test_event_creation(self):
        event = ProductRestoredEvent(
            aggregate_id="PRD-001",
            version=6,
            restored_from_version=2,
            restored_state={"name": "Laptop", "price": 100},
            reason="Manual rollback",
            user_id="admin",
        )
        assert event.event_type == "PRODUCT_RESTORED"
        assert event.aggregate_id == "PRD-001"
        assert event.version == 6
        assert event.payload["restored_from_version"] == 2
        assert event.payload["state"]["name"] == "Laptop"

    def test_event_to_dict(self):
        event = ProductRestoredEvent(
            aggregate_id="PRD-001",
            version=6,
            restored_from_version=2,
            restored_state={"name": "Laptop"},
            reason="Test",
        )
        d = event.to_dict()
        assert d["event_type"] == "PRODUCT_RESTORED"
        assert d["version"] == 6
        assert d["payload"]["restored_from_version"] == 2
        assert d["payload"]["reason"] == "Test"

    def test_event_generates_ids(self):
        event = ProductRestoredEvent(
            aggregate_id="PRD-001",
            version=6,
            restored_from_version=2,
            restored_state={"name": "Laptop"},
        )
        assert event.event_id is not None
        assert event.correlation_id is not None


# ---------------------------------------------------------------------------
# CompareService Tests
# ---------------------------------------------------------------------------

class TestCompareService:
    @pytest.fixture
    def mock_replay_engine(self):
        engine = AsyncMock()
        return engine

    @pytest.fixture
    def service(self, mock_replay_engine):
        return CompareService(
            replay_engine=mock_replay_engine,
            diff_engine=DiffEngine(),
        )

    @pytest.mark.asyncio
    async def test_compare_versions(self, service, mock_replay_engine):
        state_a = {"name": "Laptop", "price": 100, "version": 2}
        state_b = {"name": "Laptop", "price": 90, "version": 3}
        mock_replay_engine.compare_versions = AsyncMock(
            return_value=(state_a, state_b, ["price"])
        )
        result = await service.compare_versions("PRD-001", 2, 3)
        assert result["version_a"] == 2
        assert result["version_b"] == 3
        assert "price" in result["changed_fields"]
        assert result["changes"]["price"]["before"] == 100
        assert result["changes"]["price"]["after"] == 90

    @pytest.mark.asyncio
    async def test_compare_same_version_raises(self, service):
        with pytest.raises(ValueError, match="different"):
            await service.compare_versions("PRD-001", 3, 3)

    @pytest.mark.asyncio
    async def test_compare_timestamps(self, service, mock_replay_engine):
        agg_a = MagicMock()
        agg_a.version = 2
        agg_a.current_state.return_value = {
            "name": "Laptop", "price": 100, "deleted": False, "version": 2,
        }
        agg_b = MagicMock()
        agg_b.version = 3
        agg_b.current_state.return_value = {
            "name": "Laptop", "price": 90, "deleted": False, "version": 3,
        }
        mock_replay_engine.replay_to_timestamp = AsyncMock(
            side_effect=[(agg_a, None), (agg_b, None)]
        )
        result = await service.compare_timestamps(
            "PRD-001", "2024-01-01T00:00:00", "2024-01-02T00:00:00"
        )
        assert "price" in result["changed_fields"]

    @pytest.mark.asyncio
    async def test_compare_current(self, service, mock_replay_engine):
        current_agg = MagicMock()
        current_agg.version = 5
        current_agg.deleted = False
        current_agg.current_state.return_value = {
            "name": "Laptop", "price": 90, "deleted": False, "version": 5,
        }
        target_agg = MagicMock()
        target_agg.version = 2
        target_agg.current_state.return_value = {
            "name": "Laptop", "price": 100, "deleted": False, "version": 2,
        }
        mock_replay_engine.current_state = AsyncMock(
            return_value=(current_agg, None)
        )
        mock_replay_engine.replay_to_version = AsyncMock(
            return_value=(target_agg, None)
        )
        result = await service.compare_current("PRD-001", 2)
        assert "price" in result["changed_fields"]

    @pytest.mark.asyncio
    async def test_json_patch_versions(self, service, mock_replay_engine):
        mock_replay_engine.compare_versions = AsyncMock(
            return_value=(
                {"price": 100, "version": 2},
                {"price": 90, "version": 3},
                ["price"],
            )
        )
        patches = await service.json_patch_versions("PRD-001", 2, 3)
        assert len(patches) == 2

    @pytest.mark.asyncio
    async def test_json_patch_nested(self, service, mock_replay_engine):
        mock_replay_engine.compare_versions = AsyncMock(
            return_value=(
                {"details": {"color": "red"}, "version": 2},
                {"details": {"color": "blue"}, "version": 3},
                ["details"],
            )
        )
        patches = await service.json_patch_versions("PRD-001", 2, 3)
        assert len(patches) == 2


# ---------------------------------------------------------------------------
# Event Integry Tests
# ---------------------------------------------------------------------------

class TestEventIntegrity:
    def test_rollback_creates_new_event_does_not_modify_existing(self):
        builder = RestoreBuilder()
        event = builder.build_restore_event(
            aggregate_id="PRD-001",
            restored_state={"name": "Laptop"},
            restored_from_version=2,
            new_version=6,
        )
        assert event.version == 6
        assert event.event_type == "PRODUCT_RESTORED"
        assert event.payload["restored_from_version"] == 2
        restored = event.to_dict()
        restored_ver = restored["version"]
        assert restored_ver == 6
        assert "restored_from_version" in restored["payload"]


# ---------------------------------------------------------------------------
# Exception Tests
# ---------------------------------------------------------------------------

class TestRollbackExceptions:
    def test_invalid_version_exception(self):
        exc = InvalidVersionException(0)
        assert "0" in str(exc)
        assert exc.version == 0

    def test_invalid_rollback_exception(self):
        exc = InvalidRollbackException("PRD-001", "Target missing")
        assert "PRD-001" in str(exc)
        assert "Target missing" in str(exc)
        assert exc.aggregate_id == "PRD-001"

    def test_product_not_found_exception(self):
        exc = ProductNotFoundException("PRD-001")
        assert "PRD-001" in str(exc)


# ---------------------------------------------------------------------------
# EventApplier Integration
# ---------------------------------------------------------------------------

class TestEventApplierWithRestore:
    def test_restore_event_applies_state(self):
        from app.replay.product_aggregate import ProductAggregate

        agg = ProductAggregate(product_id="PRD-001")
        agg.apply({
            "event_type": "PRODUCT_CREATED",
            "aggregate_id": "PRD-001",
            "version": 1,
            "payload": {"name": "Laptop", "price": 100, "stock": 10},
        })
        agg.apply({
            "event_type": "PRODUCT_UPDATED",
            "aggregate_id": "PRD-001",
            "version": 2,
            "payload": {"after": {"price": 90}},
        })
        agg.apply({
            "event_type": "PRODUCT_DELETED",
            "aggregate_id": "PRD-001",
            "version": 3,
        })
        assert agg.deleted is True

        agg.apply({
            "event_type": "PRODUCT_RESTORED",
            "aggregate_id": "PRD-001",
            "version": 4,
            "payload": {
                "restored_from_version": 1,
                "state": {"name": "Laptop", "price": 100, "stock": 10},
            },
        })
        assert agg.deleted is False
        state = agg.current_state()
        assert state["price"] == 100
        assert state["stock"] == 10

    def test_full_replay_includes_restored(self):
        from app.replay.state_builder import StateBuilder

        events = [
            {"event_type": "PRODUCT_CREATED", "aggregate_id": "PRD-001",
             "version": 1, "payload": {"name": "Laptop", "price": 100, "stock": 10}},
            {"event_type": "PRODUCT_UPDATED", "aggregate_id": "PRD-001",
             "version": 2, "payload": {"after": {"price": 90}}},
            {"event_type": "PRODUCT_UPDATED", "aggregate_id": "PRD-001",
             "version": 3, "payload": {"after": {"stock": 5}}},
            {"event_type": "PRODUCT_DELETED", "aggregate_id": "PRD-001",
             "version": 4},
            {"event_type": "PRODUCT_RESTORED", "aggregate_id": "PRD-001",
             "version": 5,
             "payload": {
                 "restored_from_version": 2,
                 "state": {"name": "Laptop", "price": 90, "stock": 10},
             }},
        ]
        builder = StateBuilder()
        agg = builder.build("PRD-001", events)
        state = agg.current_state()
        assert agg.deleted is False
        assert state["price"] == 90
        assert state["stock"] == 10
        assert state["name"] == "Laptop"
        assert state["version"] == 5

    def test_previous_events_unchanged_after_restore(self):
        from app.replay.state_builder import StateBuilder

        events = [
            {"event_type": "PRODUCT_CREATED", "aggregate_id": "PRD-001",
             "version": 1, "payload": {"name": "Laptop", "price": 100}},
            {"event_type": "PRODUCT_DELETED", "aggregate_id": "PRD-001",
             "version": 2},
        ]
        original_events = [dict(e) for e in events]

        events.append({
            "event_type": "PRODUCT_RESTORED", "aggregate_id": "PRD-001",
            "version": 3,
            "payload": {
                "restored_from_version": 1,
                "state": {"name": "Laptop", "price": 100},
            },
        })

        builder = StateBuilder()
        agg = builder.build("PRD-001", events)
        assert agg.version == 3
        assert agg.deleted is False

        assert events[0]["event_type"] == "PRODUCT_CREATED"
        assert events[0]["version"] == 1
        assert events[1]["event_type"] == "PRODUCT_DELETED"
        assert events[1]["version"] == 2

        for i, orig in enumerate(original_events):
            assert events[i]["event_type"] == orig["event_type"]
            assert events[i]["version"] == orig["version"]
