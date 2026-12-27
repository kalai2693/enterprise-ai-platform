
from datetime import datetime, timezone

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.connectors.providers.factory import get_connector_provider
from src.core.config import settings
from src.models.connector_record import ConnectorRecord
from src.services.connector_service import get_connector_by_id


async def sync_connector(
    db: AsyncSession,
    tenant_id: int,
    connector_id: int,
):
    connector = await get_connector_by_id(
        db=db,
        tenant_id=tenant_id,
        connector_id=connector_id,
    )

    if connector is None:
        raise ValueError("Connector not found")

    provider = None

    try:
        provider = get_connector_provider(connector)

        is_connected = await provider.test_connection()

        if not is_connected:
            raise ValueError("Connector connection test failed")

        records = await provider.fetch_records()

        records_saved = 0

        for record in records:
            external_id = record.get("external_id")

            if not external_id:
                raise ValueError("External record ID is missing")

            statement = insert(ConnectorRecord).values(
                tenant_id=tenant_id,
                connector_id=connector_id,
                external_id=str(external_id),
                payload=record,
            )

            statement = statement.on_conflict_do_update(
                index_elements=[
                    ConnectorRecord.tenant_id,
                    ConnectorRecord.connector_id,
                    ConnectorRecord.external_id,
                ],
                set_={
                    "payload": statement.excluded.payload,
                    "updated_at": func.now(),
                },
            )

            await db.execute(statement)
            records_saved += 1

        connector.status = "active"
        connector.last_sync_at = datetime.now(timezone.utc)

        await db.commit()
        await db.refresh(connector)

        return {
            "connector_id": connector.id,
            "provider": connector.provider,
            "status": connector.status,
            "records_fetched": len(records),
            "records_saved": records_saved,
            "last_sync_at": connector.last_sync_at,
            "mode": settings.CONNECTOR_SYNC_MODE.lower(),
        }

    except Exception:
        await db.rollback()
        raise

    finally:
        if provider is not None:
            close_method = getattr(provider, "close", None)

            if close_method is not None:
                await close_method()
