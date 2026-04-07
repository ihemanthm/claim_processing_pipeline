"""Celery worker package"""
from app.worker.celery_app import celery_app
from app.worker import tasks  # Ensure tasks are imported and registered

__all__ = ['celery_app', 'tasks']
