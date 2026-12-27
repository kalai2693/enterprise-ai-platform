
import hashlib
import hmac
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.connectors.webhooks.security import verify_webhook_signature
from src.celery_app import celery_app
from src.tasks.webhook_tasks import process_webhook_event


def test_webhook_signature_accepts_valid_signature():
    payload = b'{"event_id":"EVT001","event_type":"customer.updated"}'
    secret = "test-webhook-secret"

    signature = hmac.new(
        secret.encode("utf-8"),
        payload,
        hashlib.sha256,
    ).hexdigest()

    assert verify_webhook_signature(
        payload=payload,
        signature=signature,
        secret=secret,
    ) is True


def test_webhook_signature_accepts_sha256_prefix():
    payload = b'{"event_id":"EVT001"}'
    secret = "test-webhook-secret"

    signature = hmac.new(
        secret.encode("utf-8"),
        payload,
        hashlib.sha256,
    ).hexdigest()

    assert verify_webhook_signature(
        payload=payload,
        signature=f"sha256={signature}",
        secret=secret,
    ) is True


def test_webhook_signature_rejects_invalid_signature():
    assert verify_webhook_signature(
        payload=b'{"event_id":"EVT001"}',
        signature="invalid-signature",
        secret="test-webhook-secret",
    ) is False


def test_webhook_signature_rejects_missing_signature():
    assert verify_webhook_signature(
        payload=b'{"event_id":"EVT001"}',
        signature="",
        secret="test-webhook-secret",
    ) is False


def test_webhook_signature_rejects_modified_payload():
    original_payload = b'{"event_id":"EVT001"}'
    modified_payload = b'{"event_id":"EVT002"}'
    secret = "test-webhook-secret"

    signature = hmac.new(
        secret.encode("utf-8"),
        original_payload,
        hashlib.sha256,
    ).hexdigest()

    assert verify_webhook_signature(
        payload=modified_payload,
        signature=signature,
        secret=secret,
    ) is False


def test_webhook_task_is_registered():
    assert (
        "src.tasks.webhook_tasks.process_webhook_event"
        in celery_app.tasks
    )


def test_webhook_task_has_retry_configuration():
    assert process_webhook_event.max_retries == 3
    assert process_webhook_event.autoretry_for == (Exception,)


def test_webhook_task_is_bound():
    assert process_webhook_event.__class__.__bound__ is True


def test_webhook_task_has_retry_backoff():
    assert process_webhook_event.retry_backoff is True
    assert process_webhook_event.retry_backoff_max == 600
    assert process_webhook_event.retry_jitter is True


def test_webhook_task_retries_after_processing_failure():
    mock_event = MagicMock()
    mock_event.id = 999
    mock_event.event_type = "customer.updated"
    mock_event.status = "received"

    mock_result = MagicMock()
    mock_result.scalar_one_or_none.side_effect = [
        mock_event,
        mock_event,
    ]

    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    mock_db.rollback = AsyncMock()

    mock_session = MagicMock()
    mock_session.__aenter__ = AsyncMock(return_value=mock_db)
    mock_session.__aexit__ = AsyncMock(return_value=None)

    process_webhook_event.push_request(retries=0)

    try:
        with patch(
            "src.tasks.webhook_tasks.AsyncSessionLocal",
            return_value=mock_session,
        ):
            with patch(
                "src.tasks.webhook_tasks.logger.info",
                side_effect=Exception(
                    "Simulated processing failure"
                ),
            ):
                with pytest.raises(
                    Exception,
                    match="Simulated processing failure",
                ):
                    process_webhook_event.run(999)

        assert mock_event.status == "retrying"
        mock_db.rollback.assert_awaited_once()

    finally:
        process_webhook_event.pop_request()
