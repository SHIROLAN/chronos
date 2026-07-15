import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.auth.dependencies import get_current_active_user, require_role
from app.auth.rbac import Role
from app.core.dependencies import get_snapshot_service
from app.core.rate_limiter import limiter
from app.schemas.snapshot import (
    CreateSnapshotResponse,
    SnapshotHistoryResponse,
    SnapshotResponse,
    SnapshotStatsResponse,
)
from app.snapshots.snapshot_service import SnapshotService

router = APIRouter(prefix="/snapshots", tags=["Snapshots"])
logger = logging.getLogger("chronos.snapshot_routes")


@router.post(
    "/{aggregate_id}",
    response_model=CreateSnapshotResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("10/minute")
async def create_snapshot(
    request: Request,
    aggregate_id: str,
    service: SnapshotService = Depends(
        get_snapshot_service
    ),
    current_user: dict = Depends(require_role(Role.ADMIN, Role.AUDITOR)),
):
    result = await service.create_manual_snapshot(
        aggregate_id
    )
    return CreateSnapshotResponse(**result)


@router.get(
    "/stats",
    response_model=SnapshotStatsResponse,
)
@limiter.limit("1000/minute")
async def get_snapshot_statistics(
    request: Request,
    service: SnapshotService = Depends(
        get_snapshot_service
    ),
    current_user: dict = Depends(get_current_active_user),
):
    stats = await service.get_statistics()
    return SnapshotStatsResponse(**stats)


@router.get(
    "/{aggregate_id}",
    response_model=SnapshotResponse,
)
@limiter.limit("1000/minute")
async def get_latest_snapshot(
    request: Request,
    aggregate_id: str,
    service: SnapshotService = Depends(
        get_snapshot_service
    ),
    current_user: dict = Depends(get_current_active_user),
):
    snapshot = await service.get_latest_snapshot(
        aggregate_id
    )
    if snapshot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No snapshots found for {aggregate_id}",
        )
    return SnapshotResponse(**snapshot)


@router.get(
    "/{aggregate_id}/history",
    response_model=list[SnapshotHistoryResponse],
)
@limiter.limit("1000/minute")
async def get_snapshot_history(
    request: Request,
    aggregate_id: str,
    service: SnapshotService = Depends(
        get_snapshot_service
    ),
    current_user: dict = Depends(get_current_active_user),
):
    history = await service.get_snapshot_history(
        aggregate_id
    )
    return [SnapshotHistoryResponse(**h) for h in history]
