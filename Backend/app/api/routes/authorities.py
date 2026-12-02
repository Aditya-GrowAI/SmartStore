from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, role_guard
from app.core.database import get_db
from app.core.permissions import MANAGEMENT_ROLES, OPS_AND_MANAGEMENT_ROLES
from app.core.security import hash_password
from app.models.authority import (
    ServiceAuthority,
    ServiceAuthorityCategory,
    ServiceAuthorityStore,
    ServiceCategory,
)
from app.models.user import Store, User
from app.schemas.authority import (
    CategoryMappingCreate,
    CategoryMappingOut,
    ServiceAuthorityCreate,
    ServiceAuthorityOut,
    ServiceAuthorityUpdate,
    ServiceCategoryCreate,
    ServiceCategoryOut,
)
from app.services.audit_service import log_audit

router = APIRouter(prefix="/api", tags=["Service Authorities"])


def _to_authority_out(auth: ServiceAuthority, db: Session) -> ServiceAuthorityOut:
    store_ids = [link.store_id for link in auth.store_links]
    store_names = []
    if store_ids:
        stores = db.query(Store).filter(Store.id.in_(store_ids)).all()
        store_names = [s.name for s in stores]
    subcodes = [m.service_category.subcategory_code for m in auth.category_mappings if m.service_category]
    return ServiceAuthorityOut(
        id=auth.id,
        authority_code=auth.authority_code,
        full_name=auth.full_name,
        designation=auth.designation,
        phone=auth.phone,
        alt_phone=auth.alt_phone,
        email=auth.email,
        specialization=auth.specialization,
        service_category=auth.service_category,
        coverage_area=auth.coverage_area,
        working_hours=auth.working_hours,
        availability_status=auth.availability_status,
        preferred_channel=auth.preferred_channel,
        is_active=auth.is_active,
        avg_response_minutes=auth.avg_response_minutes,
        avg_resolution_minutes=auth.avg_resolution_minutes,
        total_completed=auth.total_completed,
        total_rejected=auth.total_rejected,
        store_ids=store_ids,
        store_names=store_names,
        category_subcodes=subcodes,
        created_at=auth.created_at,
    )


@router.get("/service-authorities", response_model=List[ServiceAuthorityOut])
def list_authorities(
    specialization: Optional[str] = Query(None),
    store_id: Optional[int] = Query(None),
    availability: Optional[str] = Query(None),
    include_inactive: bool = Query(False),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    q = db.query(ServiceAuthority)
    if not include_inactive:
        q = q.filter(ServiceAuthority.is_active.is_(True))
    if specialization:
        q = q.filter(ServiceAuthority.specialization == specialization)
    if availability:
        q = q.filter(ServiceAuthority.availability_status == availability)
    if store_id is not None:
        auth_ids = [r.authority_id for r in db.query(ServiceAuthorityStore).filter(ServiceAuthorityStore.store_id == store_id).all()]
        q = q.filter(ServiceAuthority.id.in_(auth_ids)) if auth_ids else q.filter(False)

    return [_to_authority_out(a, db) for a in q.order_by(ServiceAuthority.id.asc()).all()]


@router.post("/service-authorities", response_model=ServiceAuthorityOut, status_code=status.HTTP_201_CREATED)
def create_authority(
    payload: ServiceAuthorityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(MANAGEMENT_ROLES)),
):
    if db.query(ServiceAuthority).filter(ServiceAuthority.authority_code == payload.authority_code).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Authority code already exists.")

    auth = ServiceAuthority(
        authority_code=payload.authority_code,
        full_name=payload.full_name,
        designation=payload.designation,
        phone=payload.phone,
        alt_phone=payload.alt_phone,
        email=payload.email,
        hashed_password=hash_password(payload.password) if payload.password else None,
        specialization=payload.specialization,
        service_category=payload.service_category,
        coverage_area=payload.coverage_area,
        working_hours=payload.working_hours,
        availability_status=payload.availability_status,
        preferred_channel=payload.preferred_channel,
    )
    db.add(auth)
    db.flush()

    for sid in payload.store_ids:
        db.add(ServiceAuthorityStore(authority_id=auth.id, store_id=sid, is_primary_for_store=payload.is_primary))

    for cid in payload.category_ids:
        db.add(
            ServiceAuthorityCategory(
                authority_id=auth.id,
                service_category_id=cid,
                is_primary=payload.is_primary,
                priority_rank=1 if payload.is_primary else 2,
            )
        )

    log_audit(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role.name,
        actor_name=current_user.full_name,
        action="AUTHORITY_CREATED",
        entity_type="ServiceAuthority",
        entity_id=auth.authority_code,
    )
    db.commit()
    db.refresh(auth)
    return _to_authority_out(auth, db)


