from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import relationship

from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(Integer, ForeignKey("incidents.id", ondelete="CASCADE"), nullable=True, index=True)
    recipient_type = Column(String(32), nullable=False)  # SERVICE_AUTHORITY, USER, MANAGER
    recipient_id = Column(Integer, nullable=True)
    recipient_name = Column(String(120), nullable=False)
    recipient_contact = Column(String(150), nullable=False)  # phone or email
    channel = Column(String(24), nullable=False, index=True)  # SMS, WHATSAPP, EMAIL, IN_APP
    subject = Column(String(200), nullable=True)
    message_body = Column(Text, nullable=False)
    status = Column(String(24), nullable=False, default="PENDING", index=True)
    # PENDING, SENT, DELIVERED, FAILED, ACKNOWLEDGED
    provider_message_id = Column(String(120), nullable=True)
    failure_reason = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0, nullable=False)
    idempotency_key = Column(String(120), unique=True, nullable=True)
    sent_at = Column(DateTime(timezone=True), nullable=True)
    acknowledged_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    logs = relationship("NotificationLog", back_populates="notification", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_notifications_status_channel", "status", "channel"),
    )


class NotificationLog(Base):
    __tablename__ = "notification_logs"

    id = Column(Integer, primary_key=True, index=True)
    notification_id = Column(Integer, ForeignKey("notifications.id", ondelete="CASCADE"), nullable=False, index=True)
    attempt_number = Column(Integer, nullable=False, default=1)
    provider = Column(String(40), nullable=False)  # sandbox, twilio_sms, msg91, twilio_whatsapp, smtp, in_app
    status = Column(String(24), nullable=False)
    provider_response = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    notification = relationship("Notification", back_populates="logs")
