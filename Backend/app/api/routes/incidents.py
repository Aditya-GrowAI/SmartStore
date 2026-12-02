from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, role_guard
from app.core.database import get_db
from app.core.permissions import MANAGEMENT_ROLES, OPS_AND_MANAGEMENT_ROLES, RoleName
from app.core.storage import resolve_signed_media_url, save_upload_file
from app.models.authority import IncidentServiceAssignment, ServiceAuthority
from app.models.incident import (
    Incident,
    IncidentAssignment,
    IncidentComment,
    IncidentHistory,
    IncidentMedia,
    IncidentResolution,
    SLAPolicy,
)
from app.models.notification import Notification
from app.models.user import Role, Store, Team, User
from app.schemas.incident import (
    IncidentAssignRequest,
    IncidentCommentCreate,
    IncidentCommentOut,
    IncidentCreateRequest,
    IncidentDetailOut,
    IncidentMediaOut,
    IncidentResolveRequest,
    IncidentStatusUpdateRequest,
    IncidentSummaryOut,
    IncidentVerifyRequest,
    ServiceAssignmentBrief,
)
from app.services.ai_analyzer import analyze_incident_multimodal
from app.services.audit_service import log_audit
from app.services.dispatch_engine import dispatch_incident_to_authority
from app.services.duplicate_service import detect_duplicate_incidents
from app.services.severity_engine import compute_severity

router = APIRouter(prefix="/api/incidents", tags=["Incidents"])


def _enforce_incident_store_access(inc: Incident, current_user: User, db: Session) -> None:
    role_name = current_user.role.name if current_user.role else ""
    if role_name == RoleName.SYSTEM_ADMIN.value:
        return
    if current_user.store_id and inc.store_id != current_user.store_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cross-store incident access is forbidden.")
    if role_name == RoleName.STORE_EMPLOYEE.value and inc.reporter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Employees can only access their own reported incidents.")
    if role_name == RoleName.OPERATIONS_TEAM.value:
        assigned = (
            db.query(IncidentAssignment)
            .filter(
                IncidentAssignment.incident_id == inc.id,
                (IncidentAssignment.assigned_user_id == current_user.id)
                | (IncidentAssignment.team_id == current_user.team_id),
            )
            .first()
        )
        if not assigned:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Operational members can only access incidents assigned to them or their team.")


def _generate_incident_code(db: Session) -> str:
    year = datetime.now(timezone.utc).year
    count = db.query(Incident).count() + 1
    return f"INC-{year}-{count:05d}"


def _build_summary(inc: Incident, db: Session) -> IncidentSummaryOut:
    store = db.query(Store).filter(Store.id == inc.store_id).first()
    reporter = db.query(User).filter(User.id == inc.reporter_id).first()
    latest_sa = (
        db.query(IncidentServiceAssignment)
        .filter(IncidentServiceAssignment.incident_id == inc.id)
        .order_by(IncidentServiceAssignment.assigned_at.desc())
        .first()
    )
    auth_name = None
    auth_status = None
    if latest_sa:
        auth = db.query(ServiceAuthority).filter(ServiceAuthority.id == latest_sa.authority_id).first()
        auth_name = auth.full_name if auth else None
        auth_status = latest_sa.status

    return IncidentSummaryOut(
        id=inc.id,
        incident_code=inc.incident_code,
        title=inc.title,
        description=inc.description,
        store_id=inc.store_id,
        store_name=store.name if store else None,
        store_area=inc.store_area,
        reporter_id=inc.reporter_id,
        reporter_name=reporter.full_name if reporter else None,
        category=inc.category,
        subcategory=inc.subcategory,
        priority=inc.priority,
        severity=inc.severity,
        severity_score=inc.severity_score,
        status=inc.status,
        required_specialization=inc.required_specialization,
        sla_breached=inc.sla_breached,
        ack_due_at=inc.ack_due_at,
        resolution_due_at=inc.resolution_due_at,
        reported_at=inc.reported_at,
        assigned_authority_name=auth_name,
        assigned_authority_status=auth_status,
    )


