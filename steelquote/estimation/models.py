"""Estimation domain models."""
from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from steelquote.common.models import AuditModel
from steelquote.rfq.models import Project


class Estimate(AuditModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        UNDER_REVIEW = "under_review", _("Under Review")
        APPROVED = "approved", _("Approved")
        SENT = "sent", _("Sent")

    project = models.ForeignKey(Project, related_name="estimates", on_delete=models.CASCADE)
    version = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.DRAFT)
    prepared_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="prepared_estimates",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="approved_estimates",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    tonnage = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    direct_cost = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    contingency = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    overheads = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    margin_pct = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0"))
    sell_price = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    vat_5pct = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    grand_total = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ("-created_at",)
        unique_together = ("project", "version")
        verbose_name = _("Estimate")
        verbose_name_plural = _("Estimates")

    def __str__(self) -> str:
        return f"Estimate {self.project.code} v{self.version}"


class EstimateItem(AuditModel):
    class Category(models.TextChoices):
        MATERIAL = "material", _("Material")
        FABRICATION = "fabrication", _("Fabrication")
        CONNECTIONS = "connections", _("Connections")
        SURFACE_TREATMENT = "surface_treatment", _("Surface Treatment")
        ERECTION = "erection", _("Erection")
        LOGISTICS = "logistics", _("Logistics")
        OVERHEAD = "overhead", _("Overhead")
        CONTINGENCY = "contingency", _("Contingency")
        MARGIN = "margin", _("Margin")

    estimate = models.ForeignKey(Estimate, related_name="items", on_delete=models.CASCADE)
    category = models.CharField(max_length=32, choices=Category.choices)
    description = models.CharField(max_length=255, blank=True)
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    unit = models.CharField(max_length=32)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2)
    total_cost = models.DecimalField(max_digits=15, decimal_places=2)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        verbose_name = _("Estimate Item")
        verbose_name_plural = _("Estimate Items")
        indexes = [models.Index(fields=["estimate", "category"])]


class UnitCost(AuditModel):
    description = models.CharField(max_length=255)
    supplier = models.ForeignKey(
        "suppliers.Supplier",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="unit_costs",
    )
    price = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=8, default="AED")
    validity_from = models.DateField()
    validity_to = models.DateField()

    class Meta:
        verbose_name = _("Unit Cost")
        verbose_name_plural = _("Unit Costs")
        ordering = ("description",)
        indexes = [models.Index(fields=["validity_to"])]

    def __str__(self) -> str:
        return f"{self.description} ({self.currency} {self.price})"


class RateSchedule(AuditModel):
    """Rate card for labor and equipment."""

    labor_shop_rate = models.DecimalField(max_digits=10, decimal_places=2)
    labor_site_rate = models.DecimalField(max_digits=10, decimal_places=2)
    crane_class_rate_per_hour = models.DecimalField(max_digits=10, decimal_places=2)
    truck_rate_per_km = models.DecimalField(max_digits=10, decimal_places=2)
    updated_at_external = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = _("Rate Schedule")
        verbose_name_plural = _("Rate Schedules")


class Rule(AuditModel):
    """Key-value rules for estimation multipliers."""

    key = models.CharField(max_length=255)
    value = models.JSONField()
    effective_date = models.DateField()
    notes = models.TextField(blank=True)

    class Meta:
        unique_together = ("key", "effective_date")
        verbose_name = _("Rule")
        verbose_name_plural = _("Rules")

    def __str__(self) -> str:
        return f"{self.key} @ {self.effective_date}"


class Risk(AuditModel):
    description = models.CharField(max_length=255)
    likelihood = models.DecimalField(max_digits=5, decimal_places=2)
    impact = models.DecimalField(max_digits=5, decimal_places=2)
    contingency_pct = models.DecimalField(max_digits=5, decimal_places=2)

    class Meta:
        verbose_name = _("Risk")
        verbose_name_plural = _("Risks")


class SimilarJob(AuditModel):
    summary = models.CharField(max_length=255)
    sector = models.CharField(max_length=50)
    tonnage = models.DecimalField(max_digits=10, decimal_places=2)
    finishes = models.CharField(max_length=255, blank=True)
    shop_hours = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    site_hours = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    final_cost = models.DecimalField(max_digits=15, decimal_places=2)
    embedding = models.JSONField(default=list, blank=True)

    class Meta:
        verbose_name = _("Similar Job")
        verbose_name_plural = _("Similar Jobs")
