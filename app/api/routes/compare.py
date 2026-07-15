import logging

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.auth.dependencies import get_current_active_user
from app.core.dependencies import get_compare_service
from app.core.rate_limiter import limiter
from app.diff.compare_service import CompareService
from app.schemas.comparison import ComparisonResponse, JsonPatchResponse

router = APIRouter(prefix="/products", tags=["Compare"])
logger = logging.getLogger("chronos.compare_routes")


@router.get(
    "/{product_id}/compare",
    response_model=ComparisonResponse,
)
@limiter.limit("10/minute")
async def compare_versions(
    request: Request,
    product_id: str,
    from_version: int = Query(
        ..., alias="from", ge=1, description="Source version"
    ),
    to_version: int = Query(
        ..., alias="to", ge=1, description="Target version"
    ),
    service: CompareService = Depends(get_compare_service),
    current_user: dict = Depends(get_current_active_user),
):
    try:
        return await service.compare_versions(
            product_id, from_version, to_version
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from None
    except Exception:
        logger.exception("Compare versions failed")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product {product_id} not found",
        ) from None


@router.get(
    "/{product_id}/compare/time",
    response_model=ComparisonResponse,
)
@limiter.limit("10/minute")
async def compare_timestamps(
    request: Request,
    product_id: str,
    from_time: str = Query(
        ..., alias="from", description="Source timestamp (ISO format)"
    ),
    to_time: str = Query(
        ..., alias="to", description="Target timestamp (ISO format)"
    ),
    service: CompareService = Depends(get_compare_service),
    current_user: dict = Depends(get_current_active_user),
):
    try:
        return await service.compare_timestamps(
            product_id, from_time, to_time
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from None
    except Exception:
        logger.exception("Compare timestamps failed")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product {product_id} not found",
        ) from None


@router.get(
    "/{product_id}/compare/current",
    response_model=ComparisonResponse,
)
@limiter.limit("10/minute")
async def compare_current(
    request: Request,
    product_id: str,
    version: int = Query(
        ..., ge=1, description="Historical version to compare"
    ),
    service: CompareService = Depends(get_compare_service),
    current_user: dict = Depends(get_current_active_user),
):
    try:
        return await service.compare_current(
            product_id, version
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from None
    except Exception:
        logger.exception("Compare current failed")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product {product_id} not found",
        ) from None


@router.get(
    "/{product_id}/compare/patch",
    response_model=JsonPatchResponse,
)
@limiter.limit("10/minute")
async def compare_json_patch(
    request: Request,
    product_id: str,
    from_version: int = Query(
        ..., alias="from", ge=1, description="Source version"
    ),
    to_version: int = Query(
        ..., alias="to", ge=1, description="Target version"
    ),
    service: CompareService = Depends(get_compare_service),
    current_user: dict = Depends(get_current_active_user),
):
    try:
        patches = await service.json_patch_versions(
            product_id, from_version, to_version
        )
        return JsonPatchResponse(patches=patches)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from None
    except Exception:
        logger.exception("JSON patch failed")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product {product_id} not found",
        ) from None
