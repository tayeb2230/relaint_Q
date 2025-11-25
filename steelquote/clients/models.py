"""Clients domain models."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from steelquote.common.models import AuditModel


class Client(AuditModel):
    class Sector(models.TextChoices):
        GOVERNMENT = "government", _("Government")
        CONTRACTOR = "contractor", _("Contractor")
        DEVELOPER = "developer", _("Developer")
        CONSULTANT = "consultant", _("Consultant")

    name = models.CharField(max_length=255, unique=True)
    code = models.CharField(max_length=50, unique=True)
    sector = models.CharField(max_length=32, choices=Sector.choices)
    website = models.URLField(blank=True)
    vat_number = models.CharField(max_length=64, blank=True)
    billing_address = models.TextField(blank=True)
    shipping_address = models.TextField(blank=True)
    payment_terms = models.CharField(max_length=255, default="30 days")

    class Meta:
        ordering = ("name",)
        verbose_name = _("Client")
        verbose_name_plural = _("Clients")

    def __str__(self) -> str:
        return self.name


class Contact(AuditModel):
    client = models.ForeignKey(Client, related_name="contacts", on_delete=models.CASCADE)
    first_name = models.CharField(max_length=120)
    last_name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=32, blank=True)
    role = models.CharField(max_length=120, blank=True)
    is_primary = models.BooleanField(default=False)

    class Meta:
        ordering = ("client", "first_name", "last_name")
        unique_together = ("client", "email")
        verbose_name = _("Contact")
        verbose_name_plural = _("Contacts")

    def __str__(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()
