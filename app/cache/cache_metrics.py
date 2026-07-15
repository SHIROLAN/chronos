import time
from dataclasses import dataclass, field


@dataclass
class CacheMetrics:
    hits: int = 0
    misses: int = 0
    replay_hits: int = 0
    snapshot_hits: int = 0
    total_replay_time_ms: float = 0.0
    total_cache_time_ms: float = 0.0
    operations: int = 0
    errors: int = 0
    _last_reset: float = field(
        default_factory=time.monotonic, repr=False
    )

    @property
    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return (
            round(self.hits / total * 100, 1)
            if total > 0
            else 0.0
        )

    @property
    def miss_rate(self) -> float:
        total = self.hits + self.misses
        return (
            round(self.misses / total * 100, 1)
            if total > 0
            else 0.0
        )

    @property
    def average_replay_time_ms(self) -> float:
        return (
            round(
                self.total_replay_time_ms / self.operations, 2
            )
            if self.operations > 0
            else 0.0
        )

    @property
    def average_cache_time_ms(self) -> float:
        return (
            round(self.total_cache_time_ms / self.operations, 2)
            if self.operations > 0
            else 0.0
        )

    def record_hit(self, is_replay: bool = False) -> None:
        self.hits += 1
        if is_replay:
            self.replay_hits += 1

    def record_miss(self) -> None:
        self.misses += 1

    def record_snapshot_hit(self) -> None:
        self.snapshot_hits += 1

    def record_operation(
        self, duration_ms: float, cache_duration_ms: float = 0.0
    ) -> None:
        self.operations += 1
        self.total_replay_time_ms += duration_ms
        self.total_cache_time_ms += cache_duration_ms

    def record_error(self) -> None:
        self.errors += 1

    def reset(self) -> None:
        self.hits = 0
        self.misses = 0
        self.replay_hits = 0
        self.snapshot_hits = 0
        self.total_replay_time_ms = 0.0
        self.total_cache_time_ms = 0.0
        self.operations = 0
        self.errors = 0
        self._last_reset = time.monotonic()

    def to_dict(self) -> dict:
        return {
            "hit_rate": self.hit_rate,
            "miss_rate": self.miss_rate,
            "total_hits": self.hits,
            "total_misses": self.misses,
            "replay_cache_hits": self.replay_hits,
            "snapshot_cache_hits": self.snapshot_hits,
            "average_replay_time_ms": self.average_replay_time_ms,
            "average_cache_time_ms": self.average_cache_time_ms,
            "total_operations": self.operations,
            "errors": self.errors,
        }


cache_metrics = CacheMetrics()
