"""Supplier domain models."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from steelquote.common.models import AuditModel


class Supplier(AuditModel):
    name = models.CharField(max_length=255)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=32, blank=True)

    class Meta:
        ordering = ("name",)
        verbose_name = _("Supplier")
        verbose_name_plural = _("Suppliers")

    def __str__(self) -> str:
        return self.name


class PriceUpdate(AuditModel):
    unit_cost = models.ForeignKey("estimation.UnitCost", related_name="price_updates", on_delete=models.CASCADE)
    new_price = models.DecimalField(max_digits=12, decimal_places=2)
    effective_from = models.DateField()
    source_document = models.ForeignKey(
        "quotations.QuoteRevision",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="price_updates",
    )

    class Meta:
        ordering = ("-effective_from",)
        verbose_name = _("Price Update")
        verbose_name_plural = _("Price Updates")

    def __str__(self) -> str:
        return f"{self.unit_cost} -> {self.new_price}"
