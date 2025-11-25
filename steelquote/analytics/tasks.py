"""Analytics tasks."""
from __future__ import annotations

from celery import shared_task


@shared_task
def refresh_kpi_cache() -> str:
    return "kpi-cache-refresh-pending"
