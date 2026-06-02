"""Celery application + beat schedule.

The platform does NOT auto-apply. Beat only runs *discovery + scoring*, then
notifies via Telegram for jobs above the threshold. Applying is user-initiated.
"""
from __future__ import annotations

from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "p_app",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_acks_late=True,
    worker_max_tasks_per_child=20,
)

# Run discovery every N hours (default 2) for every active user.
celery_app.conf.beat_schedule = {
    "discover-jobs-every-2h": {
        "task": "app.workers.tasks.discover_all_users",
        "schedule": crontab(minute=0, hour=f"*/{settings.DISCOVERY_INTERVAL_HOURS}"),
    },
    "weekly-insights": {
        "task": "app.workers.tasks.generate_weekly_insights",
        # Monday 08:00 IST
        "schedule": crontab(minute=0, hour=8, day_of_week=1),
    },
}
