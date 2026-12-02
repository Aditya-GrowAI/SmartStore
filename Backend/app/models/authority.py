from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class ServiceCategory(Base):
    __tablename__ = "service_categories"

    id = Column(Integer, primary_key=True, index=True)
    category_code = Column(String(64), nullable=False, index=True)       # e.g. ELECTRICAL
    subcategory_code = Column(String(64), unique=True, nullable=False, index=True)  # e.g. LIGHTING_FAILURE
    display_name = Column(String(120), nullable=False)
    required_specialization = Column(String(80), nullable=False, index=True)  # e.g. ELECTRICIAN
    default_internal_department = Column(String(64), nullable=False, default="FACILITIES")
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    authority_mappings = relationship("ServiceAuthorityCategory", back_populates="service_category", cascade="all, delete-orphan")


class ServiceAuthority(Base):
    __tablename__ = "service_authorities"

    id = Column(Integer, primary_key=True, index=True)
    authority_code = Column(String(32), unique=True, nullable=False, index=True)  # e.g. ELECTRICIAN_01
    full_name = Column(String(120), nullable=False)
    designation = Column(String(120), nullable=False)
    phone = Column(String(32), nullable=False)
    alt_phone = Column(String(32), nullable=True)
    email = Column(String(150), nullable=False)
    hashed_password = Column(String(255), nullable=True)
    specialization = Column(String(80), nullable=False, index=True)
    service_category = Column(String(64), nullable=False, index=True)
    coverage_area = Column(String(150), nullable=False)
    working_hours = Column(String(80), nullable=False, default="08:00-22:00")
    availability_status = Column(String(24), nullable=False, default="AVAILABLE", index=True)  # AVAILABLE, BUSY, OFF_DUTY
    preferred_channel = Column(String(24), nullable=False, default="WHATSAPP")  # SMS, WHATSAPP, EMAIL
    is_active = Column(Boolean, default=True, nullable=False, index=True)

    avg_response_minutes = Column(Float, default=20.0, nullable=False)
    avg_resolution_minutes = Column(Float, default=90.0, nullable=False)
    total_completed = Column(Integer, default=0, nullable=False)
    total_rejected = Column(Integer, default=0, nullable=False)

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    category_mappings = relationship("ServiceAuthorityCategory", back_populates="authority", cascade="all, delete-orphan")
    store_links = relationship("ServiceAuthorityStore", back_populates="authority", cascade="all, delete-orphan")
    assignments = relationship("IncidentServiceAssignment", back_populates="authority")


class ServiceAuthorityCategory(Base):
    __tablename__ = "service_authority_categories"

    id = Column(Integer, primary_key=True, index=True)
    authority_id = Column(Integer, ForeignKey("service_authorities.id", ondelete="CASCADE"), nullable=False, index=True)
    service_category_id = Column(Integer, ForeignKey("service_categories.id", ondelete="CASCADE"), nullable=False, index=True)
    is_primary = Column(Boolean, default=True, nullable=False)
    priority_rank = Column(Integer, default=1, nullable=False)  # 1=Primary, 2=Backup, etc.
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    authority = relationship("ServiceAuthority", back_populates="category_mappings")
    service_category = relationship("ServiceCategory", back_populates="authority_mappings")

    __table_args__ = (
        UniqueConstraint("authority_id", "service_category_id", name="uq_authority_category"),
    )


class ServiceAuthorityStore(Base):
    __tablename__ = "service_authority_stores"

    id = Column(Integer, primary_key=True, index=True)
    authority_id = Column(Integer, ForeignKey("service_authorities.id", ondelete="CASCADE"), nullable=False, index=True)
    store_id = Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True)
    is_primary_for_store = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    authority = relationship("ServiceAuthority", back_populates="store_links")
    store = relationship("Store", back_populates="authority_links")

    __table_args__ = (
        UniqueConstraint("authority_id", "store_id", name="uq_authority_store"),
    )


class IncidentServiceAssignment(Base):
    __tablename__ = "incident_service_assignments"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(Integer, ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False, index=True)
    authority_id = Column(Integer, ForeignKey("service_authorities.id"), nullable=False, index=True)
    assignment_role = Column(String(24), nullable=False, default="PRIMARY")  # PRIMARY, BACKUP, MANUAL
    status = Column(String(32), nullable=False, default="NOTIFIED", index=True)
    # NOTIFIED, ACKNOWLEDGED, ACCEPTED, REJECTED, ON_THE_WAY, WORK_IN_PROGRESS, RESOLVED, ESCALATED
    idempotency_key = Column(String(120), unique=True, nullable=False)
    portal_token_jti = Column(String(64), nullable=True)
    otp_code = Column(String(12), nullable=True)
    estimated_arrival_minutes = Column(Integer, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    completion_notes = Column(Text, nullable=True)

    assigned_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    acknowledged_at = Column(DateTime(timezone=True), nullable=True)
    accepted_at = Column(DateTime(timezone=True), nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    incident = relationship("Incident", back_populates="service_assignments")
    authority = relationship("ServiceAuthority", back_populates="assignments")
    responses = relationship("ServiceAuthorityResponse", back_populates="service_assignment", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_service_assign_auth_status", "authority_id", "status"),
    )


class ServiceAuthorityResponse(Base):
    __tablename__ = "service_authority_responses"

    id = Column(Integer, primary_key=True, index=True)
    service_assignment_id = Column(Integer, ForeignKey("incident_service_assignments.id", ondelete="CASCADE"), nullable=False, index=True)
    authority_id = Column(Integer, ForeignKey("service_authorities.id"), nullable=False, index=True)
    action = Column(String(32), nullable=False)  # ACKNOWLEDGED, ACCEPTED, REJECTED, ETA_UPDATE, STATUS_UPDATE, COMPLETED
    eta_minutes = Column(Integer, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    service_assignment = relationship("IncidentServiceAssignment", back_populates="responses")
