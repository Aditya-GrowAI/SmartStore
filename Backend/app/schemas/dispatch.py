from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class DispatchTriggerRequest(BaseModel):
    authority_id: Optional[int] = None
    assignment_role: str = "PRIMARY"


class DispatchAcceptRequest(BaseModel):
    estimated_arrival_minutes: int = 25
    notes: Optional[str] = None


class DispatchRejectRequest(BaseModel):
    reason: str


class DispatchStatusRequest(BaseModel):
    status: str  # ON_THE_WAY, WORK_IN_PROGRESS
    notes: Optional[str] = None


class DispatchCompleteRequest(BaseModel):
    completion_notes: str
    root_cause: Optional[str] = None


class ExternalVerifyRequest(BaseModel):
    token: str
    otp: Optional[str] = None


class ExternalAssignmentOut(BaseModel):
    assignment_id: int
    incident_id: int
    incident_code: str
    store_name: str
    store_address: str
    store_manager_contact: Optional[str] = None
    issue_title: str
    category: str
    subcategory: str
    store_area: str
    severity: str
    priority: str
    description: str
    status: str
    assignment_role: str
    estimated_arrival_minutes: Optional[int] = None
    expected_response_minutes: int
    assigned_at: datetime
    media_urls: list[str] = []
