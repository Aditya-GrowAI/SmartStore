import secrets
import uuid
from datetime import datetime, timezone
from typing import List, Optional, Tuple

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import create_external_token
from app.models.authority import (
    IncidentServiceAssignment,
    ServiceAuthority,
    ServiceAuthorityCategory,
    ServiceAuthorityResponse,
    ServiceAuthorityStore,
    ServiceCategory,
)
from app.models.incident import Incident, IncidentHistory
from app.models.user import Store, User
from app.services.notification_service import send_notification


def _count_active_assignments(db: Session, authority_id: int) -> int:
    return (
        db.query(func.count(IncidentServiceAssignment.id))
        .filter(
            IncidentServiceAssignment.authority_id == authority_id,
            IncidentServiceAssignment.status.in_(["NOTIFIED", "ACKNOWLEDGED", "ACCEPTED", "ON_THE_WAY", "WORK_IN_PROGRESS"]),
        )
        .scalar()
        or 0
    )


def select_best_authority(
    db: Session,
    *,
    store_id: int,
    subcategory: str,
    specialization: Optional[str] = None,
    exclude_authority_ids: Optional[List[int]] = None,
) -> Tuple[Optional[ServiceAuthority], str]:
    """
    Selects the best registered, active service authority for a store & subcategory.
    Checks:
      1. Category mapping (primary/backup rank) or matching specialization
      2. Store coverage (ServiceAuthorityStore)
      3. Active & availability status
      4. Active workload & historical response time
    Returns (authority, assignment_role).
    """
    excluded = set(exclude_authority_ids or [])

    # Find authorities covering this store
    store_auth_ids = [
        row.authority_id
        for row in db.query(ServiceAuthorityStore).filter(ServiceAuthorityStore.store_id == store_id).all()
    ]

    # Candidate pool from explicit category mapping
    cat = db.query(ServiceCategory).filter(ServiceCategory.subcategory_code == subcategory).first()
    candidates: List[Tuple[ServiceAuthority, int, str]] = []

    if cat:
        mappings = (
            db.query(ServiceAuthorityCategory)
            .filter(ServiceAuthorityCategory.service_category_id == cat.id)
            .order_by(ServiceAuthorityCategory.priority_rank.asc())
            .all()
        )
        for m in mappings:
            auth = db.query(ServiceAuthority).filter(ServiceAuthority.id == m.authority_id).first()
            if not auth or not auth.is_active or auth.id in excluded:
                continue
            if store_auth_ids and auth.id not in store_auth_ids:
                continue
            role_label = "PRIMARY" if m.is_primary and m.priority_rank == 1 else "BACKUP"
            candidates.append((auth, m.priority_rank, role_label))

    # Fallback: match specialization directly within store coverage
    if not candidates and specialization:
        q = db.query(ServiceAuthority).filter(
            ServiceAuthority.is_active.is_(True),
            ServiceAuthority.specialization == specialization,
        )
        if store_auth_ids:
            q = q.filter(ServiceAuthority.id.in_(store_auth_ids))
        for auth in q.all():
            if auth.id not in excluded:
                candidates.append((auth, 2, "BACKUP" if excluded else "PRIMARY"))

    if not candidates:
        return None, "UNASSIGNED"

    # Score candidates: prefer AVAILABLE > BUSY, lower rank, lower workload, faster avg_response_minutes
    def score_key(item: Tuple[ServiceAuthority, int, str]):
        auth, rank, _ = item
        avail_penalty = 0 if auth.availability_status == "AVAILABLE" else (1 if auth.availability_status == "BUSY" else 5)
        workload = _count_active_assignments(db, auth.id)
        return (avail_penalty, rank, workload, auth.avg_response_minutes)

    candidates.sort(key=score_key)
    best_auth, _, role_label = candidates[0]
    return best_auth, role_label


def _build_sanitized_authority_message(
    *,
    incident: Incident,
    store: Store,
    manager: Optional[User],
    portal_link: str,
    otp_code: str,
    expected_minutes: int,
) -> str:
    mgr_contact = f"{manager.full_name} ({manager.phone or manager.email})" if manager else "Store Manager"
    return (
        f"NEW SERVICE REQUEST — SMARTSTORE AI\n\n"
        f"Incident ID: {incident.incident_code}\n"
        f"Store: {store.name} ({store.city})\n"
        f"Issue: {incident.subcategory.replace('_', ' ').title()}\n"
        f"Location: {incident.store_area}\n"
        f"Severity: {incident.severity} ({incident.priority})\n\n"
        f"Description:\n{incident.description}\n\n"
        f"Expected response: {expected_minutes} minutes.\n"
        f"Store Manager Contact: {mgr_contact}\n"
        f"Verification OTP: {otp_code}\n"
        f"Secure Incident Link: {portal_link}"
    )


