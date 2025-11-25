"""Celery tasks for accounts domain."""
from __future__ import annotations

from celery import shared_task


@shared_task
def sync_sso_directory() -> str:
    """Placeholder for future SSO directory sync."""
    # Real implementation would pull from the SSO provider and reconcile users/roles.
    return "sso-sync-not-implemented"
