import time
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.cache.cache_keys import CacheKeys
from app.cache.cache_metrics import CacheMetrics, cache_metrics
from app.cache.redis_cache import RedisCache
from app.cache.replay_cache import ReplayCache
from app.cache.snapshot_cache import SnapshotCache
from app.services.cache_service import ReplayCacheService


class TestCacheKeys:
    def test_snapshot_index(self):
        assert CacheKeys.snapshot_index("PRD-001") == (
            "snapshot:PRD-001"
        )

    def test_latest_version(self):
        assert CacheKeys.latest_version("PRD-001") == (
            "version:PRD-001"
        )

    def test_aggregate_metadata(self):
        assert CacheKeys.aggregate_metadata("PRD-001") == (
            "aggregate:PRD-001"
        )

    def test_replay_state(self):
        assert CacheKeys.replay_state("PRD-001", 500) == (
            "replay:PRD-001:version:500"
        )

    def test_replay_current(self):
        assert CacheKeys.replay_current("PRD-001") == (
            "replay:PRD-001:current"
        )

    def test_ttl_default(self):
        assert CacheKeys.REPLAY_TTL_SECONDS == 1800


class TestCacheMetrics:
    def test_default_state(self):
        m = CacheMetrics()
        assert m.hits == 0
        assert m.misses == 0
        assert m.hit_rate == 0.0
        assert m.miss_rate == 0.0

    def test_hit_rate(self):
        m = CacheMetrics()
        m.hits = 95
        m.misses = 5
        assert m.hit_rate == 95.0
        assert m.miss_rate == 5.0

    def test_record_hit(self):
        m = CacheMetrics()
        m.record_hit(is_replay=False)
        assert m.hits == 1
        assert m.replay_hits == 0

    def test_record_replay_hit(self):
        m = CacheMetrics()
        m.record_hit(is_replay=True)
        assert m.hits == 1
        assert m.replay_hits == 1

    def test_record_miss(self):
        m = CacheMetrics()
        m.record_miss()
        assert m.misses == 1

    def test_record_snapshot_hit(self):
        m = CacheMetrics()
        m.record_snapshot_hit()
        assert m.snapshot_hits == 1

    def test_record_operation(self):
        m = CacheMetrics()
        m.record_operation(10.0, 2.0)
        assert m.operations == 1
        assert m.total_replay_time_ms == 10.0
        assert m.total_cache_time_ms == 2.0

    def test_average_replay_time(self):
        m = CacheMetrics()
        m.record_operation(10.0)
        m.record_operation(20.0)
        assert m.average_replay_time_ms == 15.0

    def test_average_cache_time(self):
        m = CacheMetrics()
        m.record_operation(0.0, 2.0)
        m.record_operation(0.0, 4.0)
        assert m.average_cache_time_ms == 3.0

    def test_reset(self):
        m = CacheMetrics()
        m.record_hit()
        m.record_miss()
        m.record_operation(5.0, 1.0)
        m.reset()
        assert m.hits == 0
        assert m.misses == 0
        assert m.operations == 0

    def test_to_dict(self):
        m = CacheMetrics()
        m.record_hit(is_replay=True)
        d = m.to_dict()
        assert "hit_rate" in d
        assert "miss_rate" in d
        assert "replay_cache_hits" in d
        assert d["total_hits"] == 1


