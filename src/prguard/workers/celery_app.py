from celery import Celery

from prguard.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "prguard",
    broker=settings.redis_url,
    include=["prguard.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_ignore_result=True,
    task_default_queue="pr_reviews",
    task_routes={
        "prguard.workers.tasks.process_pull_request": {
            "queue": "pr_reviews",
        },
    },
    task_publish_retry=True,
    broker_connection_timeout=5,
    broker_connection_retry_on_startup=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_track_started=True,
    worker_prefetch_multiplier=1,
    task_soft_time_limit=840,
    task_time_limit=900,
)
