from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class SLAPolicy(Base):
    __tablename__ = "sla_policies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    priority = Column(String(16), unique=True, nullable=False, index=True)  # P1, P2, P3, P4
    severity = Column(String(16), nullable=False)  # CRITICAL, HIGH, MEDIUM, LOW
    ack_target_minutes = Column(Integer, nullable=False)
    arrival_target_minutes = Column(Integer, nullable=False)
    resolution_target_minutes = Column(Integer, nullable=False)
    escalation_after_minutes = Column(Integer, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)
    incident_code = Column(String(32), unique=True, nullable=False, index=True)  # INC-2026-00001
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    store_id = Column(Integer, ForeignKey("stores.id"), nullable=False, index=True)
    store_area = Column(String(120), nullable=False)
    reporter_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    equipment_id = Column(Integer, ForeignKey("equipment.id", use_alter=True, name="fk_incident_equipment"), nullable=True, index=True)

    category = Column(String(64), nullable=False, index=True)
    subcategory = Column(String(64), nullable=False, index=True)
    priority = Column(String(16), nullable=False, index=True)  # P1, P2, P3, P4
    severity = Column(String(16), nullable=False, index=True)  # CRITICAL, HIGH, MEDIUM, LOW
    severity_score = Column(Float, nullable=False, default=50.0)
    severity_explanation = Column(Text, nullable=True)

    status = Column(String(32), nullable=False, default="REPORTED", index=True)
    internal_department = Column(String(64), nullable=True)
    required_specialization = Column(String(64), nullable=True, index=True)
    external_dispatch_required = Column(Boolean, default=True, nullable=False)

    ai_analysis_json = Column(JSON, nullable=True)
    ai_confidence = Column(Float, nullable=True)
    embedding_vector = Column(JSON, nullable=True)  # Portable vector storage (maps to pgvector in Postgres)

    sla_policy_id = Column(Integer, ForeignKey("sla_policies.id"), nullable=True)
    ack_due_at = Column(DateTime(timezone=True), nullable=True)
    arrival_due_at = Column(DateTime(timezone=True), nullable=True)
    resolution_due_at = Column(DateTime(timezone=True), nullable=True)
    acknowledged_at = Column(DateTime(timezone=True), nullable=True)
    arrived_at = Column(DateTime(timezone=True), nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    closed_at = Column(DateTime(timezone=True), nullable=True)
    sla_breached = Column(Boolean, default=False, nullable=False)
    escalated_count = Column(Integer, default=0, nullable=False)

    servicenow_sys_id = Column(String(64), nullable=True, index=True)
    reported_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    store = relationship("Store", back_populates="incidents")
    reporter = relationship("User", back_populates="reported_incidents", foreign_keys=[reporter_id])
    sla_policy = relationship("SLAPolicy")
    media = relationship("IncidentMedia", back_populates="incident", cascade="all, delete-orphan")
    internal_assignments = relationship("IncidentAssignment", back_populates="incident", cascade="all, delete-orphan")
    service_assignments = relationship("IncidentServiceAssignment", back_populates="incident", cascade="all, delete-orphan")
    history = relationship("IncidentHistory", back_populates="incident", cascade="all, delete-orphan", order_by="IncidentHistory.created_at")
    comments = relationship("IncidentComment", back_populates="incident", cascade="all, delete-orphan", order_by="IncidentComment.created_at")
    resolution = relationship("IncidentResolution", back_populates="incident", uselist=False, cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_incidents_store_status", "store_id", "status"),
        Index("ix_incidents_cat_sev", "category", "severity"),
    )


class IncidentMedia(Base):
    __tablename__ = "incident_media"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(Integer, ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False, index=True)
    media_type = Column(String(24), nullable=False)  # IMAGE, VIDEO, VOICE, REPAIR_EVIDENCE
    file_url = Column(String(500), nullable=False)
    mime_type = Column(String(100), nullable=True)
    file_size_bytes = Column(Integer, nullable=True)
    transcript = Column(Text, nullable=True)
    uploaded_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    uploaded_by_authority_id = Column(Integer, ForeignKey("service_authorities.id", use_alter=True, name="fk_media_authority"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    incident = relationship("Incident", back_populates="media")


class IncidentAssignment(Base):
    __tablename__ = "incident_assignments"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(Integer, ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, index=True)
    assigned_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    assigned_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    status = Column(String(32), nullable=False, default="ASSIGNED", index=True)
    # ASSIGNED, ACCEPTED, REJECTED, IN_PROGRESS, COMPLETED
    notes = Column(Text, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    resolution_notes = Column(Text, nullable=True)
    started_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    started_by_name = Column(String(120), nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    completed_by_name = Column(String(120), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    incident = relationship("Incident", back_populates="internal_assignments")
    team = relationship("Team", back_populates="assignments")


class IncidentHistory(Base):
    __tablename__ = "incident_history"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(Integer, ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False, index=True)
    from_status = Column(String(32), nullable=True)
    to_status = Column(String(32), nullable=False)
    actor_type = Column(String(32), nullable=False)  # USER, SYSTEM, AI, EXTERNAL_AUTHORITY
    actor_name = Column(String(120), nullable=False)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    incident = relationship("Incident", back_populates="history")


class IncidentComment(Base):
    __tablename__ = "incident_comments"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(Integer, ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False, index=True)
    author_type = Column(String(32), nullable=False, default="USER")  # USER, EXTERNAL_AUTHORITY
    author_id = Column(Integer, nullable=True)
    author_name = Column(String(120), nullable=False)
    body = Column(Text, nullable=False)
    is_internal = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    incident = relationship("Incident", back_populates="comments")


class IncidentResolution(Base):
    __tablename__ = "incident_resolutions"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(Integer, ForeignKey("incidents.id", ondelete="CASCADE"), unique=True, nullable=False)
    resolved_by_type = Column(String(32), nullable=False)  # EXTERNAL_AUTHORITY, INTERNAL_TEAM, MANAGER
    resolved_by_name = Column(String(120), nullable=False)
    root_cause = Column(Text, nullable=True)
    resolution_notes = Column(Text, nullable=False)
    verified_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    verification_notes = Column(Text, nullable=True)
    first_time_fix = Column(Boolean, default=True, nullable=False)
    resolved_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    verified_at = Column(DateTime(timezone=True), nullable=True)

    incident = relationship("Incident", back_populates="resolution")
