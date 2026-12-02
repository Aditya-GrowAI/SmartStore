from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_external_token_payload
from app.core.database import get_db
from app.core.security import create_external_token, decode_token, verify_password
from app.core.storage import save_upload_file
from app.models.authority import IncidentServiceAssignment, ServiceAuthority, ServiceAuthorityResponse
from app.models.incident import Incident, IncidentHistory, IncidentMedia, IncidentResolution, SLAPolicy
from app.models.notification import Notification
from app.models.user import Store, User
from app.schemas.dispatch import (
    DispatchAcceptRequest,
    DispatchCompleteRequest,
    DispatchRejectRequest,
    DispatchStatusRequest,
    ExternalAssignmentOut,
    ExternalVerifyRequest,
)
from app.services.dispatch_engine import handle_rejection_and_fallback
from app.services.notification_service import send_notification

router = APIRouter(prefix="/api/external", tags=["External Service Authority Portal"])


def _to_external_out(sa: IncidentServiceAssignment, db: Session) -> ExternalAssignmentOut:
    inc = db.query(Incident).filter(Incident.id == sa.incident_id).first()
    store = db.query(Store).filter(Store.id == inc.store_id).first()
    mgr = db.query(User).filter(User.id == store.manager_id).first() if store and store.manager_id else None
    sla = db.query(SLAPolicy).filter(SLAPolicy.id == inc.sla_policy_id).first() if inc.sla_policy_id else None
    media_urls = [m.file_url for m in inc.media]

    return ExternalAssignmentOut(
        assignment_id=sa.id,
        incident_id=inc.id,
        incident_code=inc.incident_code,
        store_name=store.name if store else f"Store #{inc.store_id}",
        store_address=store.address if store else "",
        store_manager_contact=f"{mgr.full_name} ({mgr.phone or mgr.email})" if mgr else None,
        issue_title=inc.title,
        category=inc.category,
        subcategory=inc.subcategory,
        store_area=inc.store_area,
        severity=inc.severity,
        priority=inc.priority,
        description=inc.description,
        status=sa.status,
        assignment_role=sa.assignment_role,
        estimated_arrival_minutes=sa.estimated_arrival_minutes,
        expected_response_minutes=sla.ack_target_minutes if sla else 30,
        assigned_at=sa.assigned_at,
        media_urls=media_urls,
    )


class ExternalLoginRequest(BaseModel):
    email: str
    password: str


