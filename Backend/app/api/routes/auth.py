from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, role_guard
from app.core.database import get_db
from app.core.permissions import RoleName
from app.core.security import create_access_token, hash_password, verify_password
from app.core.supabase_client import create_supabase_auth_user
from app.models.user import Role, Store, Team, User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserOut
from app.services.audit_service import log_audit

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _to_user_out(user: User, db: Session) -> UserOut:
    store_name = None
    team_name = None
    if user.store_id:
        st = db.query(Store).filter(Store.id == user.store_id).first()
        store_name = st.name if st else None
    if user.team_id:
        tm = db.query(Team).filter(Team.id == user.team_id).first()
        team_name = tm.name if tm else None
    return UserOut(
        id=user.id,
        auth_user_id=user.auth_user_id,
        employee_code=user.employee_code,
        full_name=user.full_name,
        email=user.email,
        phone=user.phone,
        designation=user.designation,
        specialization=user.specialization,
        role=user.role.name if user.role else "STORE_EMPLOYEE",
        store_id=user.store_id,
        store_name=store_name,
        team_id=user.team_id,
        team_name=team_name,
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User account is inactive.")

    role_name = user.role.name if user.role else "STORE_EMPLOYEE"
    token = create_access_token(
        subject=str(user.id),
        role=role_name,
        extra={"store_id": user.store_id, "team_id": user.team_id, "email": user.email},
    )
    log_audit(
        db,
        actor_user_id=user.id,
        actor_role=role_name,
        actor_name=user.full_name,
        action="USER_LOGIN",
        entity_type="User",
        entity_id=str(user.id),
    )
    db.commit()
    return TokenResponse(access_token=token, user=_to_user_out(user, db))


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register_user(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard({RoleName.SYSTEM_ADMIN.value})),
):
    if db.query(User).filter((User.email == payload.email) | (User.employee_code == payload.employee_code)).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email or employee code already exists.")

    role = db.query(Role).filter(Role.name == payload.role_name).first()
    if not role:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unknown role '{payload.role_name}'.")

    if payload.team_id and payload.store_id:
        team = db.query(Team).filter(Team.id == payload.team_id, Team.store_id == payload.store_id).first()
        if not team:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Team does not belong to the specified store.")

    auth_uid = create_supabase_auth_user(
        payload.email,
        payload.password,
        metadata={"full_name": payload.full_name, "role": role.name, "store_id": payload.store_id},
    )

    user = User(
        auth_user_id=auth_uid,
        employee_code=payload.employee_code,
        full_name=payload.full_name,
        email=payload.email,
        phone=payload.phone,
        designation=payload.designation,
        specialization=payload.specialization,
        hashed_password=hash_password(payload.password),
        role_id=role.id,
        store_id=payload.store_id,
        team_id=payload.team_id,
    )
    db.add(user)
    db.flush()
    log_audit(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role.name,
        actor_name=current_user.full_name,
        action="USER_CREATED",
        entity_type="User",
        entity_id=str(user.id),
        details={"email": user.email, "role": role.name, "store_id": payload.store_id},
    )
    db.commit()
    db.refresh(user)
    return _to_user_out(user, db)


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _to_user_out(current_user, db)
