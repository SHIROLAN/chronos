import logging

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.auth.dependencies import get_current_active_user
from app.auth.jwt_service import JWTService
from app.auth.password import hash_password, verify_password
from app.auth.rbac import Role
from app.db.mongodb import mongo_manager
from app.observability.metrics import metrics as prom_metrics

logger = logging.getLogger("chronos.auth_routes")

router = APIRouter(prefix="/auth", tags=["Auth"])

_jwt = JWTService()

SEED_USERS: dict[str, dict] = {
    "admin": {
        "user_id": "admin",
        "password": "admin123",
        "role": Role.ADMIN,
    },
    "auditor": {
        "user_id": "auditor",
        "password": "auditor123",
        "role": Role.AUDITOR,
    },
    "viewer": {
        "user_id": "viewer",
        "password": "viewer123",
        "role": Role.VIEWER,
    },
}


async def _get_user_from_db(username: str) -> dict | None:
    try:
        doc = await mongo_manager.database["users"].find_one(
            {"user_id": username}
        )
        return doc
    except Exception:
        logger.exception("Database lookup failed for user")
        return None


async def _seed_default_users() -> None:
    for username, data in SEED_USERS.items():
        existing = await mongo_manager.database["users"].find_one(
            {"user_id": username}
        )
        if not existing:
            await mongo_manager.database["users"].insert_one(
                {
                    "user_id": data["user_id"],
                    "password_hash": hash_password(data["password"]),
                    "role": data["role"].value,
                }
            )
    logger.info("Default users seeded")


@router.post("/login")
async def login(request: Request):
    body = await request.json()
    username = body.get("username", "")
    password = body.get("password", "")

    if not username or not password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username and password required",
        )

    user_doc = await _get_user_from_db(username)
    if not user_doc or not verify_password(password, user_doc.get("password_hash", "")):
        prom_metrics.auth_login_attempts_total.labels(status="failure").inc()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    access_token = _jwt.create_access_token(
        subject=user_doc["user_id"],
        role=Role(user_doc["role"]),
    )
    refresh_token = _jwt.create_refresh_token(
        subject=user_doc["user_id"],
    )

    prom_metrics.auth_login_attempts_total.labels(status="success").inc()
    logger.info(
        "User logged in",
        extra={"user_id": user_doc["user_id"], "role": user_doc["role"]},
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": {
            "user_id": user_doc["user_id"],
            "role": user_doc["role"],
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
        payload = _jwt.decode_token(refresh, verify_type="refresh")
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    user_id = payload.get("sub", "")
    user_doc = await _get_user_from_db(user_id)
    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    access_token = _jwt.create_access_token(
        subject=user_id,
        role=Role(user_doc["role"]),
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


@router.get("/me")
async def get_me(current_user: dict = Depends(get_current_active_user)):
    return {
        "user_id": current_user["user_id"],
        "role": current_user["role"].value,
    }
