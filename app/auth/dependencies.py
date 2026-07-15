import logging

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth.jwt_service import JWTService
from app.auth.rbac import Role, ROLE_PERMISSIONS, role_has_permission

logger = logging.getLogger("chronos.auth_dependencies")

_bearer_scheme = HTTPBearer(auto_error=False)
_jwt_service = JWTService()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> dict:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authorization header",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = _jwt_service.decode_token(credentials.credentials)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {
        "user_id": payload.get("sub", ""),
        "role": Role(payload.get("role", "viewer")),
        "token": credentials.credentials,
    }


async def get_current_active_user(
    current_user: dict = Depends(get_current_user),
) -> dict:
    if not current_user.get("user_id"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )
    return current_user


def require_role(*allowed_roles: Role):
    async def role_checker(
        current_user: dict = Depends(get_current_active_user),
    ) -> dict:
        user_role = current_user["role"]
        if user_role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user_role.value}' not authorized. Required: {[r.value for r in allowed_roles]}",
            )
        return current_user
    return role_checker


def require_permission(permission: str):
    async def perm_checker(
        current_user: dict = Depends(get_current_active_user),
    ) -> dict:
        user_role = current_user["role"]
        if not role_has_permission(user_role, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission '{permission}' required",
            )
        return current_user
    return perm_checker


def require_admin():
    return require_role(Role.ADMIN)


def require_auditor_or_admin():
    return require_role(Role.ADMIN, Role.AUDITOR)
