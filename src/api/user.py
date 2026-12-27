
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.connection import get_db
from src.schemas.user import UserCreate, UserResponse
from src.services.user_service import create_user, get_user_by_id
from src.services.tenant_service import get_tenant_by_id


router = APIRouter(
    prefix="/tenants/{tenant_id}/users",
    tags=["Users"],
)


@router.post(
    "/",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_user(
    tenant_id: int,
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db),
):
    tenant = await get_tenant_by_id(db, tenant_id)

    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )

    try:
        return await create_user(db, tenant_id, user_data)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )


@router.get("/{user_id}", response_model=UserResponse)
async def read_user(
    tenant_id: int,
    user_id: int,
    db: AsyncSession = Depends(get_db),
):
    user = await get_user_by_id(db, tenant_id, user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return user
