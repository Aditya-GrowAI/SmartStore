from enum import Enum
from fastapi import HTTPException, status


class RoleName(str, Enum):
    STORE_EMPLOYEE = "STORE_EMPLOYEE"
    STORE_MANAGER = "STORE_MANAGER"
    OPERATIONS_TEAM = "OPERATIONS_TEAM"
    REGIONAL_MANAGER = "REGIONAL_MANAGER"
    EXTERNAL_AUTHORITY = "EXTERNAL_AUTHORITY"
    SYSTEM_ADMIN = "SYSTEM_ADMIN"


INTERNAL_ROLES = {
    RoleName.STORE_EMPLOYEE.value,
    RoleName.STORE_MANAGER.value,
    RoleName.OPERATIONS_TEAM.value,
    RoleName.REGIONAL_MANAGER.value,
    RoleName.SYSTEM_ADMIN.value,
}

MANAGEMENT_ROLES = {
    RoleName.STORE_MANAGER.value,
    RoleName.REGIONAL_MANAGER.value,
    RoleName.SYSTEM_ADMIN.value,
}

OPS_AND_MANAGEMENT_ROLES = {
    RoleName.OPERATIONS_TEAM.value,
    RoleName.STORE_MANAGER.value,
    RoleName.REGIONAL_MANAGER.value,
    RoleName.SYSTEM_ADMIN.value,
}


def require_roles(user_role: str, allowed: set[str]) -> None:
    if user_role not in allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{user_role}' does not have permission for this action.",
        )