@router.post("/login")
def external_login(payload: ExternalLoginRequest, db: Session = Depends(get_db)):
    auth = db.query(ServiceAuthority).filter(ServiceAuthority.email == payload.email).first()
    if not auth or not auth.hashed_password or not verify_password(payload.password, auth.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    if not auth.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Service authority account is inactive.")

    token = create_external_token(authority_id=auth.id, assignment_id=0, incident_id=0)
    return {
        "access_token": token,
        "authority_id": auth.id,
        "authority_code": auth.authority_code,
        "authority_name": auth.full_name,
        "specialization": auth.specialization,
        "email": auth.email,
    }


@router.post("/verify")
def verify_external_link(payload: ExternalVerifyRequest, db: Session = Depends(get_db)):
    decoded = decode_token(payload.token)
    if not decoded or decoded.get("type") != "external_authority":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired external portal link.")

    assignment_id = decoded.get("assignment_id")
    authority_id = decoded.get("authority_id")
    sa = db.query(IncidentServiceAssignment).filter(
        IncidentServiceAssignment.id == assignment_id,
        IncidentServiceAssignment.authority_id == authority_id,
    ).first()
    if not sa:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found.")

    if payload.otp and sa.otp_code and payload.otp != sa.otp_code:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid OTP code.")

    auth = db.query(ServiceAuthority).filter(ServiceAuthority.id == authority_id).first()
    return {
        "verified": True,
        "authority_id": authority_id,
        "authority_name": auth.full_name if auth else "Service Authority",
        "specialization": auth.specialization if auth else "",
        "assignment_id": assignment_id,
    }


@router.get("/assignments", response_model=List[ExternalAssignmentOut])
def list_external_assignments(
    token_payload: dict = Depends(get_external_token_payload),
    db: Session = Depends(get_db),
):
    authority_id = token_payload["authority_id"]
    rows = (
        db.query(IncidentServiceAssignment)
        .filter(IncidentServiceAssignment.authority_id == authority_id)
        .order_by(IncidentServiceAssignment.assigned_at.desc())
        .all()
    )
    return [_to_external_out(sa, db) for sa in rows]


@router.get("/assignments/{assignment_id}", response_model=ExternalAssignmentOut)
def get_external_assignment(
    assignment_id: int,
    token_payload: dict = Depends(get_external_token_payload),
    db: Session = Depends(get_db),
):
    sa = db.query(IncidentServiceAssignment).filter(
        IncidentServiceAssignment.id == assignment_id,
        IncidentServiceAssignment.authority_id == token_payload["authority_id"],
    ).first()
    if not sa:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found or access denied.")
    return _to_external_out(sa, db)


def _get_scoped_assignment(db: Session, assignment_id: int, token_payload: dict) -> IncidentServiceAssignment:
    sa = db.query(IncidentServiceAssignment).filter(
        IncidentServiceAssignment.id == assignment_id,
        IncidentServiceAssignment.authority_id == token_payload["authority_id"],
    ).first()
    if not sa:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found.")
    return sa


@router.post("/assignments/{assignment_id}/acknowledge", response_model=ExternalAssignmentOut)
def ext_acknowledge(
    assignment_id: int,
    token_payload: dict = Depends(get_external_token_payload),
    db: Session = Depends(get_db),
):
    sa = _get_scoped_assignment(db, assignment_id, token_payload)
    inc = db.query(Incident).filter(Incident.id == sa.incident_id).first()
    now = datetime.now(timezone.utc)
    sa.status = "ACKNOWLEDGED"
    sa.acknowledged_at = now
    if inc and not inc.acknowledged_at:
        inc.acknowledged_at = now
        inc.status = "ACKNOWLEDGED"
        db.add(IncidentHistory(incident_id=inc.id, from_status="NOTIFIED", to_status="ACKNOWLEDGED", actor_type="EXTERNAL_AUTHORITY", actor_name=sa.authority.full_name, note="Acknowledged via External Portal."))
    notif = db.query(Notification).filter(Notification.incident_id == sa.incident_id, Notification.recipient_id == sa.authority_id).order_by(Notification.created_at.desc()).first()
    if notif:
        notif.status = "ACKNOWLEDGED"
        notif.acknowledged_at = now
    db.add(ServiceAuthorityResponse(service_assignment_id=sa.id, authority_id=sa.authority_id, action="ACKNOWLEDGED"))
    db.commit()
    return _to_external_out(sa, db)


@router.post("/assignments/{assignment_id}/accept", response_model=ExternalAssignmentOut)
def ext_accept(
    assignment_id: int,
    payload: DispatchAcceptRequest,
    token_payload: dict = Depends(get_external_token_payload),
    db: Session = Depends(get_db),
):
    sa = _get_scoped_assignment(db, assignment_id, token_payload)
    inc = db.query(Incident).filter(Incident.id == sa.incident_id).first()
    now = datetime.now(timezone.utc)
    sa.status = "ACCEPTED"
    sa.accepted_at = now
    if not sa.acknowledged_at:
        sa.acknowledged_at = now
    sa.estimated_arrival_minutes = payload.estimated_arrival_minutes
    if inc:
        if not inc.acknowledged_at:
            inc.acknowledged_at = now
        inc.status = "ACCEPTED"
        db.add(IncidentHistory(incident_id=inc.id, from_status="ACKNOWLEDGED", to_status="ACCEPTED", actor_type="EXTERNAL_AUTHORITY", actor_name=sa.authority.full_name, note=f"Accepted via portal. ETA {payload.estimated_arrival_minutes} min."))
    db.add(ServiceAuthorityResponse(service_assignment_id=sa.id, authority_id=sa.authority_id, action="ACCEPTED", eta_minutes=payload.estimated_arrival_minutes, notes=payload.notes))
    db.commit()
    return _to_external_out(sa, db)


@router.post("/assignments/{assignment_id}/reject")
def ext_reject(
    assignment_id: int,
    payload: DispatchRejectRequest,
    token_payload: dict = Depends(get_external_token_payload),
    db: Session = Depends(get_db),
):
    sa = _get_scoped_assignment(db, assignment_id, token_payload)
    fallback = handle_rejection_and_fallback(db, assignment=sa, reason=payload.reason)
    db.commit()
    return {"rejected": True, "fallback_dispatched": fallback is not None}


@router.patch("/assignments/{assignment_id}/status", response_model=ExternalAssignmentOut)
def ext_update_status(
    assignment_id: int,
    payload: DispatchStatusRequest,
    token_payload: dict = Depends(get_external_token_payload),
    db: Session = Depends(get_db),
):
    sa = _get_scoped_assignment(db, assignment_id, token_payload)
    inc = db.query(Incident).filter(Incident.id == sa.incident_id).first()
    now = datetime.now(timezone.utc)
    new_st = payload.status.upper()
    sa.status = new_st
    if new_st == "WORK_IN_PROGRESS":
        sa.started_at = now
        if inc:
            if not inc.arrived_at:
                inc.arrived_at = now
            inc.status = "IN_PROGRESS"
    if inc:
        db.add(IncidentHistory(incident_id=inc.id, from_status=inc.status, to_status=new_st, actor_type="EXTERNAL_AUTHORITY", actor_name=sa.authority.full_name, note=payload.notes))
    db.add(ServiceAuthorityResponse(service_assignment_id=sa.id, authority_id=sa.authority_id, action="STATUS_UPDATE", notes=payload.notes))
    db.commit()
    return _to_external_out(sa, db)


@router.post("/assignments/{assignment_id}/evidence")
def ext_upload_evidence(
    assignment_id: int,
    file: UploadFile = File(...),
    token_payload: dict = Depends(get_external_token_payload),
    db: Session = Depends(get_db),
):
    sa = _get_scoped_assignment(db, assignment_id, token_payload)
    file_url, mime_type, size_bytes = save_upload_file(file, subfolder="repairs")
    media = IncidentMedia(
        incident_id=sa.incident_id,
        media_type="REPAIR_EVIDENCE",
        file_url=file_url,
        mime_type=mime_type,
        file_size_bytes=size_bytes,
        uploaded_by_authority_id=sa.authority_id,
    )
    db.add(media)
    db.commit()
    return {"file_url": file_url, "media_id": media.id}


@router.post("/assignments/{assignment_id}/complete", response_model=ExternalAssignmentOut)
def ext_complete(
    assignment_id: int,
    payload: DispatchCompleteRequest,
    token_payload: dict = Depends(get_external_token_payload),
    db: Session = Depends(get_db),
):
    sa = _get_scoped_assignment(db, assignment_id, token_payload)
    inc = db.query(Incident).filter(Incident.id == sa.incident_id).first()
    now = datetime.now(timezone.utc)
    sa.status = "RESOLVED"
    sa.completed_at = now
    sa.completion_notes = payload.completion_notes

    auth = db.query(ServiceAuthority).filter(ServiceAuthority.id == sa.authority_id).first()
    if auth:
        auth.total_completed += 1

    if inc:
        prev = inc.status
        inc.status = "RESOLVED"
        inc.resolved_at = now
        if not db.query(IncidentResolution).filter(IncidentResolution.incident_id == inc.id).first():
            db.add(
                IncidentResolution(
                    incident_id=inc.id,
                    resolved_by_type="EXTERNAL_AUTHORITY",
                    resolved_by_name=auth.full_name if auth else "Service Authority",
                    root_cause=payload.root_cause,
                    resolution_notes=payload.completion_notes,
                    first_time_fix=True,
                    resolved_at=now,
                )
            )
        db.add(IncidentHistory(incident_id=inc.id, from_status=prev, to_status="RESOLVED", actor_type="EXTERNAL_AUTHORITY", actor_name=auth.full_name if auth else "Authority", note=payload.completion_notes))

        store = db.query(Store).filter(Store.id == inc.store_id).first()
        if store and store.manager_id:
            mgr = db.query(User).filter(User.id == store.manager_id).first()
            if mgr:
                send_notification(
                    db,
                    incident_id=inc.id,
                    recipient_type="MANAGER",
                    recipient_id=mgr.id,
                    recipient_name=mgr.full_name,
                    recipient_contact=mgr.email,
                    channel="IN_APP",
                    subject=f"Repair Submitted — Verify {inc.incident_code}",
                    message_body=f"{auth.full_name if auth else 'Technician'} completed repair for {inc.incident_code}. Please verify and close.",
                )

    db.add(ServiceAuthorityResponse(service_assignment_id=sa.id, authority_id=sa.authority_id, action="COMPLETED", notes=payload.completion_notes))
    db.commit()
    return _to_external_out(sa, db)
