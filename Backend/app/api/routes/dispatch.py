from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, role_guard
from app.core.database import get_db
from app.core.permissions import OPS_AND_MANAGEMENT_ROLES
from app.models.authority import IncidentServiceAssignment, ServiceAuthority, ServiceAuthorityResponse
from app.models.incident import Incident, IncidentHistory, IncidentResolution
from app.models.notification import Notification
from app.models.user import Store, User
from app.schemas.dispatch import (
    DispatchAcceptRequest,
    DispatchCompleteRequest,
    DispatchRejectRequest,
    DispatchStatusRequest,
    DispatchTriggerRequest,
)
from app.services.dispatch_engine import dispatch_incident_to_authority, handle_rejection_and_fallback
from app.services.notification_service import send_notification

router = APIRouter(prefix="/api/dispatch", tags=["Dispatch"])


def _get_latest_assignment(db: Session, incident_id: int) -> IncidentServiceAssignment:
    sa = (
        db.query(IncidentServiceAssignment)
        .filter(IncidentServiceAssignment.incident_id == incident_id)
        .order_by(IncidentServiceAssignment.assigned_at.desc())
        .first()
    )
    if not sa:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No service assignment found for this incident.")
    return sa


@router.post("/{incident_id}")
def trigger_dispatch(
    incident_id: int,
    payload: Optional[DispatchTriggerRequest] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(OPS_AND_MANAGEMENT_ROLES)),
):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")

    sa = dispatch_incident_to_authority(
        db,
        incident=inc,
        manual_authority_id=payload.authority_id if payload else None,
        assignment_role=payload.assignment_role if payload else None,
        actor_name=current_user.full_name,
    )
    db.commit()
    if not sa:
        return {"dispatched": False, "message": "No available service authority found. Store Manager alerted."}
    return {"dispatched": True, "assignment_id": sa.id, "authority_id": sa.authority_id, "status": sa.status}


@router.post("/{incident_id}/acknowledge")
def acknowledge_dispatch(
    incident_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    sa = _get_latest_assignment(db, incident_id)
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    now = datetime.now(timezone.utc)
    sa.status = "ACKNOWLEDGED"
    sa.acknowledged_at = now
    if inc and not inc.acknowledged_at:
        inc.acknowledged_at = now
        inc.status = "ACKNOWLEDGED"
        db.add(IncidentHistory(incident_id=inc.id, from_status="NOTIFIED", to_status="ACKNOWLEDGED", actor_type="EXTERNAL_AUTHORITY", actor_name=sa.authority.full_name if sa.authority else "Authority", note="Service request acknowledged."))

    notif = db.query(Notification).filter(Notification.incident_id == incident_id, Notification.recipient_type == "SERVICE_AUTHORITY").order_by(Notification.created_at.desc()).first()
    if notif:
        notif.status = "ACKNOWLEDGED"
        notif.acknowledged_at = now

    db.add(ServiceAuthorityResponse(service_assignment_id=sa.id, authority_id=sa.authority_id, action="ACKNOWLEDGED"))
    db.commit()
    return {"status": sa.status, "acknowledged_at": now}


@router.post("/{incident_id}/accept")
def accept_dispatch(
    incident_id: int,
    payload: DispatchAcceptRequest,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    sa = _get_latest_assignment(db, incident_id)
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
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
        db.add(IncidentHistory(incident_id=inc.id, from_status="ACKNOWLEDGED", to_status="ACCEPTED", actor_type="EXTERNAL_AUTHORITY", actor_name=sa.authority.full_name if sa.authority else "Authority", note=f"Accepted. ETA: {payload.estimated_arrival_minutes} min."))

    db.add(ServiceAuthorityResponse(service_assignment_id=sa.id, authority_id=sa.authority_id, action="ACCEPTED", eta_minutes=payload.estimated_arrival_minutes, notes=payload.notes))
    db.commit()
    return {"status": sa.status, "estimated_arrival_minutes": sa.estimated_arrival_minutes}


@router.post("/{incident_id}/reject")
def reject_dispatch(
    incident_id: int,
    payload: DispatchRejectRequest,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    sa = _get_latest_assignment(db, incident_id)
    fallback = handle_rejection_and_fallback(db, assignment=sa, reason=payload.reason)
    db.commit()
    return {
        "rejected": True,
        "fallback_dispatched": fallback is not None,
        "fallback_authority_id": fallback.authority_id if fallback else None,
    }


@router.patch("/{incident_id}/status")
def update_dispatch_status(
    incident_id: int,
    payload: DispatchStatusRequest,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    sa = _get_latest_assignment(db, incident_id)
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    now = datetime.now(timezone.utc)
    new_st = payload.status.upper()
    sa.status = new_st
    if new_st == "WORK_IN_PROGRESS":
        sa.started_at = now
        if inc:
            if not inc.arrived_at:
                inc.arrived_at = now
            inc.status = "IN_PROGRESS"
    elif new_st == "ON_THE_WAY" and inc:
        inc.status = "ACCEPTED"

    if inc:
        db.add(IncidentHistory(incident_id=inc.id, from_status=inc.status, to_status=new_st, actor_type="EXTERNAL_AUTHORITY", actor_name=sa.authority.full_name if sa.authority else "Authority", note=payload.notes))
    db.add(ServiceAuthorityResponse(service_assignment_id=sa.id, authority_id=sa.authority_id, action="STATUS_UPDATE", notes=f"{new_st}: {payload.notes or ''}"))
    db.commit()
    return {"status": sa.status}


@router.post("/{incident_id}/complete")
def complete_dispatch(
    incident_id: int,
    payload: DispatchCompleteRequest,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    sa = _get_latest_assignment(db, incident_id)
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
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
        existing_res = db.query(IncidentResolution).filter(IncidentResolution.incident_id == inc.id).first()
        if not existing_res:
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
                    subject=f"Repair Completed — Verify {inc.incident_code}",
                    message_body=f"{auth.full_name if auth else 'Technician'} marked {inc.incident_code} as RESOLVED. Please verify and close.",
                )

    db.add(ServiceAuthorityResponse(service_assignment_id=sa.id, authority_id=sa.authority_id, action="COMPLETED", notes=payload.completion_notes))
    db.commit()
    return {"status": "RESOLVED", "completed_at": now}
