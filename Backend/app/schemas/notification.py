from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel


class NotificationLogOut(BaseModel):
    id: int
    attempt_number: int
    provider: str
    status: str
    provider_response: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationOut(BaseModel):
    id: int
    incident_id: Optional[int] = None
    recipient_type: str
    recipient_name: str
    recipient_contact: str
    channel: str
    subject: Optional[str] = None
    message_body: str
    status: str
    provider_message_id: Optional[str] = None
    failure_reason: Optional[str] = None
    retry_count: int
    sent_at: Optional[datetime] = None
    acknowledged_at: Optional[datetime] = None
    created_at: datetime
    logs: List[NotificationLogOut] = []

    model_config = {"from_attributes": True}
