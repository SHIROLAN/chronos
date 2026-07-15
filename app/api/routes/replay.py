import logging

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.core.dependencies import get_replay_service
from app.core.rate_limiter import limiter
from app.exceptions import ProductNotFoundException
from app.replay.replay_service import ReplayService
from app.schemas.replay import (
    CompareResponse,
    ReplayResultResponse,
    ReplayStateResponse,
    ReplayStatisticsResponse,
    TimelineEventResponse,
)

router = APIRouter(prefix="/products", tags=["Replay"])
logger = logging.getLogger("chronos.replay_routes")


@router.get(
    "/{product_id}/state",
    response_model=ReplayResultResponse,
)
@limiter.limit("10/minute")
async def get_product_current_state(
    request: Request,
    product_id: str,
    service: ReplayService = Depends(get_replay_service),
):
    try:
        state, stats = await service.get_current_state(product_id)
        return ReplayResultResponse(
            state=ReplayStateResponse(**state),
            statistics=ReplayStatisticsResponse(**stats.model_dump()),
        )
    except ProductNotFoundException as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from None


@router.get(
    "/{product_id}/state/version/{version}",
    response_model=ReplayResultResponse,
)
@limiter.limit("10/minute")
async def get_product_state_at_version(
    request: Request,
    product_id: str,
    version: int,
    service: ReplayService = Depends(get_replay_service),
):
    if version < 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Version must be >= 1",
        )
    try:
        state, stats = await service.get_state_at_version(
            product_id, version
        )
        return ReplayResultResponse(
            state=ReplayStateResponse(**state),
            statistics=ReplayStatisticsResponse(**stats.model_dump()),
        )
    except ProductNotFoundException as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from None


@router.get(
    "/{product_id}/state/time",
    response_model=ReplayResultResponse,
)
@limiter.limit("10/minute")
async def get_product_state_at_timestamp(
    request: Request,
    product_id: str,
    timestamp: str = Query(..., description="ISO format timestamp"),
    service: ReplayService = Depends(get_replay_service),
):
    try:
        state, stats = await service.get_state_at_timestamp(
            product_id, timestamp
        )
        return ReplayResultResponse(
            state=ReplayStateResponse(**state),
            statistics=ReplayStatisticsResponse(**stats.model_dump()),
        )
    except ProductNotFoundException as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from None


@router.get(
    "/{product_id}/timeline",
    response_model=list[TimelineEventResponse],
)
@limiter.limit("10/minute")
async def get_product_timeline(
    request: Request,
    product_id: str,
    service: ReplayService = Depends(get_replay_service),
):
    try:
        events = await service.get_timeline(product_id)
        return [TimelineEventResponse(**e) for e in events]
    except ProductNotFoundException as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from None


@router.get(
    "/{product_id}/compare",
    response_model=CompareResponse,
)
@limiter.limit("10/minute")
async def compare_product_versions(
    request: Request,
    product_id: str,
    version_a: int = Query(..., ge=1, description="First version"),
    version_b: int = Query(..., ge=1, description="Second version"),
    service: ReplayService = Depends(get_replay_service),
):
    try:
        result = await service.compare_versions(
            product_id, version_a, version_b
        )
        return CompareResponse(**result)
    except ProductNotFoundException as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from None