@router.get("/service-authorities/{authority_id}", response_model=ServiceAuthorityOut)
def get_authority(
    authority_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    auth = db.query(ServiceAuthority).filter(ServiceAuthority.id == authority_id).first()
    if not auth:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service authority not found.")
    return _to_authority_out(auth, db)


@router.patch("/service-authorities/{authority_id}", response_model=ServiceAuthorityOut)
def update_authority(
    authority_id: int,
    payload: ServiceAuthorityUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(MANAGEMENT_ROLES)),
):
    auth = db.query(ServiceAuthority).filter(ServiceAuthority.id == authority_id).first()
    if not auth:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service authority not found.")

    data = payload.model_dump(exclude_unset=True)
    store_ids = data.pop("store_ids", None)
    category_ids = data.pop("category_ids", None)
    raw_password = data.pop("password", None)

    for k, v in data.items():
        setattr(auth, k, v)
    if raw_password:
        auth.hashed_password = hash_password(raw_password)

    if store_ids is not None:
        db.query(ServiceAuthorityStore).filter(ServiceAuthorityStore.authority_id == auth.id).delete()
        for sid in store_ids:
            db.add(ServiceAuthorityStore(authority_id=auth.id, store_id=sid))

    if category_ids is not None:
        db.query(ServiceAuthorityCategory).filter(ServiceAuthorityCategory.authority_id == auth.id).delete()
        for cid in category_ids:
            db.add(ServiceAuthorityCategory(authority_id=auth.id, service_category_id=cid))

    log_audit(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role.name,
        actor_name=current_user.full_name,
        action="AUTHORITY_UPDATED",
        entity_type="ServiceAuthority",
        entity_id=auth.authority_code,
    )
    db.commit()
    db.refresh(auth)
    return _to_authority_out(auth, db)


@router.patch("/service-authorities/{authority_id}/availability", response_model=ServiceAuthorityOut)
def update_availability(
    authority_id: int,
    availability_status: str = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(OPS_AND_MANAGEMENT_ROLES)),
):
    auth = db.query(ServiceAuthority).filter(ServiceAuthority.id == authority_id).first()
    if not auth:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service authority not found.")
    auth.availability_status = availability_status.upper()
    db.commit()
    db.refresh(auth)
    return _to_authority_out(auth, db)


@router.delete("/service-authorities/{authority_id}")
def deactivate_authority(
    authority_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_guard(MANAGEMENT_ROLES)),
):
    auth = db.query(ServiceAuthority).filter(ServiceAuthority.id == authority_id).first()
    if not auth:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service authority not found.")
    auth.is_active = False
    auth.availability_status = "OFF_DUTY"
    log_audit(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role.name,
        actor_name=current_user.full_name,
        action="AUTHORITY_DEACTIVATED",
        entity_type="ServiceAuthority",
        entity_id=auth.authority_code,
    )
    db.commit()
    return {"deactivated": True, "authority_id": authority_id}


@router.get("/service-categories", response_model=List[ServiceCategoryOut])
def list_service_categories(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return db.query(ServiceCategory).filter(ServiceCategory.is_active.is_(True)).all()


@router.post("/service-categories", response_model=ServiceCategoryOut, status_code=status.HTTP_201_CREATED)
def create_service_category(
    payload: ServiceCategoryCreate,
    db: Session = Depends(get_db),
    _user: User = Depends(role_guard(MANAGEMENT_ROLES)),
):
    cat = ServiceCategory(**payload.model_dump())
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


@router.get("/service-category-mappings", response_model=List[CategoryMappingOut])
def list_category_mappings(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    rows = db.query(ServiceAuthorityCategory).all()
    out = []
    for m in rows:
        if m.authority and m.service_category:
            out.append(
                CategoryMappingOut(
                    id=m.id,
                    authority_id=m.authority_id,
                    authority_code=m.authority.authority_code,
                    authority_name=m.authority.full_name,
                    service_category_id=m.service_category_id,
                    category_code=m.service_category.category_code,
                    subcategory_code=m.service_category.subcategory_code,
                    display_name=m.service_category.display_name,
                    is_primary=m.is_primary,
                    priority_rank=m.priority_rank,
                )
            )
    return out


@router.post("/service-category-mappings", response_model=CategoryMappingOut, status_code=status.HTTP_201_CREATED)
def create_category_mapping(
    payload: CategoryMappingCreate,
    db: Session = Depends(get_db),
    _user: User = Depends(role_guard(MANAGEMENT_ROLES)),
):
    existing = (
        db.query(ServiceAuthorityCategory)
        .filter(
            ServiceAuthorityCategory.authority_id == payload.authority_id,
            ServiceAuthorityCategory.service_category_id == payload.service_category_id,
        )
        .first()
    )
    if existing:
        existing.is_primary = payload.is_primary
        existing.priority_rank = payload.priority_rank
        m = existing
    else:
        m = ServiceAuthorityCategory(**payload.model_dump())
        db.add(m)
    db.commit()
    db.refresh(m)
    return CategoryMappingOut(
        id=m.id,
        authority_id=m.authority_id,
        authority_code=m.authority.authority_code,
        authority_name=m.authority.full_name,
        service_category_id=m.service_category_id,
        category_code=m.service_category.category_code,
        subcategory_code=m.service_category.subcategory_code,
        display_name=m.service_category.display_name,
        is_primary=m.is_primary,
        priority_rank=m.priority_rank,
    )


@router.delete("/service-category-mappings/{mapping_id}")
def delete_category_mapping(
    mapping_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(role_guard(MANAGEMENT_ROLES)),
):
    m = db.query(ServiceAuthorityCategory).filter(ServiceAuthorityCategory.id == mapping_id).first()
    if not m:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mapping not found.")
    db.delete(m)
    db.commit()
    return {"deleted": True}
