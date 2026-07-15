import logging

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from app.auth.dependencies import require_admin
from app.core.dependencies import get_outbox_service
from app.core.rate_limiter import limiter
from app.outbox.service import OutboxService

router = APIRouter(prefix="/outbox", tags=["Outbox"])
logger = logging.getLogger("chronos.outbox_routes")


@router.get("/stats")
@limiter.limit("60/minute")
async def outbox_stats(
    request: Request,
    service: OutboxService = Depends(get_outbox_service),
    current_user: dict = Depends(require_admin()),
):
    stats = await service.get_stats()
    return JSONResponse(content=stats)


@router.post("/cleanup")
@limiter.limit("10/minute")
async def outbox_cleanup(
    request: Request,
    days: int = 7,
    service: OutboxService = Depends(get_outbox_service),
    current_user: dict = Depends(require_admin()),
):
    deleted = await service.cleanup_old(days)
    return JSONResponse(
        content={"deleted": deleted, "retention_days": days}
    )
