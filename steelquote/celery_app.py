"""Celery application configuration."""
from __future__ import annotations

import os

from celery import Celery

# Set default Django settings module
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "steelquote.settings")

app = Celery("steelquote")

# Load config from Django settings
app.config_from_object("django.conf:settings", namespace="CELERY")

# Auto-discover tasks from all installed apps
app.autodiscover_tasks()


@app.task(bind=True, ignore_result=True)
def debug_task(self) -> str:
    """Debug task to verify Celery is working."""
    return f"Request: {self.request!r}"


