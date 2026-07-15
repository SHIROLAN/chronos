import logging

from fastapi import APIRouter, Depends, Query, Request, status
from fastapi.responses import JSONResponse

from app.auth.dependencies import get_current_active_user
from app.core.dependencies import get_event_repository
from app.core.rate_limiter import limiter
from app.repositories.event_repository import EventRepository

router = APIRouter(prefix="/events", tags=["Events"])
logger = logging.getLogger("chronos.event_routes")


@router.get("/product/{aggregate_id}")
@limiter.limit("1000/minute")
async def get_product_events(
    request: Request,
    aggregate_id: str,
    repo: EventRepository = Depends(get_event_repository),
    current_user: dict = Depends(get_current_active_user),
):
    return await repo.get_events_by_aggregate(aggregate_id)


@router.get("/{event_id}")
@limiter.limit("1000/minute")
async def get_event(
    request: Request,
    event_id: str,
    repo: EventRepository = Depends(get_event_repository),
    current_user: dict = Depends(get_current_active_user),
):
    event = await repo.get_event(event_id)
    if not event:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": f"Event {event_id} not found"},
        )
    return event


@router.get("")
@limiter.limit("1000/minute")
async def list_events(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    event_type: str | None = Query(None, description="Filter by event type"),
    aggregate_id: str | None = Query(None, description="Filter by aggregate ID"),
    date_from: str | None = Query(None, description="Start date (ISO format)"),
    date_to: str | None = Query(None, description="End date (ISO format)"),
    repo: EventRepository = Depends(get_event_repository),
    current_user: dict = Depends(get_current_active_user),
):
    return await repo.get_events(
        page=page,
        limit=limit,
        event_type=event_type,
        aggregate_id=aggregate_id,
        date_from=date_from,
        date_to=date_to,
    )
