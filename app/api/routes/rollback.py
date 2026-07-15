import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.auth.dependencies import require_role
from app.auth.rbac import Role
from app.core.dependencies import (
    get_request_context,
    get_rollback_service,
)
from app.core.rate_limiter import limiter
from app.exceptions import (
    InvalidRollbackException,
    InvalidVersionException,
    ProductNotFoundException,
    RestoreFailedException,
)
from app.rollback.rollback_service import RollbackService
from app.schemas.rollback import (
    ExecuteRollbackRequest,
    ExecuteRollbackResponse,
    PreviewRollbackRequest,
    PreviewRollbackResponse,
    RollbackTimestampRequest,
)

router = APIRouter(prefix="/products", tags=["Rollback"])
logger = logging.getLogger("chronos.rollback_routes")


@router.post(
    "/{product_id}/rollback/preview",
    response_model=PreviewRollbackResponse,
)
@limiter.limit("20/minute")
async def preview_rollback(
    request: Request,
    product_id: str,
    body: PreviewRollbackRequest,
    service: RollbackService = Depends(get_rollback_service),
    current_user: dict = Depends(require_role(Role.ADMIN, Role.AUDITOR)),
):
    try:
        return await service.preview_rollback(
            product_id, body.target_version
        )
    except InvalidVersionException as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from None
    except InvalidRollbackException as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from None
    except ProductNotFoundException as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from None


@router.post(
    "/{product_id}/rollback",
    response_model=ExecuteRollbackResponse,
)
@limiter.limit("10/minute")
async def execute_rollback(
    request: Request,
    product_id: str,
    body: ExecuteRollbackRequest,
    service: RollbackService = Depends(get_rollback_service),
    ctx: dict = Depends(get_request_context),
    current_user: dict = Depends(require_role(Role.ADMIN)),
):
    try:
        return await service.execute_rollback(
            aggregate_id=body.aggregate_id,
            target_version=body.target_version,
            reason=body.reason,
            correlation_id=ctx.get("correlation_id"),
            trace_id=ctx.get("trace_id"),
            user_id=ctx.get("user_id"),
        )
    except InvalidVersionException as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from None
    except InvalidRollbackException as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from None
    except ProductNotFoundException as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from None
    except RestoreFailedException as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from None


@router.post(
    "/{product_id}/rollback/time",
    response_model=ExecuteRollbackResponse,
)
@limiter.limit("10/minute")
async def execute_rollback_timestamp(
    request: Request,
    product_id: str,
    body: RollbackTimestampRequest,
    service: RollbackService = Depends(get_rollback_service),
    ctx: dict = Depends(get_request_context),
    current_user: dict = Depends(require_role(Role.ADMIN)),
):
    try:
        return await service.execute_rollback_timestamp(
            aggregate_id=body.aggregate_id,
            timestamp=body.timestamp,
            reason=body.reason,
            correlation_id=ctx.get("correlation_id"),
            trace_id=ctx.get("trace_id"),
            user_id=ctx.get("user_id"),
        )
    except InvalidVersionException as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from None
    except InvalidRollbackException as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from None
    except ProductNotFoundException as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from None
    except RestoreFailedException as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from None
