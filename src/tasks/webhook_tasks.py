
import asyncio
import logging

from sqlalchemy import select

from src.celery_app import celery_app
from src.database.connection import AsyncSessionLocal
from src.models.webhook_event import WebhookEvent

logger = logging.getLogger(__name__)


@celery_app.task(
    bind=True,
    name="src.tasks.webhook_tasks.process_webhook_event",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=600,
    retry_jitter=True,
    max_retries=3,
)
def process_webhook_event(self, event_id: int):

    async def run_processing():
        async with AsyncSessionLocal() as db:

            result = await db.execute(
                select(WebhookEvent).where(
                    WebhookEvent.id == event_id
                )
            )

            event = result.scalar_one_or_none()

            if event is None:
                raise ValueError(
                    f"Webhook event {event_id} not found"
                )

            if event.status == "processed":
                return {
                    "status": "already_processed",
                    "event_id": event.id,
                }

            try:
                event.status = "processing"
                await db.commit()

                logger.info(
                    "Processing webhook event: id=%s type=%s",
                    event.id,
                    event.event_type,
                )

                # Business-specific event handling
                # will be added separately.

                event.status = "processed"
                await db.commit()

                logger.info(
                    "Webhook event processed: id=%s",
                    event.id,
                )

                return {
                    "status": "processed",
                    "event_id": event.id,
                    "event_type": event.event_type,
                }

            except Exception:
                await db.rollback()

                event_result = await db.execute(
                    select(WebhookEvent).where(
                        WebhookEvent.id == event_id
                    )
                )

                failed_event = event_result.scalar_one_or_none()

                if failed_event is not None:
                    if self.request.retries >= self.max_retries:
                        failed_event.status = "failed"
                    else:
                        failed_event.status = "retrying"

                    await db.commit()

                logger.exception(
                    "Webhook processing failed: id=%s attempt=%s",
                    event_id,
                    self.request.retries + 1,
                )

                raise

    return asyncio.run(run_processing())
