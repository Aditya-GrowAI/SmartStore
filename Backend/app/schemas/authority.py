from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr


class ServiceCategoryCreate(BaseModel):
    category_code: str
    subcategory_code: str
    display_name: str
    required_specialization: str
    default_internal_department: str = "FACILITIES"
    description: Optional[str] = None


class ServiceCategoryOut(ServiceCategoryCreate):
    id: int
    is_active: bool

    model_config = {"from_attributes": True}


class ServiceAuthorityCreate(BaseModel):
    authority_code: str
    full_name: str
    designation: str
    phone: str
    alt_phone: Optional[str] = None
    email: str
    password: Optional[str] = None
    specialization: str
    service_category: str
    coverage_area: str
    working_hours: str = "08:00-22:00"
    availability_status: str = "AVAILABLE"
    preferred_channel: str = "WHATSAPP"
    store_ids: List[int] = []
    category_ids: List[int] = []
    is_primary: bool = True


class ServiceAuthorityUpdate(BaseModel):
    full_name: Optional[str] = None
    designation: Optional[str] = None
    phone: Optional[str] = None
    alt_phone: Optional[str] = None
    email: Optional[str] = None
    password: Optional[str] = None
    specialization: Optional[str] = None
    service_category: Optional[str] = None
    coverage_area: Optional[str] = None
    working_hours: Optional[str] = None
    availability_status: Optional[str] = None
    preferred_channel: Optional[str] = None
    is_active: Optional[bool] = None
    store_ids: Optional[List[int]] = None
    category_ids: Optional[List[int]] = None


class ServiceAuthorityOut(BaseModel):
    id: int
    authority_code: str
    full_name: str
    designation: str
    phone: str
    alt_phone: Optional[str] = None
    email: str
    specialization: str
    service_category: str
    coverage_area: str
    working_hours: str
    availability_status: str
    preferred_channel: str
    is_active: bool
    avg_response_minutes: float
    avg_resolution_minutes: float
    total_completed: int
    total_rejected: int
    store_ids: List[int] = []
    store_names: List[str] = []
    category_subcodes: List[str] = []
    created_at: datetime


class CategoryMappingCreate(BaseModel):
    authority_id: int
    service_category_id: int
    is_primary: bool = True
    priority_rank: int = 1


class CategoryMappingOut(BaseModel):
    id: int
    authority_id: int
    authority_code: str
    authority_name: str
    service_category_id: int
    category_code: str
    subcategory_code: str
    display_name: str
    is_primary: bool
    priority_rank: int
