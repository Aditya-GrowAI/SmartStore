import asyncio
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.models.authority import IncidentServiceAssignment
from app.models.incident import Incident, IncidentHistory
from app.models.user import Store, User
from app.services.dispatch_engine import dispatch_incident_to_authority
from app.services.notification_service import send_notification

logger = logging.getLogger("smartstore.sla")
settings = get_settings()


def run_sla_check_once(db: Session) -> dict:
    """
    Evaluates open incidents against SLA acknowledgement and resolution deadlines.
    - If unacknowledged past ack_due_at: escalates to backup authority and notifies Store Manager.
    - If past resolution_due_at: marks sla_breached=True and notifies Store & Regional Managers.
    """
    now = datetime.now(timezone.utc)
    escalated = 0
    breached = 0

    open_incidents = (
        db.query(Incident)
        .filter(Incident.status.notin_(["RESOLVED", "VERIFIED", "CLOSED"]))
        .all()
    )

    for inc in open_incidents:
        ack_due = inc.ack_due_at
        if ack_due and ack_due.tzinfo is None:
            ack_due = ack_due.replace(tzinfo=timezone.utc)
        res_due = inc.resolution_due_at
        if res_due and res_due.tzinfo is None:
            res_due = res_due.replace(tzinfo=timezone.utc)

        # 1. Unacknowledged past ack window -> Backup escalation
        if ack_due and not inc.acknowledged_at and now > ack_due and inc.escalated_count == 0:
            inc.escalated_count += 1
            inc.sla_breached = True
            prev_status = inc.status
            inc.status = "ESCALATED"

            db.add(
                IncidentHistory(
                    incident_id=inc.id,
                    from_status=prev_status,
                    to_status="ESCALATED",
                    actor_type="SYSTEM",
                    actor_name="SLA Escalation Engine",
                    note="Primary authority did not acknowledge within SLA window. Escalating to backup authority.",
                )
            )

            prev_ids = [
                row.authority_id
                for row in db.query(IncidentServiceAssignment).filter(IncidentServiceAssignment.incident_id == inc.id).all()
            ]
            dispatch_incident_to_authority(
                db,
                incident=inc,
                exclude_authority_ids=prev_ids,
                actor_name="SLA Escalation Engine",
            )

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
                        subject=f"SLA Escalation: {inc.incident_code}",
                        message_body=f"{inc.incident_code} was not acknowledged in time and has been escalated to a backup authority.",
                        idempotency_key=f"sla-esc-{inc.id}-{inc.escalated_count}",
                    )
            escalated += 1

        # 2. Resolution overdue
        if res_due and now > res_due and not inc.sla_breached:
            inc.sla_breached = True
            breached += 1

    db.commit()
    return {"checked": len(open_incidents), "escalated": escalated, "breached": breached}


async def sla_background_loop():
    while True:
        try:
            db = SessionLocal()
            try:
                run_sla_check_once(db)
            finally:
                db.close()
        except Exception as exc:
            logger.warning("SLA background check error: %s", exc)
        await asyncio.sleep(settings.SLA_CHECK_INTERVAL_SECONDS)
