"""Estimation-related Celery tasks."""
from __future__ import annotations

import datetime
import logging

from celery import shared_task
from django.utils import timezone

from .models import UnitCost

logger = logging.getLogger(__name__)


@shared_task
def alert_expiring_unit_costs() -> int:
    today = timezone.now().date()
    expiring = UnitCost.objects.filter(validity_to__lte=today + datetime.timedelta(days=14))
    count = expiring.count()
    if count:
        logger.warning("%s unit costs expiring soon", count)
    return count


@shared_task
def refresh_similarity_index() -> str:
    # Placeholder for future ML-based similarity updates.
    return "similarity-refresh-pending"
