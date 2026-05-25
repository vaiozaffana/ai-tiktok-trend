from celery import Celery
from app.core.settings import settings

celery_app = Celery(
    "tiktok_trend_worker",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.tasks.trend_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    result_expires=3600,  # results expire in 1 hour
)
