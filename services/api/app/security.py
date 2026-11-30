from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from passlib.context import CryptContext
from services.api.app.config import (
    ALLOWED_ROLES,
    JWT_ALGORITHM,
    JWT_EXPIRATION_MINUTES,
    JWT_SECRET_KEY,
)

password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return password_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_context.verify(password, password_hash)


def create_access_token(*, user_id: str, org_id: str, role: str) -> str:
    now = datetime.now(UTC)
    claims: dict[str, Any] = {
        "user_id": user_id,
        "org_id": org_id,
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=JWT_EXPIRATION_MINUTES),
    }
    return jwt.encode(claims, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    claims = jwt.decode(
        token,
        JWT_SECRET_KEY,
        algorithms=[JWT_ALGORITHM],
        options={"require": ["user_id", "org_id", "role", "exp"]},
    )
    if (
        not isinstance(claims.get("user_id"), str)
        or not isinstance(claims.get("org_id"), str)
        or claims.get("role") not in ALLOWED_ROLES
    ):
        raise jwt.InvalidTokenError("Invalid required claims")
    return claims
