import logging

from fastapi import APIRouter, Depends, Query, Request, status
from fastapi.responses import JSONResponse

from app.auth.dependencies import get_current_active_user, require_role
from app.auth.rbac import Role
from app.core.dependencies import get_product_service, get_request_context
from app.core.rate_limiter import limiter
from app.exceptions import ProductNotFoundException
from app.schemas.product import (
    CreateProductRequest,
    ProductResponse,
    UpdateProductRequest,
)
from app.services.product_service import ProductService

router = APIRouter(prefix="/products", tags=["Products"])
logger = logging.getLogger("chronos.products")


def _to_response(product) -> ProductResponse:
    return ProductResponse(
        product_id=product.product_id,
        name=product.name,
        description=product.description,
        price=product.price,
        stock=product.stock,
        category=product.category,
        status=product.status,
        version=product.version,
        created_at=product.created_at,
        updated_at=product.updated_at,
        deleted_at=product.deleted_at,
    )


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("100/minute")
async def create_product(
    request: Request,
    body: CreateProductRequest,
    service: ProductService = Depends(get_product_service),
    ctx: dict = Depends(get_request_context),
    current_user: dict = Depends(require_role(Role.ADMIN, Role.AUDITOR)),
):
    product = await service.create_product(body.model_dump(), **ctx)
    return _to_response(product)


@router.get("", response_model=list[ProductResponse])
@limiter.limit("1000/minute")
async def list_products(
    request: Request,
    category: str | None = Query(None),
    status: str | None = Query(None),
    min_price: float | None = Query(None, ge=0),
    max_price: float | None = Query(None, ge=0),
    search: str | None = Query(None),
    service: ProductService = Depends(get_product_service),
    current_user: dict = Depends(get_current_active_user),
):
    filters = {k: v for k, v in {
        "category": category,
        "status": status,
        "min_price": min_price,
        "max_price": max_price,
        "search": search,
    }.items() if v is not None}
    products = await service.get_products(filters or None)
    return [_to_response(p) for p in products]


@router.get("/{product_id}", response_model=ProductResponse)
@limiter.limit("1000/minute")
async def get_product(
    request: Request,
    product_id: str,
    service: ProductService = Depends(get_product_service),
    current_user: dict = Depends(get_current_active_user),
):
    try:
        product = await service.get_product(product_id)
        return _to_response(product)
    except ProductNotFoundException:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": f"Product {product_id} not found"},
        )


@router.patch("/{product_id}", response_model=ProductResponse)
@limiter.limit("100/minute")
async def update_product(
    request: Request,
    product_id: str,
    body: UpdateProductRequest,
    service: ProductService = Depends(get_product_service),
    ctx: dict = Depends(get_request_context),
    current_user: dict = Depends(require_role(Role.ADMIN, Role.AUDITOR)),
):
    update_data = {k: v for k, v in body.model_dump().items() if v is not None}
    try:
        product = await service.update_product(product_id, update_data, **ctx)
        return _to_response(product)
    except ProductNotFoundException:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": f"Product {product_id} not found"},
        )


@router.delete("/{product_id}", response_model=ProductResponse)
@limiter.limit("100/minute")
async def delete_product(
    request: Request,
    product_id: str,
    service: ProductService = Depends(get_product_service),
    ctx: dict = Depends(get_request_context),
    current_user: dict = Depends(require_role(Role.ADMIN)),
):
    try:
        product = await service.delete_product(product_id, **ctx)
        return _to_response(product)
    except ProductNotFoundException:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": f"Product {product_id} not found"},
        )
