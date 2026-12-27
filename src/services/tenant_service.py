
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.tenant import Tenant
from src.schemas.tenant import TenantCreate


async def create_tenant(
    db: AsyncSession,
    tenant_data: TenantCreate,
) -> Tenant:
    # Check whether the tenant slug already exists
    result = await db.execute(
        select(Tenant).where(Tenant.slug == tenant_data.slug)
    )

    existing_tenant = result.scalar_one_or_none()

    if existing_tenant:
        raise ValueError("Tenant slug already exists")

    # Create a new tenant
    tenant = Tenant(
        name=tenant_data.name,
        slug=tenant_data.slug,
    )

    db.add(tenant)
    await db.commit()
    await db.refresh(tenant)

    return tenant


async def get_tenant_by_id(
    db: AsyncSession,
    tenant_id: int,
) -> Tenant | None:
    result = await db.execute(
        select(Tenant).where(Tenant.id == tenant_id)
    )

    return result.scalar_one_or_none()


async def get_tenant_by_slug(
    db: AsyncSession,
    slug: str,
) -> Tenant | None:
    result = await db.execute(
        select(Tenant).where(Tenant.slug == slug)
    )

    return result.scalar_one_or_none()
