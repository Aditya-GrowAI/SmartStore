from typing import Callable, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.permissions import require_roles
from app.core.security import decode_token
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)
settings = get_settings()


def _resolve_supabase_user(token: str, db: Session) -> Optional[User]:
    """Verify Supabase Auth JWT if SUPABASE_JWT_SECRET is configured."""
    if not settings.SUPABASE_JWT_SECRET:
        return None
    try:
        payload = jwt.decode(
            token,
            settings.SUPABASE_JWT_SECRET,
            algorithms=["HS256"],
            audience="authenticated",
        )
        auth_uid = payload.get("sub")
        email = payload.get("email")
        if auth_uid:
            user = db.query(User).filter(User.auth_user_id == auth_uid, User.is_active.is_(True)).first()
            if user:
                return user
        if email:
            return db.query(User).filter(User.email == email, User.is_active.is_(True)).first()
    except JWTError:
        return None
    return None


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")

    token = credentials.credentials
    payload = decode_token(token)
    if payload and payload.get("type") == "internal":
        user_id = payload.get("sub")
        user = db.query(User).filter(User.id == int(user_id), User.is_active.is_(True)).first()
        if user:
            return user

    supa_user = _resolve_supabase_user(token, db)
    if supa_user:
        return supa_user

    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token.")


def role_guard(allowed_roles: set[str]) -> Callable:
    def _guard(current_user: User = Depends(get_current_user)) -> User:
        role_name = current_user.role.name if current_user.role else ""
        require_roles(role_name, allowed_roles)
        return current_user
    return _guard


def get_external_token_payload(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> dict:
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="External portal token required.")
    payload = decode_token(credentials.credentials)
    if not payload or payload.get("type") != "external_authority":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired external portal token.")
    return payload