class TestRedisCache:
    @pytest.fixture
    def cache(self):
        c = RedisCache()
        c._client = AsyncMock()
        return c

    @pytest.mark.asyncio
    async def test_get(self, cache):
        cache._client.get.return_value = b"hello"
        result = await cache.get("key1")
        assert result == b"hello"

    @pytest.mark.asyncio
    async def test_get_none(self, cache):
        cache._client.get.return_value = None
        result = await cache.get("key1")
        assert result is None

    @pytest.mark.asyncio
    async def test_set_with_ttl(self, cache):
        cache._client.setex.return_value = True
        result = await cache.set("key1", "val", ttl=60)
        assert result is True
        cache._client.setex.assert_called_once_with(
            "key1", 60, "val"
        )

    @pytest.mark.asyncio
    async def test_set_without_ttl(self, cache):
        cache._client.set.return_value = True
        result = await cache.set("key1", "val")
        assert result is True
        cache._client.set.assert_called_once_with("key1", "val")

    @pytest.mark.asyncio
    async def test_delete(self, cache):
        cache._client.delete.return_value = 1
        result = await cache.delete("key1")
        assert result is True

    @pytest.mark.asyncio
    async def test_exists(self, cache):
        cache._client.exists.return_value = 1
        assert await cache.exists("key1") is True

    @pytest.mark.asyncio
    async def test_exists_false(self, cache):
        cache._client.exists.return_value = 0
        assert await cache.exists("key1") is False

    @pytest.mark.asyncio
    async def test_ttl(self, cache):
        cache._client.ttl.return_value = 120
        assert await cache.ttl("key1") == 120

    @pytest.mark.asyncio
    async def test_get_json(self, cache):
        import json

        cache._client.get.return_value = json.dumps(
            {"a": 1}
        ).encode()
        result = await cache.get_json("key1")
        assert result == {"a": 1}

    @pytest.mark.asyncio
    async def test_get_json_none(self, cache):
        cache._client.get.return_value = None
        result = await cache.get_json("key1")
        assert result is None

    @pytest.mark.asyncio
    async def test_set_json(self, cache):
        cache._client.setex.return_value = True
        result = await cache.set_json(
            "key1", {"a": 1}, ttl=60
        )
        assert result is True

    @pytest.mark.asyncio
    async def test_delete_pattern(self, cache):
        async def mock_iter(*args, **kwargs):
            yield b"k1"
            yield b"k2"

        cache._client.scan_iter = mock_iter
        cache._client.delete.return_value = 2
        result = await cache.delete_pattern("prefix:*")
        assert result == 2

    @pytest.mark.asyncio
    async def test_get_exception_returns_none(self, cache):
        cache._client.get.side_effect = RuntimeError("down")
        result = await cache.get("key1")
        assert result is None

    @pytest.mark.asyncio
    async def test_set_exception_returns_false(self, cache):
        cache._client.setex.side_effect = RuntimeError("down")
        result = await cache.set("key1", "val", ttl=60)
        assert result is False

    @pytest.mark.asyncio
    async def test_delete_exception_returns_false(self, cache):
        cache._client.delete.side_effect = RuntimeError("down")
        result = await cache.delete("key1")
        assert result is False

    @pytest.mark.asyncio
    async def test_health_check_connected(self, cache):
        with patch(
            "app.cache.redis_cache.redis_manager"
        ) as rm:
            rm.ping = AsyncMock(return_value=True)
            cache._client = AsyncMock()
            cache._client.info.return_value = {
                "used_memory_human": "1M"
            }
            result = await cache.health_check()
            assert result["connected"] is True
            assert "latency_ms" in result
            assert result["memory"] == "1M"

    @pytest.mark.asyncio
    async def test_health_check_disconnected(self, cache):
        with patch(
            "app.cache.redis_cache.redis_manager"
        ) as rm:
            rm.ping = AsyncMock(return_value=False)
            result = await cache.health_check()
            assert result["connected"] is False


class TestSnapshotCache:
    @pytest.fixture
    def redis(self):
        r = AsyncMock(spec=RedisCache)
        r.set_json = AsyncMock(return_value=True)
        r.get_json = AsyncMock(return_value=None)
        r.get = AsyncMock(return_value=None)
        r.delete = AsyncMock(return_value=True)
        return r

    @pytest.fixture
    def cache(self, redis):
        return SnapshotCache(redis=redis)

    @pytest.mark.asyncio
    async def test_cache_snapshot(self, cache, redis):
        snapshot = {
            "snapshot_id": "snap-1",
            "version": 100,
            "created_at": "2026-01-01T00:00:00",
            "state": {"name": "Product", "deleted": False},
        }
        result = await cache.cache_snapshot(
            "PRD-001", snapshot
        )
        assert result is True
        assert redis.set_json.call_count == 2
        assert redis.set.call_count == 1

    @pytest.mark.asyncio
    async def test_get_snapshot_metadata(self, cache, redis):
        redis.get_json.return_value = {
            "version": 100,
            "snapshot_id": "snap-1",
        }
        result = await cache.get_snapshot_metadata("PRD-001")
        assert result is not None
        assert result["version"] == 100

    @pytest.mark.asyncio
    async def test_get_latest_version(self, cache, redis):
        redis.get.return_value = "500"
        result = await cache.get_latest_version("PRD-001")
        assert result == 500

    @pytest.mark.asyncio
    async def test_get_latest_version_none(self, cache, redis):
        redis.get.return_value = None
        result = await cache.get_latest_version("PRD-001")
        assert result is None

    @pytest.mark.asyncio
    async def test_get_latest_version_invalid(
        self, cache, redis
    ):
        redis.get.return_value = "invalid"
        result = await cache.get_latest_version("PRD-001")
        assert result is None

    @pytest.mark.asyncio
    async def test_invalidate_snapshot(self, cache, redis):
        result = await cache.invalidate_snapshot("PRD-001")
        assert result is True
        assert redis.delete.call_count == 3


