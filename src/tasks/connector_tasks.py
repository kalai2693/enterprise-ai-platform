
import asyncio

from src.celery_app import celery_app
from src.database.connection import AsyncSessionLocal
from src.services.connector_sync_service import sync_connector


@celery_app.task(
    name="src.tasks.connector_tasks.sync_connector_task",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=600,
    retry_jitter=True,
    max_retries=3,
)
def sync_connector_task(
    tenant_id: int,
    connector_id: int,
):
    async def run_sync():
        async with AsyncSessionLocal() as db:
            return await sync_connector(
                db=db,
                tenant_id=tenant_id,
                connector_id=connector_id,
            )

    return asyncio.run(run_sync())
