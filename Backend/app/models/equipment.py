from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import relationship

from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Equipment(Base):
    __tablename__ = "equipment"

    id = Column(Integer, primary_key=True, index=True)
    equipment_code = Column(String(40), unique=True, nullable=False, index=True)
    name = Column(String(120), nullable=False)
    equipment_type = Column(String(64), nullable=False, index=True)  # HVAC, REFRIGERATION, ELECTRICAL, POS, SECURITY, PLUMBING
    store_id = Column(Integer, ForeignKey("stores.id"), nullable=False, index=True)
    location_area = Column(String(120), nullable=False)
    manufacturer = Column(String(100), nullable=True)
    install_date = Column(DateTime(timezone=True), nullable=False)
    operating_hours = Column(Float, default=0.0, nullable=False)
    age_months = Column(Integer, default=12, nullable=False)
    historical_failures = Column(Integer, default=0, nullable=False)
    status = Column(String(24), default="OPERATIONAL", nullable=False)  # OPERATIONAL, DEGRADED, FAILED, MAINTENANCE
    is_simulated_sensor = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    store = relationship("Store", back_populates="equipment_items")
    maintenance_records = relationship("EquipmentMaintenance", back_populates="equipment", cascade="all, delete-orphan")
    sensor_readings = relationship("EquipmentSensorReading", back_populates="equipment", cascade="all, delete-orphan")
    predictions = relationship("IncidentPrediction", back_populates="equipment", cascade="all, delete-orphan")


class EquipmentMaintenance(Base):
    __tablename__ = "equipment_maintenance"

    id = Column(Integer, primary_key=True, index=True)
    equipment_id = Column(Integer, ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False, index=True)
    maintenance_type = Column(String(40), nullable=False)  # PREVENTIVE, CORRECTIVE, EMERGENCY
    performed_by = Column(String(120), nullable=False)
    notes = Column(Text, nullable=True)
    cost = Column(Float, nullable=True)
    performed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    equipment = relationship("Equipment", back_populates="maintenance_records")


class EquipmentSensorReading(Base):
    __tablename__ = "equipment_sensor_readings"

    id = Column(Integer, primary_key=True, index=True)
    equipment_id = Column(Integer, ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False, index=True)
    temperature_c = Column(Float, nullable=True)
    temperature_variance = Column(Float, nullable=True)
    vibration_mm_s = Column(Float, nullable=True)
    power_draw_kw = Column(Float, nullable=True)
    is_simulated = Column(Boolean, default=True, nullable=False)
    recorded_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    equipment = relationship("Equipment", back_populates="sensor_readings")


class IncidentPrediction(Base):
    __tablename__ = "incident_predictions"

    id = Column(Integer, primary_key=True, index=True)
    equipment_id = Column(Integer, ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False, index=True)
    store_id = Column(Integer, ForeignKey("stores.id"), nullable=False, index=True)
    risk_score = Column(Float, nullable=False)  # 0-100
    failure_probability = Column(Float, nullable=False)  # 0.0-1.0
    risk_category = Column(String(24), nullable=False, index=True)  # CRITICAL, HIGH, MEDIUM, LOW
    recommended_action = Column(Text, nullable=False)
    maintenance_recommendation = Column(Text, nullable=False)
    model_version = Column(String(40), nullable=False, default="rf-v1.0")
    is_simulated_data = Column(Boolean, default=True, nullable=False)
    generated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    equipment = relationship("Equipment", back_populates="predictions")

    __table_args__ = (
        Index("ix_predictions_store_risk", "store_id", "risk_category"),
    )
