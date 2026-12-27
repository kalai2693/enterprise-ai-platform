from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.connection import get_db
from src.schemas.tenant import TenantCreate, TenantResponse
from src.services.tenant_service import create_tenant, get_tenant_by_id


router = APIRouter(
    prefix="/tenants",
    tags=["Tenants"],
)


@router.post(
    "/",
    response_model=TenantResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_tenant(
    tenant_data: TenantCreate,
    db: AsyncSession = Depends(get_db),
):
    try:
        return await create_tenant(db, tenant_data)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )


@router.get("/{tenant_id}", response_model=TenantResponse)
async def read_tenant(
    tenant_id: int,
    db: AsyncSession = Depends(get_db),
):
    tenant = await get_tenant_by_id(db, tenant_id)

    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )

    return tenant
