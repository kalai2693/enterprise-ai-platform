
from fastapi import APIRouter, Depends

from src.core.dependencies import get_current_user
from src.models.user import User
from src.schemas.user import UserResponse


router = APIRouter(
    prefix="/profile",
    tags=["Profile"],
)


@router.get("/me", response_model=UserResponse)
async def read_my_profile(
    current_user: User = Depends(get_current_user),
):
    return current_user
