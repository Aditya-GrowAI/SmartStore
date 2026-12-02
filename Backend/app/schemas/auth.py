from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    employee_code: str
    full_name: str
    email: EmailStr
    phone: Optional[str] = None
    designation: Optional[str] = None
    specialization: Optional[str] = None
    password: str
    role_name: str = "STORE_EMPLOYEE"
    store_id: Optional[int] = None
    team_id: Optional[int] = None


class UserOut(BaseModel):
    id: int
    auth_user_id: Optional[str] = None
    employee_code: str
    full_name: str
    email: str
    phone: Optional[str] = None
    designation: Optional[str] = None
    specialization: Optional[str] = None
    role: str
    store_id: Optional[int] = None
    store_name: Optional[str] = None
    team_id: Optional[int] = None
    team_name: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
