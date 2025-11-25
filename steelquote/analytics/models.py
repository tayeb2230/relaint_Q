"""Analytics models."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from steelquote.common.models import AuditModel
from steelquote.rfq.models import Project


class WinLossRecord(AuditModel):
    project = models.OneToOneField(Project, related_name="winloss_record", on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=[("won", _("Won")), ("lost", _("Lost"))])
    reason = models.TextField(blank=True)
    margin_pct = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)

    class Meta:
        verbose_name = _("Win/Loss Record")
        verbose_name_plural = _("Win/Loss Records")
