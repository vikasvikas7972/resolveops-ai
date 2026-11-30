import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from services.api.app.database import get_db
from services.api.app.models import User
from services.api.app.security import decode_access_token
from sqlalchemy.orm import Session

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_claims(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict[str, str]:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer token required",
        )
    try:
        claims = decode_access_token(credentials.credentials)
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token"
        ) from exc
    return {
        "user_id": claims["user_id"],
        "org_id": claims["org_id"],
        "role": claims["role"],
    }


def require_it_lead(
    claims: dict[str, str] = Depends(get_current_claims),
) -> dict[str, str]:
    if claims["role"] != "ROLE_IT_LEAD":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="ROLE_IT_LEAD required")
    return claims


def get_claim_user(
    claims: dict[str, str] = Depends(get_current_claims),
    db: Session = Depends(get_db),
) -> User:
    user = db.get(User, claims["user_id"])
    if user is None or user.org_id != claims["org_id"] or user.role != claims["role"]:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid user claims")
    return user
