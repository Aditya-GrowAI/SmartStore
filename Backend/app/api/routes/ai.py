from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, role_guard
from app.core.database import get_db
from app.core.permissions import MANAGEMENT_ROLES, OPS_AND_MANAGEMENT_ROLES
from app.models.user import User
from app.schemas.ai import (
    AIAnalyzeRequest,
    AIIncidentAnalysis,
    CopilotQueryRequest,
    CopilotResponse,
    CorrelationResponse,
)
from app.services.ai_analyzer import analyze_incident_multimodal
from app.services.copilot_service import answer_copilot_query
from app.services.correlation_service import find_related_incidents
from app.services.dispatch_engine import select_best_authority

router = APIRouter(prefix="/api/ai", tags=["AI & Intelligence"])


@router.post("/analyze-incident", response_model=AIIncidentAnalysis)
def analyze_incident(
    payload: AIAnalyzeRequest,
    _user: User = Depends(get_current_user),
):
    return analyze_incident_multimodal(
        title=payload.title or "",
        description=payload.description,
        store_area=payload.store_area or "",
        voice_transcript=payload.voice_transcript,
        image_base64=payload.image_base64,
        image_mime_type=payload.image_mime_type or "image/jpeg",
    )


@router.post("/classify", response_model=AIIncidentAnalysis)
def classify_incident(
    payload: AIAnalyzeRequest,
    _user: User = Depends(get_current_user),
):
    return analyze_incident_multimodal(
        title=payload.title or "",
        description=payload.description,
        store_area=payload.store_area or "",
        voice_transcript=payload.voice_transcript,
    )


@router.post("/recommend-assignment")
def recommend_assignment(
    store_id: int,
    subcategory: str,
    specialization: Optional[str] = None,
    db: Session = Depends(get_db),
    _user: User = Depends(role_guard(OPS_AND_MANAGEMENT_ROLES)),
):
    auth, role_label = select_best_authority(
        db,
        store_id=store_id,
        subcategory=subcategory,
        specialization=specialization,
    )
    if not auth:
        return {"recommended": False, "message": "No matching active service authority registered for this store."}
    return {
        "recommended": True,
        "assignment_role": role_label,
        "authority_id": auth.id,
        "authority_code": auth.authority_code,
        "full_name": auth.full_name,
        "designation": auth.designation,
        "specialization": auth.specialization,
        "availability_status": auth.availability_status,
        "avg_response_minutes": auth.avg_response_minutes,
    }


@router.get("/find-related-incidents", response_model=CorrelationResponse)
def get_related_incidents(
    incident_id: Optional[int] = Query(None),
    query_text: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _user: User = Depends(role_guard(OPS_AND_MANAGEMENT_ROLES)),
):
    return find_related_incidents(
        db,
        incident_id=incident_id,
        query_text=query_text,
        category=category,
    )


@router.post("/copilot", response_model=CopilotResponse)
def copilot_query(
    payload: CopilotQueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(MANAGEMENT_ROLES)),
):
    return answer_copilot_query(
        db,
        question=payload.question,
        user_role=current_user.role.name,
        user_store_id=current_user.store_id,
        requested_store_id=payload.store_id,
    )
