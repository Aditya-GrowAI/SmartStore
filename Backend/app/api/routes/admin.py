from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, role_guard
from app.core.config import get_settings
from app.core.database import get_db
from app.core.permissions import RoleName
from app.models.audit import AuditLog
from app.models.incident import SLAPolicy
from app.models.user import Store, Team, User
from app.services.sla_scheduler import run_sla_check_once

router = APIRouter(prefix="/api/admin", tags=["Administration"])
settings = get_settings()


class StoreCreate(BaseModel):
    store_code: str
    name: str
    region: str
    city: str
    address: str
    phone: Optional[str] = None


class TeamCreate(BaseModel):
    name: str
    specialization: str
    store_id: Optional[int] = None


class SLAUpdate(BaseModel):
    ack_target_minutes: int
    arrival_target_minutes: int
    resolution_target_minutes: int
    escalation_after_minutes: int


@router.get("/stores")
def list_stores(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    stores = db.query(Store).all()
    return [
        {
            "id": s.id,
            "store_code": s.store_code,
            "name": s.name,
            "region": s.region,
            "city": s.city,
            "address": s.address,
            "phone": s.phone,
            "manager_id": s.manager_id,
            "is_active": s.is_active,
        }
        for s in stores
    ]


@router.post("/stores", status_code=status.HTTP_201_CREATED)
def create_store(
    payload: StoreCreate,
    db: Session = Depends(get_db),
    _user: User = Depends(role_guard({RoleName.SYSTEM_ADMIN.value})),
):
    st = Store(**payload.model_dump())
    db.add(st)
    db.commit()
    db.refresh(st)
    return st


@router.get("/teams")
def list_teams(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return db.query(Team).all()


@router.post("/teams", status_code=status.HTTP_201_CREATED)
def create_team(
    payload: TeamCreate,
    db: Session = Depends(get_db),
    _user: User = Depends(role_guard({RoleName.SYSTEM_ADMIN.value})),
):
    team = Team(**payload.model_dump())
    db.add(team)
    db.commit()
    db.refresh(team)
    return team


@router.get("/users")
def list_users(
    db: Session = Depends(get_db),
    _user: User = Depends(role_guard({RoleName.SYSTEM_ADMIN.value, RoleName.REGIONAL_MANAGER.value})),
):
    users = db.query(User).all()
    return [
        {
            "id": u.id,
            "employee_code": u.employee_code,
            "full_name": u.full_name,
            "email": u.email,
            "phone": u.phone,
            "role": u.role.name if u.role else "",
            "store_id": u.store_id,
            "region": u.region,
            "is_active": u.is_active,
        }
        for u in users
    ]


@router.get("/sla-policies")
def list_sla_policies(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return db.query(SLAPolicy).order_by(SLAPolicy.priority.asc()).all()


@router.patch("/sla-policies/{policy_id}")
def update_sla_policy(
    policy_id: int,
    payload: SLAUpdate,
    db: Session = Depends(get_db),
    _user: User = Depends(role_guard({RoleName.SYSTEM_ADMIN.value})),
):
    policy = db.query(SLAPolicy).filter(SLAPolicy.id == policy_id).first()
    if not policy:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="SLA Policy not found.")
    for k, v in payload.model_dump().items():
        setattr(policy, k, v)
    db.commit()
    db.refresh(policy)
    return policy


@router.post("/sla-check")
def trigger_sla_check(
    db: Session = Depends(get_db),
    _user: User = Depends(role_guard({RoleName.SYSTEM_ADMIN.value, RoleName.STORE_MANAGER.value, RoleName.REGIONAL_MANAGER.value})),
):
    return run_sla_check_once(db)


@router.get("/audit-logs")
def list_audit_logs(
    db: Session = Depends(get_db),
    _user: User = Depends(role_guard({RoleName.SYSTEM_ADMIN.value})),
):
    return db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()


@router.get("/settings")
def get_system_settings(
    _user: User = Depends(role_guard({RoleName.SYSTEM_ADMIN.value, RoleName.REGIONAL_MANAGER.value})),
):
    return {
        "app_name": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "notification_mode": settings.NOTIFICATION_MODE,
        "gemini_configured": bool(settings.GEMINI_API_KEY),
        "gemini_model": settings.GEMINI_MODEL,
        "twilio_configured": bool(settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN),
        "smtp_configured": bool(settings.SMTP_HOST and settings.SMTP_USER),
        "servicenow_enabled": settings.SERVICENOW_ENABLED,
        "storage_backend": settings.STORAGE_BACKEND,
    }
