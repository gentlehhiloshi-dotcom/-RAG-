"""Celery 异步任务包。"""

from tasks.celery_app import celery_app

__all__ = ["celery_app"]
