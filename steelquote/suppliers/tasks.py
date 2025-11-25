"""Supplier tasks."""
from __future__ import annotations

from celery import shared_task


@shared_task
def request_price_refresh(supplier_id: int) -> str:
    return f"supplier-{supplier_id}-refresh-requested"
