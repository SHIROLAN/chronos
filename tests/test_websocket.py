import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.websocket.events import (
    DashboardEvent,
    cache_updated,
    consumer_status,
    product_created,
    product_deleted,
    product_replayed,
    product_restored,
    product_updated,
    snapshot_created,
    system_status,
)
from app.websocket.manager import ConnectionManager
from app.websocket.broadcaster import EventBroadcaster
import time


class TestDashboardEvent:
    def test_event_to_dict(self):
        event = DashboardEvent(
            event_type="PRODUCT_CREATED",
            aggregate="PRD-001",
            version=1,
            severity="INFO",
            metadata={"name": "Widget"},
        )
        d = event.to_dict()
        assert d["type"] == "PRODUCT_CREATED"
        assert d["aggregate"] == "PRD-001"
        assert d["version"] == 1
        assert d["severity"] == "INFO"
        assert d["metadata"]["name"] == "Widget"
        assert "event_id" in d
        assert "timestamp" in d

    def test_event_auto_generates_id_and_timestamp(self):
        event = DashboardEvent(event_type="TEST")
        d = event.to_dict()
        assert len(d["event_id"]) > 0
        assert d["timestamp"] != ""

    def test_event_with_duration(self):
        event = DashboardEvent(
            event_type="REPLAY", duration_ms=123.45
        )
        d = event.to_dict()
        assert d["duration_ms"] == 123.45

    def test_event_without_duration(self):
        event = DashboardEvent(event_type="NO_DUR")
        d = event.to_dict()
        assert "duration_ms" not in d


class TestEventFactories:
    def test_product_created(self):
        e = product_created("PRD-001", 1, {"key": "val"})
        d = e.to_dict()
        assert d["type"] == "PRODUCT_CREATED"
        assert d["aggregate"] == "PRD-001"
        assert d["severity"] == "INFO"
        assert d["metadata"]["key"] == "val"

    def test_product_updated(self):
        e = product_updated("PRD-002", 5)
        assert e.event_type == "PRODUCT_UPDATED"
        assert e.version == 5

    def test_product_deleted_severity(self):
        e = product_deleted("PRD-003", 3)
        assert e.severity == "WARNING"

    def test_product_replayed_has_duration(self):
        e = product_replayed("PRD-004", 2, duration_ms=42.5)
        d = e.to_dict()
        assert d["duration_ms"] == 42.5

    def test_product_restored(self):
        e = product_restored("PRD-005", 4, 5)
        d = e.to_dict()
        assert d["type"] == "PRODUCT_RESTORED"
        assert d["metadata"]["restored_from"] == 4
        assert d["severity"] == "SUCCESS"

    def test_snapshot_created(self):
        e = snapshot_created("PRD-006", 7, "1.2KB")
        d = e.to_dict()
        assert d["type"] == "SNAPSHOT_CREATED"
        assert d["metadata"]["size"] == "1.2KB"

    def test_cache_updated(self):
        e = cache_updated("SET", "product:PRD-001")
        d = e.to_dict()
        assert d["type"] == "CACHE_UPDATED"
        assert d["metadata"]["operation"] == "SET"

    def test_consumer_status_connected(self):
        e = consumer_status("connected")
        assert e.severity == "INFO"

    def test_consumer_status_disconnected(self):
        e = consumer_status("disconnected")
        assert e.severity == "WARNING"

    def test_system_status_healthy(self):
        e = system_status("api", "healthy")
        assert e.severity == "INFO"

    def test_system_status_error(self):
        e = system_status("mongodb", "error")
        assert e.severity == "ERROR"

    def test_system_status_degraded(self):
        e = system_status("redis", "degraded")
        assert e.severity == "WARNING"


