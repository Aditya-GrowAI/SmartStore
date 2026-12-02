from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, role_guard
from app.core.database import get_db
from app.core.permissions import MANAGEMENT_ROLES, OPS_AND_MANAGEMENT_ROLES, RoleName
from app.core.security import hash_password
from app.core.supabase_client import create_supabase_auth_user
from app.models.incident import Incident, IncidentAssignment, IncidentHistory, IncidentResolution
from app.models.user import Role, Store, Team, User
from app.services.audit_service import log_audit

router = APIRouter(prefix="/api/operations", tags=["Store Operational Teams & Members"])


class StoreTeamCreate(BaseModel):
    name: str = Field(..., min_length=2)
    specialization: str
    store_id: Optional[int] = None  # Store Manager auto-uses their own store_id


class OpsMemberCreate(BaseModel):
    full_name: str = Field(..., min_length=2)
    email: EmailStr
    password: str = Field(..., min_length=6)
    phone: Optional[str] = None
    designation: str = Field(..., min_length=2)
    specialization: str
    team_id: int
    store_id: Optional[int] = None  # Store Manager auto-uses their own store_id


class OpsRejectRequest(BaseModel):
    reason: str = Field(..., min_length=2)


class OpsCompleteRequest(BaseModel):
    resolution_notes: str = Field(..., min_length=3)
    root_cause: Optional[str] = None


def _resolve_scoped_store_id(current_user: User, requested_store_id: Optional[int]) -> int:
    role_name = current_user.role.name if current_user.role else ""
    if role_name == RoleName.SYSTEM_ADMIN.value:
        if requested_store_id is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="store_id is required.")
        return requested_store_id
    if not current_user.store_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User is not assigned to a store.")
    if requested_store_id is not None and requested_store_id != current_user.store_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Store Managers can only manage their own store.")
    return current_user.store_id


@router.get("/teams")
def list_store_teams(
    store_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(OPS_AND_MANAGEMENT_ROLES)),
):
    role_name = current_user.role.name if current_user.role else ""
    q = db.query(Team)
    if role_name != RoleName.SYSTEM_ADMIN.value:
        q = q.filter(Team.store_id == current_user.store_id)
    elif store_id is not None:
        q = q.filter(Team.store_id == store_id)

    teams = q.order_by(Team.id.asc()).all()
    stores_map = {s.id: s.name for s in db.query(Store).all()}
    return [
        {
            "id": t.id,
            "name": t.name,
            "specialization": t.specialization,
            "store_id": t.store_id,
            "store_name": stores_map.get(t.store_id, f"Store #{t.store_id}"),
            "member_count": len(t.members),
            "is_active": t.is_active,
        }
        for t in teams
    ]


@router.post("/teams", status_code=status.HTTP_201_CREATED)
def create_store_team(
    payload: StoreTeamCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(MANAGEMENT_ROLES)),
):
    target_store_id = _resolve_scoped_store_id(current_user, payload.store_id)
    store = db.query(Store).filter(Store.id == target_store_id).first()
    if not store:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found.")

    team = Team(
        name=payload.name,
        specialization=payload.specialization.upper(),
        store_id=target_store_id,
    )
    db.add(team)
    db.flush()
    log_audit(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role.name,
        actor_name=current_user.full_name,
        action="STORE_TEAM_CREATED",
        entity_type="Team",
        entity_id=str(team.id),
        details={"name": team.name, "store_id": target_store_id},
    )
    db.commit()
    db.refresh(team)
    return {
        "id": team.id,
        "name": team.name,
        "specialization": team.specialization,
        "store_id": team.store_id,
        "store_name": store.name,
        "member_count": 0,
        "is_active": team.is_active,
    }


