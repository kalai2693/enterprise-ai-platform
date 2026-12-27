
import hashlib
import json
import logging
import os

from fastapi import APIRouter, Request, HTTPException, Header
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from src.connectors.webhooks.security import verify_webhook_signature
from src.database.connection import AsyncSessionLocal
from src.models.webhook_event import WebhookEvent
from src.tasks.webhook_tasks import process_webhook_event

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/webhooks/events")
async def receive_webhook(
    request: Request,
    x_webhook_signature: str = Header(default=""),
):
    payload = await request.body()

    secret = os.getenv("WEBHOOK_SECRET", "")

    if not secret:
        raise HTTPException(
            status_code=500,
            detail="Webhook secret is not configured on the server",
        )

    valid = verify_webhook_signature(
        payload=payload,
        signature=x_webhook_signature,
        secret=secret,
    )

    if not valid:
        raise HTTPException(
            status_code=401,
            detail="Invalid webhook signature",
        )

    try:
        event_data = json.loads(payload)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid JSON payload",
        )

    if not isinstance(event_data, dict):
        raise HTTPException(
            status_code=400,
            detail="JSON payload must be an object",
        )

    event_id = event_data.get("event_id")
    event_type = event_data.get("event_type")

    if not isinstance(event_id, str) or not event_id.strip():
        raise HTTPException(
            status_code=400,
            detail="Valid event_id is required",
        )

    if not isinstance(event_type, str) or not event_type.strip():
        raise HTTPException(
            status_code=400,
            detail="Valid event_type is required",
        )

    payload_hash = hashlib.sha256(payload).hexdigest()

    async with AsyncSessionLocal() as db:
        try:
            statement = (
                insert(WebhookEvent)
                .values(
                    event_id=event_id,
                    event_type=event_type,
                    payload=payload.decode("utf-8"),
                    payload_hash=payload_hash,
                    status="received",
                )
                .on_conflict_do_nothing(
                    index_elements=["event_id"]
                )
                .returning(WebhookEvent.id)
            )

            result = await db.execute(statement)
            inserted_id = result.scalar_one_or_none()

            if inserted_id is None:
                existing_result = await db.execute(
                    select(WebhookEvent).where(
                        WebhookEvent.event_id == event_id
                    )
                )
                existing_event = existing_result.scalar_one_or_none()

                await db.commit()

                if existing_event is not None:
                    if existing_event.status == "received":
                        process_webhook_event.delay(
                            existing_event.id
                        )

                logger.info(
                    "Duplicate webhook received: event_id=%s",
                    event_id,
                )

                return {
                    "status": "duplicate",
                    "event_id": event_id,
                    "message": "Event was already received",
                }

            await db.commit()

        except Exception:
            await db.rollback()
            logger.exception(
                "Failed to store webhook event: %s",
                event_id,
            )
            raise HTTPException(
                status_code=500,
                detail="Failed to store webhook event",
            )

    try:
        process_webhook_event.delay(inserted_id)
    except Exception:
        logger.exception(
            "Webhook stored but task could not be queued: event_id=%s",
            event_id,
        )
        raise HTTPException(
            status_code=503,
            detail="Webhook stored but background processing could not be queued",
        )

    logger.info(
        "Webhook stored and queued: event_id=%s payload_hash=%s",
        event_id,
        payload_hash,
    )

    return {
        "status": "accepted",
        "event_id": event_id,
        "payload_hash": payload_hash,
        "message": "Webhook queued for background processing",
    }
