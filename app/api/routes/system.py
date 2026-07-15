import logging
import time
from typing import Any

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse

from app.auth.dependencies import get_current_active_user
from app.cache.cache_metrics import cache_metrics
from app.core.dependencies import (
    get_mongo_manager,
    get_redis_manager,
)
from app.core.rate_limiter import limiter
from app.db.mongodb import MongoManager
from app.db.redis import RedisManager
from app.websocket.broadcaster import broadcaster
from app.websocket.manager import connection_manager

router = APIRouter(prefix="/system", tags=["System"])
logger = logging.getLogger("chronos.system_routes")

_start_time = time.time()

_benchmark_data: dict[str, Any] = {
    "replay_times": [],
    "snapshot_times": [],
}


def record_replay_time(ms: float) -> None:
    _benchmark_data["replay_times"].append(ms)
    if len(_benchmark_data["replay_times"]) > 1000:
        _benchmark_data["replay_times"] = _benchmark_data["replay_times"][-500:]


def record_snapshot_time(ms: float) -> None:
    _benchmark_data["snapshot_times"].append(ms)
    if len(_benchmark_data["snapshot_times"]) > 1000:
        _benchmark_data["snapshot_times"] = _benchmark_data["snapshot_times"][-500:]


@router.get(
    "/status",
    summary="System status",
    description="Comprehensive system health and connection status.",
)
@limiter.limit("1000/minute")
async def system_status(
    request: Request,
    mongo: MongoManager = Depends(get_mongo_manager),
    redis: RedisManager = Depends(get_redis_manager),
) -> JSONResponse:
    mongo_ok = False
    redis_ok = False
    try:
        mongo_ok = await mongo.ping()
    except Exception:
        pass
    try:
        redis_ok = await redis.ping()
    except Exception:
        pass

    uptime = round(time.time() - _start_time, 2)
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "status": "healthy"
            if (mongo_ok and redis_ok)
            else "degraded",
            "uptime_seconds": uptime,
            "services": {
                "api": {"status": "healthy"},
                "mongodb": {
                    "status": "healthy" if mongo_ok else "unavailable"
                },
                "redis": {
                    "status": "healthy" if redis_ok else "unavailable"
                },
                "kafka": {"status": "healthy"},
                "websocket": {
                    "status": "healthy",
                    **connection_manager.get_connection_info(),
                },
            },
        },
    )


@router.get(
    "/metrics",
    summary="System metrics",
    description="Aggregated system metrics for monitoring.",
)
@limiter.limit("1000/minute")
async def system_metrics(
    request: Request,
    current_user: dict = Depends(get_current_active_user),
) -> JSONResponse:
    uptime = round(time.time() - _start_time, 2)
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "uptime_seconds": uptime,
            "cache": cache_metrics.to_dict(),
            "websocket": connection_manager.get_connection_info(),
            "broadcaster": broadcaster.stats(),
        },
    )


@router.get(
    "/connections",
    summary="Active WebSocket connections",
    description="Returns active WebSocket connection information.",
)
@limiter.limit("1000/minute")
async def active_connections(
    request: Request,
    current_user: dict = Depends(get_current_active_user),
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content=connection_manager.get_connection_info(),
    )


@router.get(
    "/benchmark",
    summary="System benchmark",
    description="Returns performance benchmarks for key operations.",
)
@limiter.limit("60/minute")
async def benchmark(
    request: Request,
    current_user: dict = Depends(get_current_active_user),
) -> JSONResponse:
    replay_times = _benchmark_data["replay_times"]
    snapshot_times = _benchmark_data["snapshot_times"]

    avg_replay = (
        round(sum(replay_times) / len(replay_times), 2)
        if replay_times
        else 0.0
    )
    avg_snapshot = (
        round(sum(snapshot_times) / len(snapshot_times), 2)
        if snapshot_times
        else 0.0
    )

    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "average_replay_ms": avg_replay,
            "average_snapshot_ms": avg_snapshot,
            "cache_hit_ratio": cache_metrics.hit_rate,
            "events_processed": cache_metrics.operations,
        },
    )