@router.get("/members")
def list_operational_members(
    store_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(OPS_AND_MANAGEMENT_ROLES)),
):
    ops_role = db.query(Role).filter(Role.name == RoleName.OPERATIONS_TEAM.value).first()
    if not ops_role:
        return []

    role_name = current_user.role.name if current_user.role else ""
    q = db.query(User).filter(User.role_id == ops_role.id)
    if role_name != RoleName.SYSTEM_ADMIN.value:
        q = q.filter(User.store_id == current_user.store_id)
    elif store_id is not None:
        q = q.filter(User.store_id == store_id)

    members = q.order_by(User.id.asc()).all()
    stores_map = {s.id: s.name for s in db.query(Store).all()}
    teams_map = {t.id: t.name for t in db.query(Team).all()}

    out = []
    for m in members:
        active_tasks = (
            db.query(func.count(IncidentAssignment.id))
            .filter(
                IncidentAssignment.assigned_user_id == m.id,
                IncidentAssignment.status.in_(["ASSIGNED", "ACCEPTED", "IN_PROGRESS"]),
            )
            .scalar()
            or 0
        )
        out.append({
            "id": m.id,
            "employee_code": m.employee_code,
            "full_name": m.full_name,
            "email": m.email,
            "phone": m.phone,
            "designation": m.designation,
            "specialization": m.specialization,
            "store_id": m.store_id,
            "store_name": stores_map.get(m.store_id),
            "team_id": m.team_id,
            "team_name": teams_map.get(m.team_id),
            "active_assignments": active_tasks,
            "is_active": m.is_active,
        })
    return out


@router.post("/members", status_code=status.HTTP_201_CREATED)
def create_operational_member(
    payload: OpsMemberCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(MANAGEMENT_ROLES)),
):
    target_store_id = _resolve_scoped_store_id(current_user, payload.store_id)

    team = db.query(Team).filter(Team.id == payload.team_id, Team.store_id == target_store_id).first()
    if not team:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Selected operational team does not exist in this store.",
        )

    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered.")

    ops_role = db.query(Role).filter(Role.name == RoleName.OPERATIONS_TEAM.value).first()
    if not ops_role:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="OPERATIONS_TEAM role missing.")

    emp_count = db.query(func.count(User.id)).scalar() or 0
    emp_code = f"OPS-{target_store_id:02d}-{emp_count + 1:03d}"

    # Create in Supabase Auth if configured
    auth_uid = create_supabase_auth_user(
        payload.email,
        payload.password,
        metadata={
            "full_name": payload.full_name,
            "role": RoleName.OPERATIONS_TEAM.value,
            "store_id": target_store_id,
            "team_id": team.id,
        },
    )

    member = User(
        auth_user_id=auth_uid,
        employee_code=emp_code,
        full_name=payload.full_name,
        email=payload.email,
        phone=payload.phone,
        designation=payload.designation,
        specialization=payload.specialization.upper(),
        hashed_password=hash_password(payload.password),
        role_id=ops_role.id,
        store_id=target_store_id,
        team_id=team.id,
    )
    db.add(member)
    db.flush()

    log_audit(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role.name,
        actor_name=current_user.full_name,
        action="OPS_MEMBER_CREATED",
        entity_type="User",
        entity_id=str(member.id),
        details={"email": member.email, "store_id": target_store_id, "team_id": team.id},
    )
    db.commit()
    db.refresh(member)

    return {
        "id": member.id,
        "employee_code": member.employee_code,
        "full_name": member.full_name,
        "email": member.email,
        "designation": member.designation,
        "specialization": member.specialization,
        "store_id": member.store_id,
        "team_id": member.team_id,
        "team_name": team.name,
    }


