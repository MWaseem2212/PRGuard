from celery import Celery

from prguard.core.config import get_settings

settings = get_settings()


celery_app = Celery(
    "prguard",
    broker=settings.redis_url,
)


celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_ignore_result=True,
    task_default_queue="pr_reviews",
    task_publish_retry=True,
    broker_connection_timeout=5,
)
