"""Celery tasks for client enrichment."""
from __future__ import annotations

from celery import shared_task


@shared_task
def enrich_client_profile(client_id: int) -> str:
    """Placeholder for CRM enrichment logic."""
    return f"client-{client_id}-enrichment-pending"
