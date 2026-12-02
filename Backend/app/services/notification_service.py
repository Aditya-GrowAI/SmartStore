import smtplib
import uuid
from datetime import datetime, timezone
from email.mime.text import MIMEText
from typing import Optional

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.notification import Notification, NotificationLog

settings = get_settings()


def _deliver_via_provider(notification: Notification) -> tuple[str, Optional[str], Optional[str], str]:
    """
    Execute delivery via configured provider or safe sandbox mode.
    Returns: (status, provider_message_id, failure_reason, provider_name)
    Never fabricates live carrier delivery receipts.
    """
    channel = notification.channel.upper()

    if channel == "IN_APP":
        return "DELIVERED", f"inapp-{uuid.uuid4().hex[:12]}", None, "in_app"

    if settings.NOTIFICATION_MODE.lower() != "live":
        return (
            "SENT",
            f"sandbox-{channel.lower()}-{uuid.uuid4().hex[:10]}",
            None,
            f"sandbox_{channel.lower()}",
        )

    # Live provider execution
    try:
        if channel == "SMS":
            if settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN and settings.TWILIO_SMS_FROM:
                url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.TWILIO_ACCOUNT_SID}/Messages.json"
                resp = httpx.post(
                    url,
                    auth=(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN),
                    data={
                        "From": settings.TWILIO_SMS_FROM,
                        "To": notification.recipient_contact,
                        "Body": notification.message_body,
                    },
                    timeout=10.0,
                )
                if resp.status_code in (200, 201):
                    sid = resp.json().get("sid")
                    return "SENT", sid, None, "twilio_sms"
                return "FAILED", None, f"Twilio SMS HTTP {resp.status_code}: {resp.text[:200]}", "twilio_sms"
            return "FAILED", None, "Twilio SMS credentials not configured", "twilio_sms"

        if channel == "WHATSAPP":
            if settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN and settings.TWILIO_WHATSAPP_FROM:
                url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.TWILIO_ACCOUNT_SID}/Messages.json"
                to_val = notification.recipient_contact
                if not to_val.startswith("whatsapp:"):
                    to_val = f"whatsapp:{to_val}"
                resp = httpx.post(
                    url,
                    auth=(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN),
                    data={
                        "From": settings.TWILIO_WHATSAPP_FROM,
                        "To": to_val,
                        "Body": notification.message_body,
                    },
                    timeout=10.0,
                )
                if resp.status_code in (200, 201):
                    sid = resp.json().get("sid")
                    return "SENT", sid, None, "twilio_whatsapp"
                return "FAILED", None, f"Twilio WhatsApp HTTP {resp.status_code}: {resp.text[:200]}", "twilio_whatsapp"
            return "FAILED", None, "Twilio WhatsApp credentials not configured", "twilio_whatsapp"

        if channel == "EMAIL":
            if settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD:
                msg = MIMEText(notification.message_body)
                msg["Subject"] = notification.subject or "SmartStore AI Notification"
                msg["From"] = settings.SMTP_FROM
                msg["To"] = notification.recipient_contact
                with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
                    server.starttls()
                    server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                    server.send_message(msg)
                return "SENT", f"smtp-{uuid.uuid4().hex[:10]}", None, "smtp"
            return "FAILED", None, "SMTP credentials not configured", "smtp"

        return "FAILED", None, f"Unsupported channel: {channel}", "unknown"
    except Exception as exc:
        return "FAILED", None, str(exc)[:300], f"{channel.lower()}_provider"


def send_notification(
    db: Session,
    *,
    incident_id: Optional[int],
    recipient_type: str,
    recipient_id: Optional[int],
    recipient_name: str,
    recipient_contact: str,
    channel: str,
    subject: Optional[str],
    message_body: str,
    idempotency_key: Optional[str] = None,
) -> Notification:
    if idempotency_key:
        existing = db.query(Notification).filter(Notification.idempotency_key == idempotency_key).first()
        if existing:
            return existing

    notif = Notification(
        incident_id=incident_id,
        recipient_type=recipient_type,
        recipient_id=recipient_id,
        recipient_name=recipient_name,
        recipient_contact=recipient_contact,
        channel=channel.upper(),
        subject=subject,
        message_body=message_body,
        status="PENDING",
        idempotency_key=idempotency_key,
    )
    db.add(notif)
    db.flush()

    status, provider_msg_id, failure_reason, provider_name = _deliver_via_provider(notif)
    notif.status = status
    notif.provider_message_id = provider_msg_id
    notif.failure_reason = failure_reason
    if status in ("SENT", "DELIVERED"):
        notif.sent_at = datetime.now(timezone.utc)

    log_entry = NotificationLog(
        notification_id=notif.id,
        attempt_number=1,
        provider=provider_name,
        status=status,
        provider_response=provider_msg_id or failure_reason,
    )
    db.add(log_entry)
    db.flush()
    return notif


def retry_notification(db: Session, notif: Notification) -> Notification:
    notif.retry_count += 1
    status, provider_msg_id, failure_reason, provider_name = _deliver_via_provider(notif)
    notif.status = status
    notif.provider_message_id = provider_msg_id or notif.provider_message_id
    notif.failure_reason = failure_reason
    if status in ("SENT", "DELIVERED"):
        notif.sent_at = datetime.now(timezone.utc)

    log_entry = NotificationLog(
        notification_id=notif.id,
        attempt_number=notif.retry_count + 1,
        provider=provider_name,
        status=status,
        provider_response=provider_msg_id or failure_reason,
    )
    db.add(log_entry)
    db.flush()
    return notif
