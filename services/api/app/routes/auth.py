from fastapi import APIRouter, Depends, HTTPException, status
from services.api.app.database import get_db
from services.api.app.models import User
from services.api.app.schemas import SessionRequest, SessionResponse
from services.api.app.security import create_access_token, verify_password
from sqlalchemy.orm import Session

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/session", response_model=SessionResponse)
def create_session(payload: SessionRequest, db: Session = Depends(get_db)) -> SessionResponse:
    user = db.query(User).filter(User.email == payload.email).one_or_none()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password"
        )
    token = create_access_token(user_id=user.id, org_id=user.org_id, role=user.role)
    return SessionResponse(access_token=token)
