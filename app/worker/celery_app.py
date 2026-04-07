"""
Celery Application Configuration
Setup for async task queue and result backend.
"""
from celery import Celery
from app.config import settings

# Create Celery app
celery_app = Celery(
    "claim_processing",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

# Configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # Hard time limit: 30 minutes
    task_soft_time_limit=25 * 60,  # Soft time limit: 25 minutes
    worker_prefetch_multiplier=1,  # Process one task at a time
    result_expires=3600,  # Results expire after 1 hour
)

celery_app.autodiscover_tasks(['app.worker'])
