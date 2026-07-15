import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse

from app.auth.dependencies import get_current_user, require_admin
from app.auth.jwt_service import JWTService
from app.auth.password import hash_password, verify_password
from app.auth.rbac import Role
from app.db.mongodb import mongo_manager
from app.observability.metrics import metrics as prom_metrics

logger = logging.getLogger("chronos.auth_routes")

router = APIRouter(prefix="/auth", tags=["Auth"])

_jwt = JWTService()

MOCK_USERS: dict[str, dict] = {
    "admin": {
        "user_id": "admin",
        "password_hash": hash_password("admin123"),
        "role": Role.ADMIN,
    },
    "auditor": {
        "user_id": "auditor",
        "password_hash": hash_password("auditor123"),
        "role": Role.AUDITOR,
    },
    "viewer": {
        "user_id": "viewer",
        "password_hash": hash_password("viewer123"),
        "role": Role.VIEWER,
    },
}


@router.post("/login")
async def login(request: Request):
    body = await request.json()
    username = body.get("username", "")
    password = body.get("password", "")

    user = MOCK_USERS.get(username)
    if not user or not verify_password(password, user["password_hash"]):
        prom_metrics.auth_login_attempts_total.labels(status="failure").inc()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    access_token = _jwt.create_access_token(
        subject=user["user_id"],
        role=user["role"],
    )
    refresh_token = _jwt.create_refresh_token(
        subject=user["user_id"],
    )

    prom_metrics.auth_login_attempts_total.labels(status="success").inc()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": {
            "user_id": user["user_id"],
            "role": user["role"].value,
        },
    }


@router.post("/refresh")
async def refresh_token(request: Request):
    body = await request.json()
    refresh = body.get("refresh_token", "")
    if not refresh:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="refresh_token required",
        )

    try:
        payload = _jwt.decode_token(refresh)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not a refresh token",
        )

    user_id = payload.get("sub", "")
    user = MOCK_USERS.get(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    access_token = _jwt.create_access_token(
        subject=user_id,
        role=user["role"],
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


@router.get("/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    return {
        "user_id": current_user["user_id"],
        "role": current_user["role"].value,
    }
