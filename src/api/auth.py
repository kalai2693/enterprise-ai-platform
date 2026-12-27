
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.connection import get_db
from src.schemas.auth import LoginRequest, TokenResponse
from src.services.user_service import (
    get_user_by_email,
    verify_password,
)
from src.services.tenant_service import get_tenant_by_id
from src.core.security import create_access_token


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post("/login", response_model=TokenResponse)
async def login(
    login_data: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    tenant = await get_tenant_by_id(db, login_data.tenant_id)

    if tenant is None or not tenant.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid login credentials",
        )

    user = await get_user_by_email(
        db,
        login_data.tenant_id,
        str(login_data.email),
    )

    if (
        user is None
        or not user.is_active
        or not verify_password(
            login_data.password,
            user.hashed_password,
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid login credentials",
        )

    token = create_access_token(
        subject=str(user.id),
        tenant_id=user.tenant_id,
    )

    return TokenResponse(access_token=token)
