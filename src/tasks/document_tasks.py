
import asyncio

from src.celery_app import celery_app

from src.mongodb.connection import (
    connect_to_mongodb,
    close_mongodb_connection,
)

from src.services.document_service import process_document


@celery_app.task(
    name="src.tasks.document_tasks.process_document",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=600,
    retry_jitter=True,
    max_retries=3,
)
def process_document_task(
    document_id: int,
    tenant_id: int,
):
    async def run_processing():
        await connect_to_mongodb()

        try:
            result = await process_document(
                document_id,
                tenant_id,
            )
            return result

        finally:
            await close_mongodb_connection()

    return asyncio.run(run_processing())
