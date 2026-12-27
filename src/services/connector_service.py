from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.connector import Connector
from src.schemas.connector import ConnectorCreate


async def create_connector(
    db: AsyncSession,
    tenant_id: int,
    user_id: int,
    connector_data: ConnectorCreate,
) -> Connector:

    result = await db.execute(
        select(Connector).where(
            Connector.tenant_id == tenant_id,
            Connector.provider == connector_data.provider,
            Connector.name == connector_data.name,
        )
    )

    existing_connector = result.scalar_one_or_none()

    if existing_connector:
        raise ValueError("Connector already exists")

    connector = Connector(
        tenant_id=tenant_id,
        created_by=user_id,
        provider=connector_data.provider,
        name=connector_data.name,
        config=connector_data.config,
        status="inactive",
    )

    db.add(connector)
    await db.commit()
    await db.refresh(connector)

    return connector


async def get_connectors(
    db: AsyncSession,
    tenant_id: int,
):
    result = await db.execute(
        select(Connector)
        .where(Connector.tenant_id == tenant_id)
        .order_by(Connector.created_at.desc())
    )

    return result.scalars().all()


async def get_connector_by_id(
    db: AsyncSession,
    tenant_id: int,
    connector_id: int,
):
    result = await db.execute(
        select(Connector).where(
            Connector.id == connector_id,
            Connector.tenant_id == tenant_id,
        )
    )

    return result.scalar_one_or_none()
