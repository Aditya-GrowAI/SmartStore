from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class IncidentCreateRequest(BaseModel):
    title: Optional[str] = None
    description: str = Field(..., min_length=5)
    store_id: int
    store_area: str = Field(..., min_length=2)
    category: Optional[str] = None
    subcategory: Optional[str] = None
    severity_override: Optional[str] = None
    equipment_id: Optional[int] = None
    voice_transcript: Optional[str] = None
    auto_dispatch: bool = True


class IncidentAssignRequest(BaseModel):
    team_id: Optional[int] = None
    assigned_user_id: Optional[int] = None
    authority_id: Optional[int] = None
    notes: Optional[str] = None


class IncidentStatusUpdateRequest(BaseModel):
    status: str
    note: Optional[str] = None


class IncidentResolveRequest(BaseModel):
    root_cause: Optional[str] = None
    resolution_notes: str = Field(..., min_length=3)
    first_time_fix: bool = True


class IncidentVerifyRequest(BaseModel):
    approved: bool = True
    verification_notes: Optional[str] = None


class IncidentCommentCreate(BaseModel):
    body: str = Field(..., min_length=1)
    is_internal: bool = False


class IncidentMediaOut(BaseModel):
    id: int
    media_type: str
    file_url: str
    mime_type: Optional[str] = None
    transcript: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class IncidentHistoryOut(BaseModel):
    id: int
    from_status: Optional[str] = None
    to_status: str
    actor_type: str
    actor_name: str
    note: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class IncidentCommentOut(BaseModel):
    id: int
    author_type: str
    author_name: str
    body: str
    is_internal: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ServiceAssignmentBrief(BaseModel):
    id: int
    authority_id: int
    authority_code: str
    authority_name: str
    authority_designation: str
    authority_phone: str
    specialization: str
    assignment_role: str
    status: str
    estimated_arrival_minutes: Optional[int] = None
    assigned_at: datetime
    acknowledged_at: Optional[datetime] = None
    accepted_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class IncidentSummaryOut(BaseModel):
    id: int
    incident_code: str
    title: str
    description: str
    store_id: int
    store_name: Optional[str] = None
    store_area: str
    reporter_id: int
    reporter_name: Optional[str] = None
    category: str
    subcategory: str
    priority: str
    severity: str
    severity_score: float
    status: str
    required_specialization: Optional[str] = None
    sla_breached: bool
    ack_due_at: Optional[datetime] = None
    resolution_due_at: Optional[datetime] = None
    reported_at: datetime
    assigned_authority_name: Optional[str] = None
    assigned_authority_status: Optional[str] = None


class IncidentDetailOut(IncidentSummaryOut):
    severity_explanation: Optional[str] = None
    internal_department: Optional[str] = None
    external_dispatch_required: bool
    ai_analysis_json: Optional[Dict[str, Any]] = None
    ai_confidence: Optional[float] = None
    acknowledged_at: Optional[datetime] = None
    arrived_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    verified_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    escalated_count: int
    media: List[IncidentMediaOut] = Field(default_factory=list)
    history: List[IncidentHistoryOut] = Field(default_factory=list)
    comments: List[IncidentCommentOut] = Field(default_factory=list)
    service_assignments: List[ServiceAssignmentBrief] = Field(default_factory=list)
    expected_response_minutes: Optional[int] = None
    notification_status: Optional[str] = None
