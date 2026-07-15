import logging

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from app.auth.dependencies import require_admin
from app.circuit_breaker.breaker import registry as cb_registry
from app.core.rate_limiter import limiter

router = APIRouter(prefix="/circuit-breakers", tags=["CircuitBreakers"])
logger = logging.getLogger("chronos.circuit_breaker_routes")


@router.get("")
@limiter.limit("120/minute")
async def list_circuit_breakers(
    request: Request,
    current_user: dict = Depends(require_admin()),
):
    breakers = cb_registry.get_all()
    return JSONResponse(content={"circuit_breakers": breakers})


@router.post("/reset")
@limiter.limit("10/minute")
async def reset_all_circuit_breakers(
    request: Request,
    current_user: dict = Depends(require_admin()),
):
    cb_registry.reset_all()
    return JSONResponse(
        content={"message": "All circuit breakers reset"}
    )