def _build_detail(inc: Incident, db: Session) -> IncidentDetailOut:
    summary = _build_summary(inc, db)
    sa_list: List[ServiceAssignmentBrief] = []
    for sa in sorted(inc.service_assignments, key=lambda x: x.assigned_at, reverse=True):
        auth = db.query(ServiceAuthority).filter(ServiceAuthority.id == sa.authority_id).first()
        if auth:
            sa_list.append(
                ServiceAssignmentBrief(
                    id=sa.id,
                    authority_id=auth.id,
                    authority_code=auth.authority_code,
                    authority_name=auth.full_name,
                    authority_designation=auth.designation,
                    authority_phone=auth.phone,
                    specialization=auth.specialization,
                    assignment_role=sa.assignment_role,
                    status=sa.status,
                    estimated_arrival_minutes=sa.estimated_arrival_minutes,
                    assigned_at=sa.assigned_at,
                    acknowledged_at=sa.acknowledged_at,
                    accepted_at=sa.accepted_at,
                    completed_at=sa.completed_at,
                )
            )

    latest_notif = (
        db.query(Notification)
        .filter(Notification.incident_id == inc.id, Notification.recipient_type == "SERVICE_AUTHORITY")
        .order_by(Notification.created_at.desc())
        .first()
    )
    sla = db.query(SLAPolicy).filter(SLAPolicy.id == inc.sla_policy_id).first() if inc.sla_policy_id else None

    media_out = [
        IncidentMediaOut(
            id=m.id,
            media_type=m.media_type,
            file_url=resolve_signed_media_url(m.file_url),
            mime_type=m.mime_type,
            created_at=m.created_at,
        )
        for m in inc.media
    ]

    return IncidentDetailOut(
        **summary.model_dump(),
        severity_explanation=inc.severity_explanation,
        internal_department=inc.internal_department,
        external_dispatch_required=inc.external_dispatch_required,
        ai_analysis_json=inc.ai_analysis_json,
        ai_confidence=inc.ai_confidence,
        acknowledged_at=inc.acknowledged_at,
        arrived_at=inc.arrived_at,
        resolved_at=inc.resolved_at,
        verified_at=inc.verified_at,
        closed_at=inc.closed_at,
        escalated_count=inc.escalated_count,
        media=media_out,
        history=inc.history,
        comments=inc.comments,
        service_assignments=sa_list,
        expected_response_minutes=sla.ack_target_minutes if sla else 30,
        notification_status=latest_notif.status if latest_notif else None,
    )


