import logging
from datetime import UTC, datetime, timedelta

import jwt

from app.core.config import get_settings
from app.auth.rbac import Role

logger = logging.getLogger("chronos.auth")

ALGORITHM = "HS256"


class JWTService:
    def __init__(self) -> None:
        settings = get_settings()
        self._secret_key = settings.JWT_SECRET_KEY
        self._access_token_expire_minutes = settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
        self._refresh_token_expire_days = settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS

    def create_access_token(
        self,
        subject: str,
        role: Role,
        extra_claims: dict | None = None,
    ) -> str:
        now = datetime.now(UTC)
        payload = {
            "sub": subject,
            "role": role.value,
            "type": "access",
            "iat": now,
            "exp": now + timedelta(minutes=self._access_token_expire_minutes),
        }
        if extra_claims:
            payload.update(extra_claims)
        return jwt.encode(payload, self._secret_key, algorithm=ALGORITHM)

    def create_refresh_token(self, subject: str) -> str:
        now = datetime.now(UTC)
        payload = {
            "sub": subject,
            "type": "refresh",
            "iat": now,
            "exp": now + timedelta(days=self._refresh_token_expire_days),
        }
        return jwt.encode(payload, self._secret_key, algorithm=ALGORITHM)

    def decode_token(self, token: str) -> dict:
        return jwt.decode(
            token, self._secret_key, algorithms=[ALGORITHM]
        )

    def get_user_id_from_token(self, token: str) -> str:
        payload = self.decode_token(token)
        return payload.get("sub", "")

    def get_role_from_token(self, token: str) -> Role:
        payload = self.decode_token(token)
        return Role(payload.get("role", "viewer"))
