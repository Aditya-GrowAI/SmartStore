from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel


class EquipmentRiskOut(BaseModel):
    equipment_id: int
    equipment_code: str
    equipment_name: str
    equipment_type: str
    store_id: int
    store_name: str
    location_area: str
    age_months: int
    operating_hours: float
    historical_failures: int
    latest_temperature_c: Optional[float] = None
    latest_temperature_variance: Optional[float] = None
    risk_score: float
    failure_probability: float
    risk_category: str
    recommended_action: str
    maintenance_recommendation: str
    is_simulated_data: bool
    generated_at: datetime


class ForecastOut(BaseModel):
    store_id: int
    store_name: str
    predicted_incidents_next_30d: int
    high_risk_equipment_count: int
    top_risk_category: str
    is_simulated_data: bool
    recommendations: List[str]
