from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, role_guard
from app.core.database import get_db
from app.core.permissions import MANAGEMENT_ROLES
from app.models.notification import Notification
from app.models.user import User
from app.schemas.notification import NotificationOut
from app.services.notification_service import retry_notification

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])


@router.get("", response_model=List[NotificationOut])
def list_notifications(
    channel: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    incident_id: Optional[int] = Query(None),
    limit: int = Query(100, le=300),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Notification)
    if channel:
        q = q.filter(Notification.channel == channel.upper())
    if status_filter:
        q = q.filter(Notification.status == status_filter.upper())
    if incident_id is not None:
        q = q.filter(Notification.incident_id == incident_id)
    return q.order_by(Notification.created_at.desc()).limit(limit).all()


@router.get("/{notification_id}", response_model=NotificationOut)
def get_notification(
    notification_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    notif = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notif:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    return notif


@router.post("/{notification_id}/retry", response_model=NotificationOut)
def retry_failed_notification(
    notification_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(role_guard(MANAGEMENT_ROLES)),
):
    notif = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notif:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    updated = retry_notification(db, notif)
    db.commit()
    db.refresh(updated)
    return updated
