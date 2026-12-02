from typing import Any, Dict, List
from pydantic import BaseModel


class AnalyticsOverviewOut(BaseModel):
    total_incidents: int
    open_incidents: int
    critical_incidents: int
    overdue_incidents: int
    avg_acknowledgement_minutes: float
    avg_arrival_minutes: float
    avg_resolution_minutes: float
    sla_compliance_rate: float
    recurrence_rate: float
    first_time_resolution_rate: float
    notification_delivery_rate: float
    by_category: List[Dict[str, Any]]
    by_severity: List[Dict[str, Any]]
    by_status: List[Dict[str, Any]]
