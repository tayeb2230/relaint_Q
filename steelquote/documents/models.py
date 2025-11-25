"""RAG documents."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

try:
    from django_pgvector.fields import VectorField  # type: ignore
except Exception:  # pragma: no cover - fallback for non-pg backends
    class VectorField(models.JSONField):  # type: ignore
        def __init__(self, *args, **kwargs):
            kwargs.pop("dimensions", None)  # Remove dimensions arg not supported by JSONField
            kwargs.setdefault("default", list)
            super().__init__(*args, **kwargs)

from steelquote.common.models import AuditModel


class Document(AuditModel):
    title = models.CharField(max_length=255)
    content = models.TextField()
    embedding = VectorField(dimensions=768, null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        verbose_name = _("Document")
        verbose_name_plural = _("Documents")
        indexes = [
            models.Index(fields=["title"]),
        ]

    def __str__(self) -> str:
        return self.title
