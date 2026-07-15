import logging

from app.circuit_breaker.breaker import CircuitBreaker, registry

logger = logging.getLogger("chronos.circuit_breaker_setup")

_mongo_breaker: CircuitBreaker | None = None
_redis_breaker: CircuitBreaker | None = None
_kafka_breaker: CircuitBreaker | None = None
_replay_breaker: CircuitBreaker | None = None
_snapshot_breaker: CircuitBreaker | None = None


def get_mongo_breaker() -> CircuitBreaker:
    global _mongo_breaker
    if _mongo_breaker is None:
        _mongo_breaker = registry.get_or_create(
            "mongodb",
            failure_threshold=3,
            recovery_timeout=10.0,
            success_threshold=2,
        )
    return _mongo_breaker


def get_redis_breaker() -> CircuitBreaker:
    global _redis_breaker
    if _redis_breaker is None:
        _redis_breaker = registry.get_or_create(
            "redis",
            failure_threshold=5,
            recovery_timeout=15.0,
            success_threshold=2,
        )
    return _redis_breaker


def get_kafka_breaker() -> CircuitBreaker:
    global _kafka_breaker
    if _kafka_breaker is None:
        _kafka_breaker = registry.get_or_create(
            "kafka",
            failure_threshold=3,
            recovery_timeout=30.0,
            success_threshold=2,
        )
    return _kafka_breaker


def get_replay_breaker() -> CircuitBreaker:
    global _replay_breaker
    if _replay_breaker is None:
        _replay_breaker = registry.get_or_create(
            "replay",
            failure_threshold=5,
            recovery_timeout=20.0,
            success_threshold=3,
        )
    return _replay_breaker


def get_snapshot_breaker() -> CircuitBreaker:
    global _snapshot_breaker
    if _snapshot_breaker is None:
        _snapshot_breaker = registry.get_or_create(
            "snapshot",
            failure_threshold=3,
            recovery_timeout=60.0,
            success_threshold=2,
        )
    return _snapshot_breaker
