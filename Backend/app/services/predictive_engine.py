from datetime import datetime, timezone
from typing import List, Optional

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sqlalchemy.orm import Session

from app.models.equipment import Equipment, EquipmentMaintenance, EquipmentSensorReading, IncidentPrediction
from app.models.user import Store
from app.schemas.prediction import EquipmentRiskOut, ForecastOut


def _train_predictive_model() -> RandomForestClassifier:
    """
    Trains a lightweight Scikit-learn RandomForestClassifier on synthetic historical
    retail equipment telemetry features:
      [age_months, operating_hours, historical_failures, temp_variance, vibration_mm_s, days_since_maint]
    """
    rng = np.random.default_rng(42)
    n_samples = 400
    age = rng.integers(3, 84, size=n_samples)
    hours = age * rng.uniform(220, 480, size=n_samples)
    failures = rng.poisson(lam=np.clip(age / 18.0, 0.2, 5.0))
    temp_var = rng.uniform(0.3, 8.5, size=n_samples)
    vibration = rng.uniform(0.4, 7.2, size=n_samples)
    days_maint = rng.integers(5, 240, size=n_samples)

    risk_signal = (
        0.012 * age
        + 0.00004 * hours
        + 0.35 * failures
        + 0.25 * temp_var
        + 0.22 * vibration
        + 0.006 * days_maint
    )
    y = (risk_signal > 2.65).astype(int)
    X = np.column_stack([age, hours, failures, temp_var, vibration, days_maint])

    clf = RandomForestClassifier(n_estimators=60, max_depth=6, random_state=42)
    clf.fit(X, y)
    return clf


_MODEL = _train_predictive_model()


def _recommend_for_equipment(eq_type: str, risk_cat: str) -> tuple[str, str]:
    if risk_cat == "CRITICAL":
        return (
            f"Immediate inspection of {eq_type} unit within 24 hours.",
            "Schedule emergency preventive overhaul and prepare backup unit/vendor.",
        )
    if risk_cat == "HIGH":
        return (
            f"Prioritize {eq_type} diagnostics in next 72 hours.",
            "Replace worn components, clean filters/coils, and verify calibration.",
        )
    if risk_cat == "MEDIUM":
        return (
            f"Monitor {eq_type} telemetry and include in upcoming maintenance cycle.",
            "Perform standard preventive check within 14 days.",
        )
    return (
        "Continue routine automated monitoring.",
        "No immediate intervention required; maintain quarterly schedule.",
    )


def compute_equipment_risks(db: Session, store_id: Optional[int] = None) -> List[EquipmentRiskOut]:
    q = db.query(Equipment)
    if store_id is not None:
        q = q.filter(Equipment.store_id == store_id)
    equipment_list = q.all()

    results: List[EquipmentRiskOut] = []
    now = datetime.now(timezone.utc)

    for eq in equipment_list:
        store = db.query(Store).filter(Store.id == eq.store_id).first()
        latest_sensor = (
            db.query(EquipmentSensorReading)
            .filter(EquipmentSensorReading.equipment_id == eq.id)
            .order_by(EquipmentSensorReading.recorded_at.desc())
            .first()
        )
        latest_maint = (
            db.query(EquipmentMaintenance)
            .filter(EquipmentMaintenance.equipment_id == eq.id)
            .order_by(EquipmentMaintenance.performed_at.desc())
            .first()
        )

        temp_c = latest_sensor.temperature_c if latest_sensor else 22.0
        temp_var = latest_sensor.temperature_variance if latest_sensor and latest_sensor.temperature_variance is not None else 1.2
        vibration = latest_sensor.vibration_mm_s if latest_sensor and latest_sensor.vibration_mm_s is not None else 1.5

        if latest_maint and latest_maint.performed_at:
            p_at = latest_maint.performed_at
            if p_at.tzinfo is None:
                p_at = p_at.replace(tzinfo=timezone.utc)
            days_since_maint = max(1, (now - p_at).days)
        else:
            days_since_maint = 150

        features = np.array([[
            eq.age_months,
            eq.operating_hours,
            eq.historical_failures,
            temp_var,
            vibration,
            days_since_maint,
        ]])
        prob = float(_MODEL.predict_proba(features)[0][1])
        risk_score = round(prob * 100.0, 1)

        if risk_score >= 75.0:
            risk_cat = "CRITICAL"
        elif risk_score >= 55.0:
            risk_cat = "HIGH"
        elif risk_score >= 35.0:
            risk_cat = "MEDIUM"
        else:
            risk_cat = "LOW"

        rec_action, maint_rec = _recommend_for_equipment(eq.equipment_type, risk_cat)

        # Persist latest prediction snapshot
        pred = IncidentPrediction(
            equipment_id=eq.id,
            store_id=eq.store_id,
            risk_score=risk_score,
            failure_probability=round(prob, 4),
            risk_category=risk_cat,
            recommended_action=rec_action,
            maintenance_recommendation=maint_rec,
            model_version="rf-sklearn-v1.0",
            is_simulated_data=eq.is_simulated_sensor,
            generated_at=now,
        )
        db.add(pred)

        results.append(
            EquipmentRiskOut(
                equipment_id=eq.id,
                equipment_code=eq.equipment_code,
                equipment_name=eq.name,
                equipment_type=eq.equipment_type,
                store_id=eq.store_id,
                store_name=store.name if store else f"Store #{eq.store_id}",
                location_area=eq.location_area,
                age_months=eq.age_months,
                operating_hours=eq.operating_hours,
                historical_failures=eq.historical_failures,
                latest_temperature_c=temp_c,
                latest_temperature_variance=temp_var,
                risk_score=risk_score,
                failure_probability=round(prob, 4),
                risk_category=risk_cat,
                recommended_action=rec_action,
                maintenance_recommendation=maint_rec,
                is_simulated_data=eq.is_simulated_sensor,
                generated_at=now,
            )
        )

    db.commit()
    results.sort(key=lambda r: r.risk_score, reverse=True)
    return results


def compute_store_forecasts(db: Session, store_id: Optional[int] = None) -> List[ForecastOut]:
    risks = compute_equipment_risks(db, store_id=store_id)
    stores_q = db.query(Store)
    if store_id is not None:
        stores_q = stores_q.filter(Store.id == store_id)
    stores = stores_q.all()

    forecasts: List[ForecastOut] = []
    for st in stores:
        st_risks = [r for r in risks if r.store_id == st.id]
        high_risk = [r for r in st_risks if r.risk_category in ("CRITICAL", "HIGH")]
        predicted_30d = max(1, int(round(sum(r.failure_probability for r in st_risks) * 2.2)))

        top_cat = st_risks[0].equipment_type if st_risks else "HVAC"
        recs = [
            f"Prioritize preventive check for {r.equipment_name} ({r.risk_category} {r.risk_score}%)"
            for r in high_risk[:3]
        ] or ["All monitored equipment operating within normal thresholds."]

        forecasts.append(
            ForecastOut(
                store_id=st.id,
                store_name=st.name,
                predicted_incidents_next_30d=predicted_30d,
                high_risk_equipment_count=len(high_risk),
                top_risk_category=top_cat,
                is_simulated_data=True,
                recommendations=recs,
            )
        )
    return forecasts
