import hashlib
import hmac
import json
from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from prguard.api.main import app
from prguard.core.config import get_settings
from prguard.workers.celery_app import celery_app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def mock_celery(monkeypatch):
    send_task = Mock()

    monkeypatch.setattr(
        celery_app,
        "send_task",
        send_task,
    )

    return send_task


def create_webhook_payload(action="opened"):
    return {
        "action": action,
        "number": 42,
        "repository": {
            "name": "PRGuard",
            "full_name": "MWaseem2212/PRGuard",
            "owner": {
                "login": "MWaseem2212",
                "id": 12345,
            },
        },
        "pull_request": {
            "title": "Test PRGuard integration",
            "body": "Testing webhook integration.",
            "state": "open",
            "draft": False,
            "html_url": ("https://github.com/MWaseem2212/PRGuard/pull/42"),
            "head": {
                "ref": "feature/integration-test",
                "sha": "a" * 40,
            },
            "base": {
                "ref": "main",
                "sha": "b" * 40,
            },
        },
        "sender": {
            "login": "MWaseem2212",
            "id": 12345,
        },
    }


def send_webhook(
    client,
    payload,
    delivery_id,
    event="pull_request",
    signature_override=None,
):
    body = json.dumps(
        payload,
        separators=(",", ":"),
    ).encode("utf-8")

    secret = get_settings().github_webhook_secret.get_secret_value()

    signature = hmac.new(
        secret.encode("utf-8"),
        body,
        hashlib.sha256,
    ).hexdigest()

    if signature_override is not None:
        signature = signature_override

    return client.post(
        "/webhooks/github",
        content=body,
        headers={
            "X-GitHub-Event": event,
            "X-GitHub-Delivery": delivery_id,
            "X-Hub-Signature-256": f"sha256={signature}",
            "Content-Type": "application/json",
        },
    )


def test_valid_webhook_is_accepted_and_dispatched(
    client,
    mock_celery,
):
    delivery_id = f"test-{uuid4().hex}"

    response = send_webhook(
        client,
        create_webhook_payload(),
        delivery_id,
    )

    assert response.status_code == 202
    assert response.json()["status"] == "accepted"
    assert response.json()["delivery_id"] == delivery_id

    mock_celery.assert_called_once()

    args, kwargs = mock_celery.call_args

    assert args[0] == ("prguard.workers.tasks.process_pull_request")
    assert kwargs["task_id"] == (f"github-webhook-{delivery_id}")
    assert kwargs["queue"] == "pr_reviews"


def test_duplicate_delivery_is_ignored(
    client,
    mock_celery,
):
    delivery_id = f"test-{uuid4().hex}"
    payload = create_webhook_payload()

    first_response = send_webhook(
        client,
        payload,
        delivery_id,
    )

    second_response = send_webhook(
        client,
        payload,
        delivery_id,
    )

    assert first_response.status_code == 202
    assert first_response.json()["status"] == "accepted"

    assert second_response.status_code == 202
    assert second_response.json()["status"] == "ignored"

    assert second_response.json()["reason"] == ("Duplicate webhook delivery.")

    mock_celery.assert_called_once()


def test_unsupported_event_is_ignored(
    client,
    mock_celery,
):
    response = send_webhook(
        client,
        create_webhook_payload(),
        f"test-{uuid4().hex}",
        event="push",
    )

    assert response.status_code == 202
    assert response.json()["status"] == "ignored"

    mock_celery.assert_not_called()


def test_unsupported_action_is_ignored(
    client,
    mock_celery,
):
    response = send_webhook(
        client,
        create_webhook_payload(action="closed"),
        f"test-{uuid4().hex}",
    )

    assert response.status_code == 202
    assert response.json()["status"] == "ignored"

    mock_celery.assert_not_called()


def test_invalid_signature_is_rejected(
    client,
    mock_celery,
):
    response = send_webhook(
        client,
        create_webhook_payload(),
        f"test-{uuid4().hex}",
        signature_override="invalid",
    )

    assert response.status_code == 401

    mock_celery.assert_not_called()


def test_invalid_payload_is_rejected(
    client,
    mock_celery,
):
    payload = {
        "action": "opened",
        "number": -1,
    }

    response = send_webhook(
        client,
        payload,
        f"test-{uuid4().hex}",
    )

    assert response.status_code == 400

    mock_celery.assert_not_called()


def test_dispatch_failure_releases_idempotency_key(
    client,
    mock_celery,
):
    delivery_id = f"test-{uuid4().hex}"

    mock_celery.side_effect = RuntimeError("Simulated Celery broker failure.")

    response = send_webhook(
        client,
        create_webhook_payload(),
        delivery_id,
    )

    assert response.status_code == 503

    assert response.json()["detail"] == ("Unable to enqueue pull request review task.")

    # Simulate recovery of the Celery broker.
    mock_celery.side_effect = None

    # GitHub retries the same delivery.
    retry_response = send_webhook(
        client,
        create_webhook_payload(),
        delivery_id,
    )

    assert retry_response.status_code == 202
    assert retry_response.json()["status"] == "accepted"

    # First dispatch failed, retry dispatch succeeded.
    assert mock_celery.call_count == 2