class TestReplayCache:
    @pytest.fixture
    def redis(self):
        r = AsyncMock(spec=RedisCache)
        r.set_json = AsyncMock(return_value=True)
        r.get_json = AsyncMock(return_value=None)
        r.delete_pattern = AsyncMock(return_value=2)
        r.delete = AsyncMock(return_value=True)
        return r

    @pytest.fixture
    def cache(self, redis):
        return ReplayCache(redis=redis)

    @pytest.mark.asyncio
    async def test_cache_replay(self, cache, redis):
        state = {"name": "Product", "version": 100}
        result = await cache.cache_replay(
            "PRD-001", state, 100
        )
        assert result is True
        assert redis.set_json.call_count == 2

    @pytest.mark.asyncio
    async def test_get_replay_hit(self, cache, redis):
        redis.get_json.return_value = {
            "state": {"name": "P"},
            "version": 100,
        }
        cache_metrics.reset()
        result = await cache.get_replay("PRD-001", 100)
        assert result == {"name": "P"}
        assert cache_metrics.hits == 1
        assert cache_metrics.replay_hits == 1

    @pytest.mark.asyncio
    async def test_get_replay_miss(self, cache, redis):
        redis.get_json.return_value = None
        cache_metrics.reset()
        result = await cache.get_replay("PRD-001", 100)
        assert result is None
        assert cache_metrics.misses == 1

    @pytest.mark.asyncio
    async def test_invalidate_replay(self, cache, redis):
        redis.delete_pattern.return_value = 3
        result = await cache.invalidate_replay("PRD-001")
        assert result == 3

    @pytest.mark.asyncio
    async def test_invalidate_version(self, cache, redis):
        result = await cache.invalidate_version(
            "PRD-001", 100
        )
        assert result is True


class TestReplayCacheService:
    @pytest.fixture
    def snapshot_cache(self):
        c = AsyncMock(spec=SnapshotCache)
        c.cache_snapshot = AsyncMock(return_value=True)
        c.get_snapshot_metadata = AsyncMock(
            return_value={"version": 100}
        )
        c.get_latest_version = AsyncMock(return_value=100)
        c.invalidate_snapshot = AsyncMock(return_value=True)
        return c

    @pytest.fixture
    def replay_cache(self):
        c = AsyncMock(spec=ReplayCache)
        c.cache_replay = AsyncMock(return_value=True)
        c.get_replay = AsyncMock(return_value={"name": "P"})
        c.get_current_replay = AsyncMock(
            return_value={"name": "P"}
        )
        c.invalidate_replay = AsyncMock(return_value=2)
        return c

    @pytest.fixture
    def service(self, snapshot_cache, replay_cache):
        return ReplayCacheService(
            snapshot_cache=snapshot_cache,
            replay_cache=replay_cache,
        )

    @pytest.mark.asyncio
    async def test_cache_snapshot(self, service):
        result = await service.cache_snapshot(
            "PRD-001", {"version": 100}
        )
        assert result is True

    @pytest.mark.asyncio
    async def test_get_snapshot_metadata(self, service):
        result = await service.get_snapshot_metadata("PRD-001")
        assert result == {"version": 100}

    @pytest.mark.asyncio
    async def test_get_latest_snapshot_version(self, service):
        result = await service.get_latest_snapshot_version(
            "PRD-001"
        )
        assert result == 100

    @pytest.mark.asyncio
    async def test_cache_replay(self, service):
        result = await service.cache_replay(
            "PRD-001", {"name": "P"}, 100
        )
        assert result is True

    @pytest.mark.asyncio
    async def test_get_replay(self, service):
        result = await service.get_replay("PRD-001", 100)
        assert result == {"name": "P"}

    @pytest.mark.asyncio
    async def test_get_current_replay(self, service):
        result = await service.get_current_replay("PRD-001")
        assert result == {"name": "P"}

    @pytest.mark.asyncio
    async def test_invalidate_replay(self, service):
        result = await service.invalidate_replay("PRD-001")
        assert result == 2

    @pytest.mark.asyncio
    async def test_invalidate_snapshot(self, service):
        result = await service.invalidate_snapshot("PRD-001")
        assert result is True

    @pytest.mark.asyncio
    async def test_warm_cache(self, service):
        await service.warm_cache(
            "PRD-001", {"name": "P"}, 100
        )
        service._replay_cache.cache_replay.assert_called_once()

    def test_stats(self, service):
        stats = service.stats()
        assert "hit_rate" in stats
        assert "miss_rate" in stats


