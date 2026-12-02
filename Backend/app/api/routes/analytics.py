from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import role_guard
from app.core.database import get_db
from app.core.permissions import OPS_AND_MANAGEMENT_ROLES, RoleName
from app.models.user import User
from app.schemas.analytics import AnalyticsOverviewOut
from app.services.analytics_service import (
    get_authority_performance,
    get_overview_analytics,
    get_store_analytics,
    get_team_analytics,
    get_trend_analytics,
)

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/overview", response_model=AnalyticsOverviewOut)
def analytics_overview(
    store_id: Optional[int] = Query(None),
    category: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(OPS_AND_MANAGEMENT_ROLES)),
):
    scoped_store = current_user.store_id if current_user.role.name == RoleName.STORE_MANAGER.value else store_id
    return get_overview_analytics(db, store_id=scoped_store, category=category, severity=severity)


@router.get("/stores")
def analytics_stores(
    db: Session = Depends(get_db),
    _user: User = Depends(role_guard(OPS_AND_MANAGEMENT_ROLES)),
):
    return get_store_analytics(db)


@router.get("/teams")
def analytics_teams(
    db: Session = Depends(get_db),
    _user: User = Depends(role_guard(OPS_AND_MANAGEMENT_ROLES)),
):
    return get_team_analytics(db)


@router.get("/service-authorities")
def analytics_authorities(
    db: Session = Depends(get_db),
    _user: User = Depends(role_guard(OPS_AND_MANAGEMENT_ROLES)),
):
    return get_authority_performance(db)


@router.get("/trends")
def analytics_trends(
    db: Session = Depends(get_db),
    _user: User = Depends(role_guard(OPS_AND_MANAGEMENT_ROLES)),
):
    return get_trend_analytics(db)
