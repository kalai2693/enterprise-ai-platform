
from fastapi import Depends, HTTPException, status

from src.core.dependencies import get_current_user
from src.models.user import User
from src.models.role import UserRole


def require_roles(*allowed_roles: UserRole):
    async def role_checker(
        current_user: User = Depends(get_current_user),
    ):
        if current_user.role not in [role.value for role in allowed_roles]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource",
            )

        return current_user

    return role_checker
