"""Pricing tasks."""
from __future__ import annotations

from celery import shared_task


@shared_task
def refresh_market_indices() -> str:
    return "market-index-refresh-pending"
