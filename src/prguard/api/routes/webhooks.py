import logging
from functools import partial

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import ValidationError
from redis.exceptions import RedisError
from starlette.concurrency import run_in_threadpool

from prguard.core.config import get_settings
from prguard.core.security import verify_github_signature
from prguard.core.webhook_events import (
    SUPPORTED_GITHUB_EVENTS,
    SUPPORTED_PULL_REQUEST_ACTIONS,
)
from prguard.schemas.webhooks import GitHubPullRequestWebhook
from prguard.workers.celery_app import celery_app

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/webhooks",
    tags=["Webhooks"],
)


@router.post(
    "/github",
    status_code=status.HTTP_202_ACCEPTED,
)
async def receive_github_webhook(request: Request):
    payload = await request.body()

    settings = get_settings()
    webhook_secret = settings.github_webhook_secret

    if webhook_secret is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GitHub webhook secret is not configured.",
        )

    signature = request.headers.get("X-Hub-Signature-256")

    is_valid = verify_github_signature(
        payload=payload,
        signature_header=signature,
        secret=webhook_secret.get_secret_value(),
    )

    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid GitHub webhook signature.",
        )

    event_type = request.headers.get("X-GitHub-Event")

    if not event_type:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing GitHub event header.",
        )

    if event_type not in SUPPORTED_GITHUB_EVENTS:
        return {
            "status": "ignored",
            "reason": "Unsupported GitHub event.",
            "event": event_type,
        }

    try:
        webhook_data = GitHubPullRequestWebhook.model_validate_json(payload)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid GitHub pull request webhook payload.",
        ) from exc

    if webhook_data.action not in SUPPORTED_PULL_REQUEST_ACTIONS:
        return {
            "status": "ignored",
            "reason": "Unsupported pull request action.",
            "event": event_type,
            "action": webhook_data.action,
            "repository": webhook_data.repository.full_name,
            "pull_request_number": webhook_data.number,
        }

    delivery_id = request.headers.get("X-GitHub-Delivery")

    if not delivery_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing GitHub delivery ID.",
        )

    redis_client = request.app.state.redis

    idempotency_key = f"prguard:webhook:delivery:{delivery_id}"

    try:
        is_new_delivery = await redis_client.set(
            idempotency_key,
            "processing",
            nx=True,
            ex=604800,
        )
    except RedisError as exc:
        logger.exception(
            "Redis deduplication failed. Delivery ID: %s",
            delivery_id,
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Webhook deduplication service is unavailable.",
        ) from exc

    if not is_new_delivery:
        return {
            "status": "ignored",
            "reason": "Duplicate webhook delivery.",
            "delivery_id": delivery_id,
        }

    task_id = f"github-webhook-{delivery_id}"

    task_payload = {
        "delivery_id": delivery_id,
        "repository": webhook_data.repository.full_name,
        "pull_request_number": webhook_data.number,
        "pull_request_title": webhook_data.pull_request.title,
        "pull_request_url": webhook_data.pull_request.html_url,
        "action": webhook_data.action,
        "sender": webhook_data.sender.login,
        "head_sha": webhook_data.pull_request.head.sha,
        "base_sha": webhook_data.pull_request.base.sha,
    }

    try:
        await run_in_threadpool(
            partial(
                celery_app.send_task,
                "prguard.workers.tasks.process_pull_request",
                kwargs=task_payload,
                task_id=task_id,
                queue="pr_reviews",
            )
        )

    except Exception as exc:
        logger.exception(
            "Failed to dispatch pull request task. Delivery ID: %s",
            delivery_id,
        )

        try:
            await redis_client.delete(idempotency_key)
        except RedisError:
            logger.exception(
                "Failed to release idempotency key: %s",
                idempotency_key,
            )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to enqueue pull request review task.",
        ) from exc

    try:
        await redis_client.set(
            idempotency_key,
            "queued",
            xx=True,
            ex=604800,
        )
    except RedisError:
        logger.warning(
            "Task was queued but delivery state could not be updated: %s",
            delivery_id,
        )

    return {
        "status": "accepted",
        "message": "Pull request review task queued successfully.",
        "task_id": task_id,
        "event": event_type,
        "action": webhook_data.action,
        "delivery_id": delivery_id,
        "repository": webhook_data.repository.full_name,
        "pull_request_number": webhook_data.number,
    }
