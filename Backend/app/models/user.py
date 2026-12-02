from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import relationship

from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(64), unique=True, nullable=False, index=True)
    description = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    users = relationship("User", back_populates="role")


class Store(Base):
    __tablename__ = "stores"

    id = Column(Integer, primary_key=True, index=True)
    store_code = Column(String(32), unique=True, nullable=False, index=True)
    name = Column(String(120), nullable=False)
    region = Column(String(80), nullable=False, index=True)
    city = Column(String(80), nullable=False)
    address = Column(Text, nullable=False)
    phone = Column(String(32), nullable=True)
    manager_id = Column(Integer, ForeignKey("users.id", use_alter=True, name="fk_store_manager"), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    teams = relationship("Team", back_populates="store")
    incidents = relationship("Incident", back_populates="store")
    equipment_items = relationship("Equipment", back_populates="store")
    authority_links = relationship("ServiceAuthorityStore", back_populates="store", cascade="all, delete-orphan")


class Team(Base):
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    specialization = Column(String(80), nullable=False, index=True)
    store_id = Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True)
    lead_user_id = Column(Integer, ForeignKey("users.id", use_alter=True, name="fk_team_lead"), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    store = relationship("Store", back_populates="teams")
    members = relationship("User", back_populates="team", foreign_keys="User.team_id")
    assignments = relationship("IncidentAssignment", back_populates="team")

    __table_args__ = (
        Index("ix_teams_store_spec", "store_id", "specialization"),
    )


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    auth_user_id = Column(String(64), unique=True, nullable=True, index=True)  # Supabase Auth UUID
    employee_code = Column(String(32), unique=True, nullable=False, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    phone = Column(String(32), nullable=True)
    designation = Column(String(120), nullable=True)
    specialization = Column(String(80), nullable=True)
    hashed_password = Column(String(255), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False, index=True)
    store_id = Column(Integer, ForeignKey("stores.id"), nullable=True, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=True, index=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    role = relationship("Role", back_populates="users")
    store = relationship("Store", foreign_keys=[store_id])
    team = relationship("Team", back_populates="members", foreign_keys=[team_id])
    reported_incidents = relationship("Incident", back_populates="reporter", foreign_keys="Incident.reporter_id")

    __table_args__ = (
        Index("ix_users_store_role", "store_id", "role_id"),
    )