def _serialize_assignment(a: IncidentAssignment, inc: Incident, store: Optional[Store], team: Optional[Team], assignee: Optional[User]) -> dict:
    return {
        "assignment_id": a.id,
        "incident_id": inc.id,
        "incident_code": inc.incident_code,
        "title": inc.title,
        "description": inc.description,
        "store_id": inc.store_id,
        "store_name": store.name if store else f"Store #{inc.store_id}",
        "store_area": inc.store_area,
        "category": inc.category,
        "subcategory": inc.subcategory,
        "priority": inc.priority,
        "severity": inc.severity,
        "incident_status": inc.status,
        "assignment_status": a.status,
        "team_id": a.team_id,
        "team_name": team.name if team else None,
        "assigned_user_id": a.assigned_user_id,
        "assigned_user_name": assignee.full_name if assignee else None,
        "resolution_due_at": inc.resolution_due_at,
        "sla_breached": inc.sla_breached,
        "started_by_name": a.started_by_name,
        "started_at": a.started_at,
        "completed_by_name": a.completed_by_name,
        "completed_at": a.completed_at,
        "resolution_notes": a.resolution_notes,
        "rejection_reason": a.rejection_reason,
        "created_at": a.created_at,
    }


@router.get("/my-assignments")
def list_my_assignments(
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(OPS_AND_MANAGEMENT_ROLES)),
):
    """
    - OPERATIONS_TEAM: strictly returns assignments for their store assigned to them or their team.
    - STORE_MANAGER: returns all operational assignments in their store (for monitoring).
    - SYSTEM_ADMIN: returns all operational assignments across all stores.
    """
    role_name = current_user.role.name if current_user.role else ""
    q = db.query(IncidentAssignment, Incident).join(Incident, IncidentAssignment.incident_id == Incident.id)

    if role_name == RoleName.OPERATIONS_TEAM.value:
        q = q.filter(Incident.store_id == current_user.store_id)
        if current_user.team_id:
            q = q.filter(
                (IncidentAssignment.assigned_user_id == current_user.id)
                | ((IncidentAssignment.assigned_user_id.is_(None)) & (IncidentAssignment.team_id == current_user.team_id))
                | (IncidentAssignment.team_id == current_user.team_id)
            )
        else:
            q = q.filter(IncidentAssignment.assigned_user_id == current_user.id)
    elif role_name == RoleName.STORE_MANAGER.value:
        q = q.filter(Incident.store_id == current_user.store_id)

    rows = q.order_by(IncidentAssignment.created_at.desc()).limit(100).all()
    stores_map = {s.id: s for s in db.query(Store).all()}
    teams_map = {t.id: t for t in db.query(Team).all()}
    users_map = {u.id: u for u in db.query(User).all()}

    return [
        _serialize_assignment(a, inc, stores_map.get(inc.store_id), teams_map.get(a.team_id), users_map.get(a.assigned_user_id))
        for a, inc in rows
    ]


def _get_authorized_ops_assignment(db: Session, assignment_id: int, current_user: User) -> tuple[IncidentAssignment, Incident]:
    row = (
        db.query(IncidentAssignment, Incident)
        .join(Incident, IncidentAssignment.incident_id == Incident.id)
        .filter(IncidentAssignment.id == assignment_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Operational assignment not found.")
    a, inc = row
    role_name = current_user.role.name if current_user.role else ""
    if role_name != RoleName.SYSTEM_ADMIN.value and inc.store_id != current_user.store_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cross-store access denied.")
    return a, inc


@router.post("/assignments/{assignment_id}/accept")
def accept_ops_assignment(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(OPS_AND_MANAGEMENT_ROLES)),
):
    a, inc = _get_authorized_ops_assignment(db, assignment_id, current_user)
    now = datetime.now(timezone.utc)
    a.status = "ACCEPTED"
    a.assigned_user_id = a.assigned_user_id or current_user.id
    if not inc.acknowledged_at:
        inc.acknowledged_at = now
    if inc.status in ("REPORTED", "TRIAGED", "NOTIFIED"):
        inc.status = "ACCEPTED"

    db.add(IncidentHistory(
        incident_id=inc.id,
        from_status=inc.status,
        to_status="ACCEPTED",
        actor_type="USER",
        actor_name=current_user.full_name,
        note="Operational assignment accepted.",
    ))
    db.commit()
    return {"status": a.status}


@router.post("/assignments/{assignment_id}/reject")
def reject_ops_assignment(
    assignment_id: int,
    payload: OpsRejectRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(OPS_AND_MANAGEMENT_ROLES)),
):
    a, inc = _get_authorized_ops_assignment(db, assignment_id, current_user)
    a.status = "REJECTED"
    a.rejection_reason = payload.reason
    db.add(IncidentHistory(
        incident_id=inc.id,
        from_status=inc.status,
        to_status="REJECTED",
        actor_type="USER",
        actor_name=current_user.full_name,
        note=f"Operational assignment rejected: {payload.reason}",
    ))
    db.commit()
    return {"status": a.status}