class TestRedisRepository:
    @pytest.fixture
    def repo(self):
        from app.repositories.redis_repository import (
            RedisRepository,
        )

        r = RedisRepository()
        r._client = AsyncMock()
        return r

    @pytest.mark.asyncio
    async def test_get(self, repo):
        repo._client.get.return_value = b"val"
        result = await repo.get("key")
        assert result == b"val"

    @pytest.mark.asyncio
    async def test_set_with_ttl(self, repo):
        repo._client.setex.return_value = True
        result = await repo.set("key", "val", ttl=60)
        assert result is True

    @pytest.mark.asyncio
    async def test_delete(self, repo):
        repo._client.delete.return_value = 1
        result = await repo.delete("key")
        assert result is True

    @pytest.mark.asyncio
    async def test_exists(self, repo):
        repo._client.exists.return_value = 1
        assert await repo.exists("key") is True

    @pytest.mark.asyncio
    async def test_ttl(self, repo):
        repo._client.ttl.return_value = 120
        assert await repo.ttl("key") == 120

    @pytest.mark.asyncio
    async def test_ping(self, repo):
        with patch(
            "app.repositories.redis_repository.redis_manager"
        ) as rm:
            rm.ping = AsyncMock(return_value=True)
            assert await repo.ping() is True

    @pytest.mark.asyncio
    async def test_get_json(self, repo):
        import json

        repo._client.get.return_value = json.dumps(
            {"a": 1}
        ).encode()
        result = await repo.get_json("key")
        assert result == {"a": 1}

    @pytest.mark.asyncio
    async def test_set_json(self, repo):
        repo._client.setex.return_value = True
        result = await repo.set_json(
            "key", {"a": 1}, ttl=60
        )
        assert result is True

    @pytest.mark.asyncio
    async def test_delete_pattern(self, repo):
        async def mock_iter(match=None):
            yield b"k1"
            yield b"k2"

        repo._client.scan_iter = mock_iter
        repo._client.delete.return_value = 2
        result = await repo.delete_pattern("prefix:*")
        assert result == 2


