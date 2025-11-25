"""Quotation service helpers."""
from __future__ import annotations

from datetime import timedelta

from django.conf import settings
from django.core.files.base import ContentFile
from django.template.loader import render_to_string
from django.utils import timezone

from .models import Quote, QuoteRevision

try:
    from weasyprint import HTML  # type: ignore
except Exception:  # pragma: no cover
    HTML = None


def generate_quote_revision(quote: Quote, user=None) -> QuoteRevision:
    template_name = "quotations/base_ar.html" if quote.language == Quote.Language.AR else "quotations/base_en.html"
    context = {
        "quote": quote,
        "estimate": quote.estimate,
        "project": quote.estimate.project,
        "items": quote.estimate.items.all(),
        "company": settings.QUOTE_TEMPLATE_CONTEXT,
        "valid_until": timezone.now().date() + timedelta(days=quote.validity_days),
    }
    html = render_to_string(template_name, context)
    if HTML is None:
        pdf_bytes = html.encode("utf-8")
    else:
        pdf_bytes = HTML(string=html).write_pdf()
    filename = f"quote-{quote.pk}-{timezone.now().strftime('%Y%m%d%H%M%S')}.pdf"
    content = ContentFile(pdf_bytes, name=filename)
    revision = QuoteRevision.objects.create(
        quote=quote,
        pdf_file=content,
        change_log={"generated_by": getattr(user, "id", None)},
    )
    return revision
