from __future__ import annotations

from decimal import Decimal

import pytest

from steelquote.accounts.models import Role, User
from steelquote.clients.models import Client
from steelquote.estimation.models import Estimate, EstimateItem, RateSchedule
from steelquote.quotations.models import Quote, TermsTemplate
from steelquote.quotations.services import generate_quote_revision
from steelquote.rfq.models import Project


@pytest.mark.django_db
def test_generate_quote_revision_creates_pdf(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    client = Client.objects.create(name="Test Client", code="TC-1", sector="contractor")
    project = Project.objects.create(code="PX-1", name="Hangar", client=client, sector="warehouse", status="estimating", currency="AED")
    rate = RateSchedule.objects.create(labor_shop_rate=45, labor_site_rate=55, crane_class_rate_per_hour=350, truck_rate_per_km=6.5)
    estimate = Estimate.objects.create(project=project, tonnage=Decimal("10"), margin_pct=Decimal("10"))
    EstimateItem.objects.create(
        estimate=estimate,
        category="material",
        description="Steel",
        quantity=Decimal("1000"),
        unit="kg",
        unit_cost=Decimal("3.5"),
        total_cost=Decimal("3500"),
    )
    template = TermsTemplate.objects.create(name="Standard", language="en", body_html="<p>Terms</p>")
    quote = Quote.objects.create(estimate=estimate, language="en", margin_pct=Decimal("10"), terms_template=template)

    revision = generate_quote_revision(quote)

    assert revision.pdf_file.name.endswith(".pdf")
    assert revision.pdf_file.storage.exists(revision.pdf_file.name)
