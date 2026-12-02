from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class AIAnalyzeRequest(BaseModel):
    title: Optional[str] = ""
    description: str = Field(..., min_length=3)
    store_id: Optional[int] = None
    store_area: Optional[str] = ""
    voice_transcript: Optional[str] = None
    image_base64: Optional[str] = None
    image_mime_type: Optional[str] = "image/jpeg"


class AIIncidentAnalysis(BaseModel):
    """Strictly validated AI output. Never contains service authority names or contacts."""
    suggested_title: str
    category: str
    subcategory: str
    severity: str  # CRITICAL, HIGH, MEDIUM, LOW
    priority: str  # P1, P2, P3, P4
    internal_department: str
    required_specialization: str
    external_dispatch_required: bool
    customer_impact: str
    safety_risk: bool = False
    recommended_actions: List[str] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    model_source: str = "deterministic-fallback"


class RelatedIncidentItem(BaseModel):
    incident_id: int
    incident_code: str
    title: str
    store_id: int
    store_name: str
    category: str
    subcategory: str
    severity: str
    status: str
    similarity_score: float
    reported_at: datetime


class CorrelationResponse(BaseModel):
    incident_id: Optional[int] = None
    related_incidents: List[RelatedIncidentItem]
    cluster_detected: bool
    suspected_root_cause: str
    requires_human_confirmation: bool = True
    recommended_investigation: List[str]


class CopilotQueryRequest(BaseModel):
    question: str = Field(..., min_length=2)
    store_id: Optional[int] = None


class CopilotResponse(BaseModel):
    answer: str
    tools_used: List[str]
    supporting_records: List[Dict[str, Any]] = Field(default_factory=list)
    chart_data: Optional[List[Dict[str, Any]]] = None
    chart_type: Optional[str] = None
    recommendations: List[str] = Field(default_factory=list)
    data_timestamp: datetime