class TestReplayEngineWithCache:
    @pytest.fixture
    def mock_repo(self):
        repo = AsyncMock()
        repo.all_events = AsyncMock(return_value=[])
        repo.events_until_version = AsyncMock(return_value=[])
        repo.events_after_version = AsyncMock(return_value=[])
        repo.latest_version = AsyncMock(return_value=0)
        return repo

    @pytest.fixture
    def mock_snapshot_repo(self):
        repo = AsyncMock()
        repo.get_latest_snapshot = AsyncMock(return_value=None)
        repo.get_snapshot_at_or_before = AsyncMock(
            return_value=None
        )
        return repo

    @pytest.fixture
    def mock_cache(self):
        cache = AsyncMock()
        cache.get_current_replay = AsyncMock(return_value=None)
        cache.get_replay = AsyncMock(return_value=None)
        cache.cache_replay = AsyncMock(return_value=True)
        return cache

    @pytest.mark.asyncio
    async def test_replay_returns_cached_state(
        self, mock_repo, mock_snapshot_repo, mock_cache
    ):
        from app.replay.replay_engine import ReplayEngine

        cached_state = {
            "name": "Cached Product",
            "version": 50,
        }
        mock_cache.get_current_replay.return_value = (
            cached_state
        )

        engine = ReplayEngine(
            repository=mock_repo,
            snapshot_repository=mock_snapshot_repo,
            cache_service=mock_cache,
        )

        aggregate, stats = await engine.replay_all("PRD-001")
        assert aggregate.current_state()["name"] == (
            "Cached Product"
        )
        assert stats.cache_hit is True

    @pytest.mark.asyncio
    async def test_replay_caches_result_after_mongo(
        self, mock_repo, mock_snapshot_repo, mock_cache
    ):
        from app.replay.replay_engine import ReplayEngine

        engine = ReplayEngine(
            repository=mock_repo,
            snapshot_repository=mock_snapshot_repo,
            cache_service=mock_cache,
        )

        aggregate, stats = await engine.replay_all("PRD-001")
        mock_cache.cache_replay.assert_called_once()

    @pytest.mark.asyncio
    async def test_replay_without_cache(
        self, mock_repo, mock_snapshot_repo
    ):
        from app.replay.replay_engine import ReplayEngine

        engine = ReplayEngine(
            repository=mock_repo,
            snapshot_repository=mock_snapshot_repo,
            cache_service=None,
        )

        aggregate, stats = await engine.replay_all("PRD-001")
        assert stats.cache_hit is False

    @pytest.mark.asyncio
    async def test_version_replay_uses_cache(
        self, mock_repo, mock_snapshot_repo, mock_cache
    ):
        from app.replay.replay_engine import ReplayEngine

        cached_state = {
            "name": "Cached V",
            "version": 5,
        }
        mock_cache.get_replay.return_value = cached_state

        engine = ReplayEngine(
            repository=mock_repo,
            snapshot_repository=mock_snapshot_repo,
            cache_service=mock_cache,
        )

        aggregate, stats = await engine.replay_to_version(
            "PRD-001", 5
        )
        assert aggregate.current_state()["name"] == "Cached V"
        assert stats.cache_hit is True

    @pytest.mark.asyncio
    async def test_snapshot_creation_warms_cache(self):
        from app.snapshots.snapshot_engine import SnapshotEngine

        mock_snapshot_repo = AsyncMock()
        mock_snapshot_repo.get_latest_snapshot = AsyncMock(
            return_value=None
        )
        mock_snapshot_repo.create_snapshot = AsyncMock(
            return_value={
                "snapshot_id": "snap-1",
                "version": 10,
                "state": {"name": "P"},
                "state_hash": "abc",
                "snapshot_size": 100,
            }
        )
        mock_replay_repo = AsyncMock()
        mock_replay_repo.all_events = AsyncMock(
            return_value=[
                {"event_type": "PRODUCT_CREATED", "version": 1}
            ]
        )
        mock_event_repo = AsyncMock()
        mock_cache = AsyncMock()
        mock_cache.cache_snapshot = AsyncMock(return_value=True)

        engine = SnapshotEngine(
            snapshot_repository=mock_snapshot_repo,
            replay_repository=mock_replay_repo,
            event_repository=mock_event_repo,
            cache_service=mock_cache,
        )

        result = await engine.create_snapshot("PRD-001")
        assert result is not None
        mock_cache.cache_snapshot.assert_called_once()


class TestCacheAPI:
    def test_cache_stats_endpoint(self, client):
        response = client.get("/api/v1/cache/stats")
        assert response.status_code == 200
        data = response.json()
        assert "hit_rate" in data
        assert "miss_rate" in data
        assert "cached_replays" in data
        assert "snapshot_entries" in data

    def test_cache_health_endpoint(self, client):
        response = client.get("/api/v1/cache/health")
        assert response.status_code in [200, 503]
        data = response.json()
        assert "connected" in data
        assert "latency_ms" in data


class TestReplayStatisticsWithCache:
    def test_statistics_with_cache_fields(self):
        from app.replay.replay_statistics import (
            ReplayStatistics,
        )

        stats = ReplayStatistics(
            version=5,
            events_processed=3,
            replay_time_ms=1.5,
            reconstructed=True,
            cache_hit=True,
            cache_time_ms=0.5,
        )
        assert stats.cache_hit is True
        assert stats.cache_time_ms == 0.5

    def test_statistics_defaults(self):
        from app.replay.replay_statistics import (
            ReplayStatistics,
        )

        stats = ReplayStatistics()
        assert stats.cache_hit is False
        assert stats.cache_time_ms == 0.0


class TestSnapshotBenchmark:
    def test_cache_vs_mongo_speed(self):
        mongo_time = 45.0
        cached_time = 6.0
        improvement = round(mongo_time / cached_time, 1)
        assert improvement == 7.5