@router.post("/assignments/{assignment_id}/start")
def start_operation(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(OPS_AND_MANAGEMENT_ROLES)),
):
    a, inc = _get_authorized_ops_assignment(db, assignment_id, current_user)
    now = datetime.now(timezone.utc)
    a.status = "IN_PROGRESS"
    a.assigned_user_id = a.assigned_user_id or current_user.id
    a.started_by_user_id = current_user.id
    a.started_by_name = current_user.full_name
    a.started_at = now

    prev = inc.status
    inc.status = "IN_PROGRESS"
    if not inc.acknowledged_at:
        inc.acknowledged_at = now
    if not inc.arrived_at:
        inc.arrived_at = now

    db.add(IncidentHistory(
        incident_id=inc.id,
        from_status=prev,
        to_status="IN_PROGRESS",
        actor_type="USER",
        actor_name=current_user.full_name,
        note=f"Operation started by {current_user.full_name}.",
    ))
    log_audit(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role.name,
        actor_name=current_user.full_name,
        action="OPERATION_STARTED",
        entity_type="IncidentAssignment",
        entity_id=str(a.id),
        details={"incident_code": inc.incident_code},
    )
    db.commit()
    return {"status": a.status, "started_by": a.started_by_name, "started_at": a.started_at}


@router.post("/assignments/{assignment_id}/complete")
def close_operation(
    assignment_id: int,
    payload: OpsCompleteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(OPS_AND_MANAGEMENT_ROLES)),
):
    a, inc = _get_authorized_ops_assignment(db, assignment_id, current_user)
    now = datetime.now(timezone.utc)
    a.status = "COMPLETED"
    a.completed_by_user_id = current_user.id
    a.completed_by_name = current_user.full_name
    a.completed_at = now
    a.resolution_notes = payload.resolution_notes

    prev = inc.status
    inc.status = "RESOLVED"
    inc.resolved_at = now

    existing_res = db.query(IncidentResolution).filter(IncidentResolution.incident_id == inc.id).first()
    if existing_res:
        existing_res.resolution_notes = payload.resolution_notes
        existing_res.root_cause = payload.root_cause or existing_res.root_cause
    else:
        db.add(IncidentResolution(
            incident_id=inc.id,
            resolved_by_type="INTERNAL_TEAM",
            resolved_by_name=current_user.full_name,
            root_cause=payload.root_cause,
            resolution_notes=payload.resolution_notes,
            first_time_fix=True,
            resolved_at=now,
        ))

    db.add(IncidentHistory(
        incident_id=inc.id,
        from_status=prev,
        to_status="RESOLVED",
        actor_type="USER",
        actor_name=current_user.full_name,
        note=f"Operation closed by {current_user.full_name}: {payload.resolution_notes} (Awaiting Store Manager verification).",
    ))
    log_audit(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role.name,
        actor_name=current_user.full_name,
        action="OPERATION_CLOSED",
        entity_type="IncidentAssignment",
        entity_id=str(a.id),
        details={"incident_code": inc.incident_code},
    )
    db.commit()
    return {"status": a.status, "completed_by": a.completed_by_name, "completed_at": a.completed_at}
