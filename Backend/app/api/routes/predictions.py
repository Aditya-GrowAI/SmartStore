from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import role_guard
from app.core.database import get_db
from app.core.permissions import OPS_AND_MANAGEMENT_ROLES, RoleName
from app.models.user import User
from app.schemas.prediction import EquipmentRiskOut, ForecastOut
from app.services.predictive_engine import compute_equipment_risks, compute_store_forecasts

router = APIRouter(prefix="/api/predictions", tags=["Predictive Maintenance"])


@router.get("/equipment-risk", response_model=List[EquipmentRiskOut])
def equipment_risk(
    store_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(OPS_AND_MANAGEMENT_ROLES)),
):
    scoped = current_user.store_id if current_user.role.name == RoleName.STORE_MANAGER.value else store_id
    return compute_equipment_risks(db, store_id=scoped)


@router.get("/forecast", response_model=List[ForecastOut])
def failure_forecast(
    store_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(OPS_AND_MANAGEMENT_ROLES)),
):
    scoped = current_user.store_id if current_user.role.name == RoleName.STORE_MANAGER.value else store_id
    return compute_store_forecasts(db, store_id=scoped)
