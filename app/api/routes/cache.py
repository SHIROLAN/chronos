import logging

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse

from app.cache.cache_metrics import cache_metrics
from app.cache.redis_cache import RedisCache
from app.core.dependencies import get_redis_cache
from app.core.rate_limiter import limiter

router = APIRouter(prefix="/cache", tags=["Cache"])
logger = logging.getLogger("chronos.cache_routes")


@router.get(
    "/stats",
    summary="Cache statistics",
    description="Returns cache hit/miss rates and performance metrics.",
)
@limiter.limit("1000/minute")
async def get_cache_stats(request: Request) -> dict:
    return {
        "hit_rate": cache_metrics.hit_rate,
        "miss_rate": cache_metrics.miss_rate,
        "cached_replays": cache_metrics.replay_hits,
        "snapshot_entries": cache_metrics.snapshot_hits,
        "total_hits": cache_metrics.hits,
        "total_misses": cache_metrics.misses,
        "total_operations": cache_metrics.operations,
        "errors": cache_metrics.errors,
        "average_replay_time_ms": (
            cache_metrics.average_replay_time_ms
        ),
        "average_cache_time_ms": (
            cache_metrics.average_cache_time_ms
        ),
    }


@router.get(
    "/health",
    summary="Redis health check",
    description="Returns Redis connection status and latency.",
    responses={
        200: {"description": "Redis is connected"},
        503: {"description": "Redis is unavailable"},
    },
)
@limiter.limit("1000/minute")
async def cache_health(
    request: Request,
    cache: RedisCache = Depends(get_redis_cache),
) -> JSONResponse:
    info = await cache.health_check()
    if info.get("connected"):
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content=info,
        )
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content=info,
    )