def dispatch_incident_to_authority(
    db: Session,
    *,
    incident: Incident,
    manual_authority_id: Optional[int] = None,
    assignment_role: Optional[str] = None,
    exclude_authority_ids: Optional[List[int]] = None,
    actor_name: str = "SmartStore Dispatch Engine",
) -> Optional[IncidentServiceAssignment]:
    """
    Creates an IncidentServiceAssignment, generates an expiring portal token + OTP,
    sends direct notification to the authority, and notifies the Store Manager.
    If no authority is available, alerts the Store Manager and never silently discards the incident.
    """
    store = db.query(Store).filter(Store.id == incident.store_id).first()
    manager = db.query(User).filter(User.id == store.manager_id).first() if store and store.manager_id else None

    if manual_authority_id is not None:
        authority = db.query(ServiceAuthority).filter(ServiceAuthority.id == manual_authority_id, ServiceAuthority.is_active.is_(True)).first()
        role_label = assignment_role or "MANUAL"
    else:
        authority, role_label = select_best_authority(
            db,
            store_id=incident.store_id,
            subcategory=incident.subcategory,
            specialization=incident.required_specialization,
            exclude_authority_ids=exclude_authority_ids,
        )

    if not authority:
        # Alert Store Manager when no authority is registered/available
        if manager:
            send_notification(
                db,
                incident_id=incident.id,
                recipient_type="MANAGER",
                recipient_id=manager.id,
                recipient_name=manager.full_name,
                recipient_contact=manager.email,
                channel="IN_APP",
                subject=f"Manual Assignment Required: {incident.incident_code}",
                message_body=(
                    f"No active service authority matched {incident.subcategory} at {store.name if store else 'Store'}. "
                    f"Please assign a service authority manually."
                ),
                idempotency_key=f"no-auth-{incident.id}-{uuid.uuid4().hex[:6]}",
            )
        return None

    idem_key = f"dispatch-{incident.id}-auth-{authority.id}-{role_label}-{uuid.uuid4().hex[:8]}"
    otp_code = f"{secrets.randbelow(900000) + 100000}"

    assignment = IncidentServiceAssignment(
        incident_id=incident.id,
        authority_id=authority.id,
        assignment_role=role_label,
        status="NOTIFIED",
        idempotency_key=idem_key,
        otp_code=otp_code,
    )
    db.add(assignment)
    db.flush()

    token = create_external_token(authority.id, assignment.id, incident.id)
    assignment.portal_token_jti = token[:32]

    expected_minutes = 15 if incident.severity == "CRITICAL" else (30 if incident.severity == "HIGH" else 120)
    portal_link = f"/external-portal?token={token}"

    message_body = _build_sanitized_authority_message(
        incident=incident,
        store=store,
        manager=manager,
        portal_link=portal_link,
        otp_code=otp_code,
        expected_minutes=expected_minutes,
    )

    recipient_contact = authority.email if authority.preferred_channel == "EMAIL" else authority.phone
    send_notification(
        db,
        incident_id=incident.id,
        recipient_type="SERVICE_AUTHORITY",
        recipient_id=authority.id,
        recipient_name=authority.full_name,
        recipient_contact=recipient_contact,
        channel=authority.preferred_channel,
        subject=f"Service Request {incident.incident_code} — {incident.severity}",
        message_body=message_body,
        idempotency_key=f"notif-{idem_key}",
    )

    # Notify Store Manager of dispatch confirmation
    if manager:
        send_notification(
            db,
            incident_id=incident.id,
            recipient_type="MANAGER",
            recipient_id=manager.id,
            recipient_name=manager.full_name,
            recipient_contact=manager.email,
            channel="IN_APP",
            subject=f"Dispatched {incident.incident_code} to {authority.full_name}",
            message_body=f"{incident.incident_code} ({incident.severity}) dispatched to {authority.full_name} ({authority.designation}) via {authority.preferred_channel}.",
            idempotency_key=f"mgr-confirm-{idem_key}",
        )

    prev_status = incident.status
    incident.status = "NOTIFIED"
    db.add(
        IncidentHistory(
            incident_id=incident.id,
            from_status=prev_status,
            to_status="NOTIFIED",
            actor_type="SYSTEM",
            actor_name=actor_name,
            note=f"Dispatched ({role_label}) to {authority.full_name} [{authority.authority_code}] via {authority.preferred_channel}.",
        )
    )
    db.flush()
    return assignment


def handle_rejection_and_fallback(
    db: Session,
    *,
    assignment: IncidentServiceAssignment,
    reason: str,
) -> Optional[IncidentServiceAssignment]:
    """Marks current assignment REJECTED and automatically dispatches to backup authority."""
    now = datetime.now(timezone.utc)
    assignment.status = "REJECTED"
    assignment.rejection_reason = reason

    authority = db.query(ServiceAuthority).filter(ServiceAuthority.id == assignment.authority_id).first()
    if authority:
        authority.total_rejected += 1

    db.add(
        ServiceAuthorityResponse(
            service_assignment_id=assignment.id,
            authority_id=assignment.authority_id,
            action="REJECTED",
            notes=reason,
        )
    )

    incident = db.query(Incident).filter(Incident.id == assignment.incident_id).first()
    if not incident:
        return None

    db.add(
        IncidentHistory(
            incident_id=incident.id,
            from_status=incident.status,
            to_status="REJECTED",
            actor_type="EXTERNAL_AUTHORITY",
            actor_name=authority.full_name if authority else "External Authority",
            note=f"Rejected assignment: {reason}. Triggering backup authority fallback.",
        )
    )

    # Exclude all previously assigned authorities for this incident
    prev_ids = [
        row.authority_id
        for row in db.query(IncidentServiceAssignment).filter(IncidentServiceAssignment.incident_id == incident.id).all()
    ]

    return dispatch_incident_to_authority(
        db,
        incident=incident,
        exclude_authority_ids=prev_ids,
        actor_name="Fallback Escalation Engine",
    )
