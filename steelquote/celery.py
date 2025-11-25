"""Celery application instance for SteelQuote."""
from __future__ import annotations

import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "steelquote.settings")

app = Celery("steelquote")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()


@app.task(bind=True)
def debug_task(self, *args, **kwargs):  # type: ignore[no-untyped-def]
    """Celery debug helper."""
    print(f"Request: {self.request!r}")
