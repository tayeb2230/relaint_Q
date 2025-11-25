"""Quotation domain models."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from steelquote.common.models import AuditModel
from steelquote.estimation.models import Estimate


class Quote(AuditModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        SENT = "sent", _("Sent")
        APPROVED = "approved", _("Approved")
        DECLINED = "declined", _("Declined")

    class Language(models.TextChoices):
        EN = "en", _("English")
        AR = "ar", _("Arabic")

    estimate = models.OneToOneField(Estimate, related_name="quote", on_delete=models.CASCADE)
    language = models.CharField(max_length=2, choices=Language.choices, default=Language.EN)
    margin_pct = models.DecimalField(max_digits=5, decimal_places=2)
    validity_days = models.PositiveIntegerField(default=30)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    last_sent_at = models.DateTimeField(null=True, blank=True)
    prepared_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="prepared_quotes",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="approved_quotes",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    terms_template = models.ForeignKey(
        "quotations.TermsTemplate",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="quotes",
    )

    class Meta:
        verbose_name = _("Quote")
        verbose_name_plural = _("Quotes")

    def __str__(self) -> str:
        return f"Quote for {self.estimate.project.code}"


class QuoteRevision(AuditModel):
    quote = models.ForeignKey(Quote, related_name="revisions", on_delete=models.CASCADE)
    pdf_file = models.FileField(upload_to="quotes/revisions")
    sent_at = models.DateTimeField(null=True, blank=True)
    recipient_emails = models.JSONField(default=list, blank=True)
    change_log = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = _("Quote Revision")
        verbose_name_plural = _("Quote Revisions")


class TermsTemplate(AuditModel):
    class Language(models.TextChoices):
        EN = "en", _("English")
        AR = "ar", _("Arabic")

    name = models.CharField(max_length=255)
    language = models.CharField(max_length=2, choices=Language.choices)
    body_html = models.TextField()

    class Meta:
        unique_together = ("name", "language")
        verbose_name = _("Terms Template")
        verbose_name_plural = _("Terms Templates")

    def __str__(self) -> str:
        return f"{self.name} ({self.language})"
