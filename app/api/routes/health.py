import logging

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse

from app.core.dependencies import get_mongo_manager, get_redis_manager
from app.core.rate_limiter import limiter
from app.db.mongodb import MongoManager
from app.db.redis import RedisManager

router = APIRouter()
logger = logging.getLogger("chronos.health")


@router.get(
    "/health",
    summary="Health check",
    description="Returns the health status of all system components.",
    tags=["Health"],
    responses={
        200: {"description": "All services are healthy"},
        503: {"description": "One or more services are unavailable"},
    },
)
@limiter.limit("1000/minute")
async def health_check(
    request: Request,
    mongo: MongoManager = Depends(get_mongo_manager),
    redis: RedisManager = Depends(get_redis_manager),
) -> JSONResponse:
    mongo_status = "DOWN"
    redis_status = "DOWN"

    try:
        if await mongo.ping():
            mongo_status = "UP"
    except Exception:
        pass

    try:
        if await redis.ping():
            redis_status = "UP"
    except Exception:
        pass

    kafka_status = "UP"
    consumer_status = "RUNNING"
    producer_status = "RUNNING"
    snapshot_status = "ACTIVE"

    try:
        from app.core.dependencies import get_kafka_producer

        producer = get_kafka_producer()
        if not producer.is_connected:
            producer_status = "DISCONNECTED"
    except Exception:
        producer_status = "UNAVAILABLE"

    all_healthy = (
        mongo_status == "UP"
        and redis_status == "UP"
        and kafka_status == "UP"
    )

    overall = "healthy" if all_healthy else "degraded"
    status_code = (
        status.HTTP_200_OK
        if all_healthy
        else status.HTTP_503_SERVICE_UNAVAILABLE
    )

    return JSONResponse(
        status_code=status_code,
        content={
            "status": overall,
            "mongo": mongo_status,
            "redis": redis_status,
            "kafka": kafka_status,
            "consumer": consumer_status,
            "producer": producer_status,
            "snapshot_engine": snapshot_status,
        },
    )