@router.get("", response_model=List[IncidentSummaryOut])
def list_incidents(
    store_id: Optional[int] = Query(None),
    category: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = Query(None),
    limit: int = Query(100, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    role_name = current_user.role.name if current_user.role else ""
    q = db.query(Incident)

    # Role-based & store-isolated data scoping
    if role_name == RoleName.STORE_EMPLOYEE.value:
        q = q.filter(Incident.reporter_id == current_user.id)
    elif role_name == RoleName.STORE_MANAGER.value and current_user.store_id:
        q = q.filter(Incident.store_id == current_user.store_id)
    elif role_name == RoleName.OPERATIONS_TEAM.value:
        q = q.filter(Incident.store_id == current_user.store_id)
        assigned_inc_ids = [
            row.incident_id
            for row in db.query(IncidentAssignment)
            .filter(
                (IncidentAssignment.assigned_user_id == current_user.id)
                | (IncidentAssignment.team_id == current_user.team_id)
            )
            .all()
        ]
        q = q.filter(Incident.id.in_(assigned_inc_ids)) if assigned_inc_ids else q.filter(False)
    elif store_id is not None:
        q = q.filter(Incident.store_id == store_id)

    if category:
        q = q.filter(Incident.category == category)
    if severity:
        q = q.filter(Incident.severity == severity)
    if status_filter:
        q = q.filter(Incident.status == status_filter)
    if search:
        like = f"%{search}%"
        q = q.filter((Incident.title.ilike(like)) | (Incident.description.ilike(like)) | (Incident.incident_code.ilike(like)))

    incidents = q.order_by(Incident.reported_at.desc()).limit(limit).all()
    return [_build_summary(i, db) for i in incidents]


@router.post("", response_model=IncidentDetailOut, status_code=status.HTTP_201_CREATED)
def create_incident(
    payload: IncidentCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    store = db.query(Store).filter(Store.id == payload.store_id).first()
    if not store:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found.")

    # 1. AI Multimodal Analysis
    ai_res = analyze_incident_multimodal(
        title=payload.title or "",
        description=payload.description,
        store_area=payload.store_area,
        voice_transcript=payload.voice_transcript,
    )

    category = (payload.category or ai_res.category).upper()
    subcategory = (payload.subcategory or ai_res.subcategory).upper()

    # 2. Rule-Based + Safety-Critical Severity Engine
    sev_res = compute_severity(
        category=category,
        subcategory=subcategory,
        description=payload.description,
        store_area=payload.store_area,
        ai_suggested_severity=payload.severity_override or ai_res.severity,
        safety_risk=ai_res.safety_risk,
    )
    if payload.severity_override and not sev_res.safety_override:
        sev = payload.severity_override.upper()
        prio = {"CRITICAL": "P1", "HIGH": "P2", "MEDIUM": "P3", "LOW": "P4"}.get(sev, sev_res.priority)
    else:
        sev, prio = sev_res.severity, sev_res.priority

    # 3. SLA Policy lookup
    sla = db.query(SLAPolicy).filter(SLAPolicy.priority == prio).first()
    now = datetime.now(timezone.utc)
    ack_due = now + timedelta(minutes=sla.ack_target_minutes if sla else 30)
    arrival_due = now + timedelta(minutes=sla.arrival_target_minutes if sla else 90)
    res_due = now + timedelta(minutes=sla.resolution_target_minutes if sla else 240)

    inc = Incident(
        incident_code=_generate_incident_code(db),
        title=(payload.title or ai_res.suggested_title)[:200],
        description=payload.description,
        store_id=payload.store_id,
        store_area=payload.store_area,
        reporter_id=current_user.id,
        equipment_id=payload.equipment_id,
        category=category,
        subcategory=subcategory,
        priority=prio,
        severity=sev,
        severity_score=sev_res.score,
        severity_explanation=sev_res.explanation,
        status="TRIAGED",
        internal_department=ai_res.internal_department,
        required_specialization=ai_res.required_specialization,
        external_dispatch_required=ai_res.external_dispatch_required,
        ai_analysis_json=ai_res.model_dump(),
        ai_confidence=ai_res.confidence,
        sla_policy_id=sla.id if sla else None,
        ack_due_at=ack_due,
        arrival_due_at=arrival_due,
        resolution_due_at=res_due,
        reported_at=now,
    )
    db.add(inc)
    db.flush()

    db.add(
        IncidentHistory(
            incident_id=inc.id,
            from_status="REPORTED",
            to_status="TRIAGED",
            actor_type="AI",
            actor_name="SmartStore AI Triage",
            note=f"Classified as {category}/{subcategory}, Severity {sev} ({prio}). {sev_res.explanation}",
        )
    )

    # 4. Store-First Operational Team & Member Allocation
    store_teams = (
        db.query(Team)
        .filter(Team.store_id == payload.store_id, Team.is_active.is_(True))
        .all()
    )
    ops_role = db.query(Role).filter(Role.name == RoleName.OPERATIONS_TEAM.value).first()
    store_ops_members = (
        db.query(User)
        .filter(
            User.role_id == ops_role.id,
            User.store_id == payload.store_id,
            User.is_active.is_(True),
        )
        .all()
        if ops_role else []
    )

    desired_specs = [
        category,
        subcategory,
        ai_res.required_specialization.upper(),
        ai_res.internal_department.upper(),
    ]

    def _team_score(team: Team) -> tuple:
        t_spec = (team.specialization or "").upper()
        # Lower rank = better match
        spec_rank = next((idx for idx, s in enumerate(desired_specs) if s and t_spec == s), 99)
        has_members = any(m.team_id == team.id for m in store_ops_members)
        # Prefer teams with matching specialization AND active members
        return (0 if has_members else 1, spec_rank, team.id)

    matching_team = min(store_teams, key=_team_score) if store_teams else None

    if matching_team:
        candidates = [m for m in store_ops_members if m.team_id == matching_team.id] or store_ops_members
        assigned_member_id = None
        if candidates:
            def _member_score(member: User) -> tuple:
                m_spec = (member.specialization or "").upper()
                spec_rank = next((idx for idx, s in enumerate(desired_specs) if s and m_spec == s), 99)
                active_load = (
                    db.query(IncidentAssignment)
                    .filter(
                        IncidentAssignment.assigned_user_id == member.id,
                        IncidentAssignment.status.in_(["ASSIGNED", "ACCEPTED", "IN_PROGRESS"]),
                    )
                    .count()
                )
                return (spec_rank, active_load, member.id)

            assigned_member_id = min(candidates, key=_member_score).id

        db.add(
            IncidentAssignment(
                incident_id=inc.id,
                team_id=matching_team.id,
                assigned_user_id=assigned_member_id,
                assigned_by_id=current_user.id,
                status="ASSIGNED",
                notes=f"Auto-allocated to store team '{matching_team.name}' ({matching_team.specialization}).",
            )
        )

    # 5. Automatic External Service Authority Dispatch
    if payload.auto_dispatch and inc.external_dispatch_required:
        dispatch_incident_to_authority(db, incident=inc)

    log_audit(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role.name,
        actor_name=current_user.full_name,
        action="INCIDENT_CREATED",
        entity_type="Incident",
        entity_id=inc.incident_code,
        details={"category": category, "severity": sev, "store_id": payload.store_id},
    )
    db.commit()
    db.refresh(inc)
    return _build_detail(inc, db)


@router.get("/duplicates/detect")
def list_duplicate_incidents(
    store_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(MANAGEMENT_ROLES)),
):
    role_name = current_user.role.name if current_user.role else ""
    scoped_store = current_user.store_id if role_name == RoleName.STORE_MANAGER.value else store_id
    return detect_duplicate_incidents(db, store_id=scoped_store)


@router.delete("/{incident_id}/duplicate")
def confirm_delete_duplicate(
    incident_id: int,
    original_incident_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(MANAGEMENT_ROLES)),
):
    if incident_id == original_incident_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot delete an incident as a duplicate of itself.")

    dup = db.query(Incident).filter(Incident.id == incident_id).first()
    orig = db.query(Incident).filter(Incident.id == original_incident_id).first()
    if not dup or not orig:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Original or duplicate incident not found.")

    role_name = current_user.role.name if current_user.role else ""
    if role_name == RoleName.STORE_MANAGER.value and dup.store_id != current_user.store_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Store Managers can only delete duplicates in their own store.")

    dup_code = dup.incident_code
    dup_title = dup.title
    orig_code = orig.incident_code

    db.add(
        IncidentHistory(
            incident_id=orig.id,
            from_status=orig.status,
            to_status=orig.status,
            actor_type="USER",
            actor_name=current_user.full_name,
            note=f"Confirmed duplicate {dup_code} permanently deleted; original {orig_code} preserved.",
        )
    )
    log_audit(
        db,
        actor_user_id=current_user.id,
        actor_role=role_name,
        actor_name=current_user.full_name,
        action="DUPLICATE_INCIDENT_DELETED",
        entity_type="Incident",
        entity_id=dup_code,
        details={"deleted_title": dup_title, "preserved_original_code": orig_code, "store_id": dup.store_id},
    )
    db.delete(dup)
    db.commit()
    return {"deleted": True, "deleted_incident_code": dup_code, "preserved_original_code": orig_code}


@router.get("/{incident_id}", response_model=IncidentDetailOut)
def get_incident(
    incident_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")
    _enforce_incident_store_access(inc, current_user, db)
    return _build_detail(inc, db)


@router.post("/{incident_id}/media", response_model=IncidentMediaOut)
def upload_incident_media(
    incident_id: int,
    media_type: str = Query("IMAGE"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")

    file_url, mime_type, size_bytes = save_upload_file(file, subfolder="incidents")
    media = IncidentMedia(
        incident_id=inc.id,
        media_type=media_type.upper(),
        file_url=file_url,
        mime_type=mime_type,
        file_size_bytes=size_bytes,
        uploaded_by_user_id=current_user.id,
    )
    db.add(media)
    db.commit()
    db.refresh(media)
    return media


@router.post("/{incident_id}/assign", response_model=IncidentDetailOut)
def manual_assign_incident(
    incident_id: int,
    payload: IncidentAssignRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(OPS_AND_MANAGEMENT_ROLES)),
):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")

    if payload.team_id:
        db.add(
            IncidentAssignment(
                incident_id=inc.id,
                team_id=payload.team_id,
                assigned_user_id=payload.assigned_user_id,
                assigned_by_id=current_user.id,
                status="ASSIGNED",
                notes=payload.notes or "Manually assigned.",
            )
        )

    if payload.authority_id:
        dispatch_incident_to_authority(
            db,
            incident=inc,
            manual_authority_id=payload.authority_id,
            assignment_role="MANUAL",
            actor_name=current_user.full_name,
        )

    log_audit(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role.name,
        actor_name=current_user.full_name,
        action="INCIDENT_MANUAL_ASSIGN",
        entity_type="Incident",
        entity_id=inc.incident_code,
        details=payload.model_dump(),
    )
    db.commit()
    db.refresh(inc)
    return _build_detail(inc, db)


@router.patch("/{incident_id}/status", response_model=IncidentDetailOut)
def update_incident_status(
    incident_id: int,
    payload: IncidentStatusUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(OPS_AND_MANAGEMENT_ROLES)),
):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")

    new_status = payload.status.upper()
    prev_status = inc.status
    inc.status = new_status
    now = datetime.now(timezone.utc)
    if new_status == "ACKNOWLEDGED" and not inc.acknowledged_at:
        inc.acknowledged_at = now
    elif new_status == "RESOLVED" and not inc.resolved_at:
        inc.resolved_at = now
    elif new_status == "VERIFIED":
        inc.verified_at = now
    elif new_status == "CLOSED":
        inc.closed_at = now

    db.add(
        IncidentHistory(
            incident_id=inc.id,
            from_status=prev_status,
            to_status=new_status,
            actor_type="USER",
            actor_name=current_user.full_name,
            note=payload.note,
        )
    )
    db.commit()
    db.refresh(inc)
    return _build_detail(inc, db)


@router.post("/{incident_id}/resolve", response_model=IncidentDetailOut)
def resolve_incident(
    incident_id: int,
    payload: IncidentResolveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(OPS_AND_MANAGEMENT_ROLES)),
):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")

    now = datetime.now(timezone.utc)
    prev_status = inc.status
    inc.status = "RESOLVED"
    inc.resolved_at = now

    existing_res = db.query(IncidentResolution).filter(IncidentResolution.incident_id == inc.id).first()
    if existing_res:
        existing_res.resolution_notes = payload.resolution_notes
        existing_res.root_cause = payload.root_cause
        existing_res.first_time_fix = payload.first_time_fix
    else:
        db.add(
            IncidentResolution(
                incident_id=inc.id,
                resolved_by_type="INTERNAL_TEAM",
                resolved_by_name=current_user.full_name,
                root_cause=payload.root_cause,
                resolution_notes=payload.resolution_notes,
                first_time_fix=payload.first_time_fix,
                resolved_at=now,
            )
        )

    db.add(
        IncidentHistory(
            incident_id=inc.id,
            from_status=prev_status,
            to_status="RESOLVED",
            actor_type="USER",
            actor_name=current_user.full_name,
            note=payload.resolution_notes,
        )
    )
    db.commit()
    db.refresh(inc)
    return _build_detail(inc, db)


@router.post("/{incident_id}/verify", response_model=IncidentDetailOut)
def verify_and_close_incident(
    incident_id: int,
    payload: IncidentVerifyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(MANAGEMENT_ROLES)),
):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")

    now = datetime.now(timezone.utc)
    prev_status = inc.status

    if payload.approved:
        inc.status = "CLOSED"
        inc.verified_at = now
        inc.closed_at = now
        res = db.query(IncidentResolution).filter(IncidentResolution.incident_id == inc.id).first()
        if res:
            res.verified_by_user_id = current_user.id
            res.verification_notes = payload.verification_notes
            res.verified_at = now
        note = payload.verification_notes or "Repair verified and incident closed by Store Manager."
    else:
        inc.status = "REOPENED"
        note = payload.verification_notes or "Verification failed; incident reopened."

    db.add(
        IncidentHistory(
            incident_id=inc.id,
            from_status=prev_status,
            to_status=inc.status,
            actor_type="USER",
            actor_name=current_user.full_name,
            note=note,
        )
    )
    log_audit(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role.name,
        actor_name=current_user.full_name,
        action="INCIDENT_VERIFIED" if payload.approved else "INCIDENT_REOPENED",
        entity_type="Incident",
        entity_id=inc.incident_code,
    )
    db.commit()
    db.refresh(inc)
    return _build_detail(inc, db)


@router.post("/{incident_id}/comments", response_model=IncidentCommentOut, status_code=status.HTTP_201_CREATED)
def add_comment(
    incident_id: int,
    payload: IncidentCommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")

    comment = IncidentComment(
        incident_id=inc.id,
        author_type="USER",
        author_id=current_user.id,
        author_name=current_user.full_name,
        body=payload.body,
        is_internal=payload.is_internal,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment
