
from fastapi import APIRouter, Depends

from src.core.permissions import require_roles
from src.models.role import UserRole
from src.models.user import User


router = APIRouter(
    prefix="/admin",
    tags=["Administration"],
)


@router.get("/dashboard")
async def admin_dashboard(
    current_user: User = Depends(
        require_roles(UserRole.ADMIN)
    ),
):
    return {
        "message": "Welcome to the Admin Dashboard",
        "user_id": current_user.id,
        "role": current_user.role,
    }