class TestConnectionManager:
    @pytest.fixture
    def manager(self):
        return ConnectionManager()

    @pytest.fixture
    def mock_ws(self):
        ws = AsyncMock()
        ws.send_json = AsyncMock()
        ws.accept = AsyncMock()
        return ws

    def test_initial_state(self, manager):
        assert manager.active_count == 0
        assert manager.total_connections == 0
        assert manager.total_messages == 0

    @pytest.mark.asyncio
    async def test_connect(self, manager, mock_ws):
        await manager.connect(mock_ws, "c1", room="events")
        assert manager.active_count == 1
        assert manager.total_connections == 1
        mock_ws.accept.assert_awaited_once()
        assert manager.connection_metadata["c1"]["room"] == "events"

    def test_disconnect(self, manager):
        manager.active_connections["c1"] = MagicMock()
        manager.connection_metadata["c1"] = {"room": "default"}
        manager.disconnect("c1")
        assert manager.active_count == 0

    def test_disconnect_nonexistent(self, manager):
        manager.disconnect("nonexistent")
        assert manager.active_count == 0

    @pytest.mark.asyncio
    async def test_broadcast(self, manager, mock_ws):
        await manager.connect(mock_ws, "c1")
        sent = await manager.broadcast({"type": "test"})
        assert sent == 1
        assert manager.total_messages == 1
        mock_ws.send_json.assert_awaited_once_with({"type": "test"})

    @pytest.mark.asyncio
    async def test_broadcast_removes_disconnected(self, manager):
        bad_ws = AsyncMock()
        bad_ws.send_json = AsyncMock(
            side_effect=Exception("disconnected")
        )
        good_ws = AsyncMock()
        good_ws.send_json = AsyncMock()
        await manager.connect(bad_ws, "bad")
        await manager.connect(good_ws, "good")
        sent = await manager.broadcast({"type": "test"})
        assert sent == 1
        assert "bad" not in manager.active_connections
        assert "good" in manager.active_connections

    @pytest.mark.asyncio
    async def test_broadcast_room(self, manager):
        ws1 = AsyncMock()
        ws2 = AsyncMock()
        await manager.connect(ws1, "c1", room="events")
        await manager.connect(ws2, "c2", room="admin")
        sent = await manager.broadcast_room("events", {"type": "test"})
        assert sent == 1
        ws1.send_json.assert_awaited_once()
        ws2.send_json.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_send_history(self, manager, mock_ws):
        await manager.connect(mock_ws, "c1")
        manager.event_history.append({"type": "old1"})
        manager.event_history.append({"type": "old2"})
        sent = await manager.send_history(mock_ws)
        assert sent == 2
        assert mock_ws.send_json.await_count == 2

    def test_get_connection_info(self, manager):
        info = manager.get_connection_info()
        assert "active_connections" in info
        assert "rooms" in info
        assert "history_size" in info

    def test_event_history_maxlen(self, manager):
        for i in range(120):
            manager.event_history.append({"i": i})
        assert len(manager.event_history) == 100


class TestEventBroadcaster:
    @pytest.fixture
    def mock_manager(self):
        m = AsyncMock(spec=ConnectionManager)
        m.broadcast = AsyncMock(return_value=3)
        m.broadcast_room = AsyncMock(return_value=2)
        m.active_count = 3
        return m

    @pytest.fixture
    def bc(self, mock_manager):
        return EventBroadcaster(manager=mock_manager)

    @pytest.mark.asyncio
    async def test_broadcast_event(self, bc, mock_manager):
        event = product_created("PRD-001", 1)
        sent = await bc.broadcast_event(event)
        assert sent == 3
        mock_manager.broadcast.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_broadcast_room(self, bc, mock_manager):
        event = product_updated("PRD-001", 2)
        sent = await bc.broadcast_room("events", event)
        assert sent == 2
        mock_manager.broadcast_room.assert_awaited_once()

    def test_stats(self, bc):
        s = bc.stats()
        assert "total_broadcasts" in s
        assert "active_connections" in s

    def test_initial_stats(self, bc):
        assert bc.broadcast_count == 0
        assert bc.last_broadcast == 0.0
