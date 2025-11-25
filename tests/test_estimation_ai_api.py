from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from typing import Any, Dict

import pytest
from django.urls import reverse
from rest_framework_simplejwt.tokens import AccessToken
from django.core.files.base import ContentFile

from steelquote.accounts.models import Role, User
from steelquote.accounts.permissions import ROLE_ESTIMATOR
from steelquote.clients.models import Client
from steelquote.rfq.models import BOQItem, Project, RFQ, RFQFile
from steelquote.estimation.models import Estimate


@pytest.fixture
def estimator_user(db) -> User:
    role, _ = Role.objects.get_or_create(code=ROLE_ESTIMATOR, defaults={"name": "Estimator"})
    user = User.objects.create_user(username="estimator", password="Estimator#123", email="estimator@example.com")
    user.roles.add(role)
    return user


@pytest.fixture
def auth_headers(estimator_user):
    token = AccessToken.for_user(estimator_user)
    return {"HTTP_AUTHORIZATION": f"Bearer {str(token)}"}


def _build_payload(**overrides: Any) -> Dict[str, Any]:
    payload = {
        "project_name": "Reliant Logistics Hub",
        "scope": "Fabricate and erect 600 t structural steel with mezzanine decking and roofing.",
        "area": 12500,
        "instructions": "Reference Q4 2025 Emirates steel rates.",
        "response_format": "text",
        "temperature": 0.3,
    }
    payload.update(overrides)
    return payload


@pytest.mark.django_db
def test_ai_generate_returns_text(client, auth_headers, monkeypatch):
    captured: Dict[str, Any] = {}

    def fake_generate(prompt: str, **kwargs: Any) -> str:
        captured["prompt"] = prompt
        captured["kwargs"] = kwargs
        return "AI report text"

    monkeypatch.setattr("steelquote.estimation.views.generate_estimate", fake_generate)

    url = reverse("estimate-ai-generate")
    response = client.post(url, data=json.dumps(_build_payload()), content_type="application/json", **auth_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["report"] == "AI report text"

    assert "Reliant Logistics Hub" in captured["prompt"]
    assert "Total area" in captured["prompt"]
    assert captured["kwargs"]["temperature"] == 0.3
    assert captured["kwargs"]["attachments"] == []
    assert captured["kwargs"]["response_format"] is None


@pytest.mark.django_db
def test_ai_generate_returns_json(client, auth_headers, monkeypatch):
    def fake_generate(prompt: str, **kwargs: Any) -> Dict[str, Any]:
        assert kwargs["response_format"] == "json"
        return {"total_cost": 1250000, "margin_pct": 12.5}

    monkeypatch.setattr("steelquote.estimation.views.generate_estimate", fake_generate)

    url = reverse("estimate-ai-generate")
    payload = _build_payload(response_format="json", temperature=0.1)
    response = client.post(url, data=json.dumps(payload), content_type="application/json", **auth_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["report"] == {"total_cost": 1250000, "margin_pct": 12.5}


@pytest.mark.django_db
def test_ai_generate_allows_session_auth(client, estimator_user, monkeypatch):
    monkeypatch.setattr(
        "steelquote.estimation.views.generate_estimate",
        lambda *args, **kwargs: "Session-auth report",
    )
    assert client.login(username="estimator", password="Estimator#123")

    url = reverse("estimate-ai-generate")
    response = client.post(url, data=json.dumps(_build_payload()), content_type="application/json")

    assert response.status_code == 200
    assert response.json()["report"] == "Session-auth report"


@pytest.mark.django_db
def test_ai_generate_uses_project_context(client, auth_headers, monkeypatch):
    client_obj = Client.objects.create(name="Acme Logistics", code="ACM-001", sector=Client.Sector.CONTRACTOR)
    project = Project.objects.create(
        code="PRJ-100",
        name="Logistics Hub Expansion",
        client=client_obj,
        site_location="Dubai South",
        sector=Project.Sector.WAREHOUSE,
    )
    rfq = RFQ.objects.create(
        project=project,
        received_at=date.today(),
        summary="60m clear span warehouse with integrated mezzanine and crane beams.",
        notes="Include crane runway and fireproofing allowances.",
        status=RFQ.Status.READY,
    )
    RFQFile.objects.create(
        rfq=rfq,
        file=ContentFile(b"%PDF-1.4", name="drawing-set.pdf"),
        file_type=RFQFile.FileType.PDF,
        parse_status="parsed",
    )
    BOQItem.objects.create(
        rfq=rfq,
        code="B01",
        description="Primary steel frames",
        quantity=Decimal("48"),
        unit="ea",
        weight_kg=Decimal("56000"),
        surface_area_m2=Decimal("4200"),
        finish="blast_prime",
        grade="S355",
        connection_count=1800,
    )
    BOQItem.objects.create(
        rfq=rfq,
        code="B02",
        description="Roof purlins and bracing",
        quantity=Decimal("120"),
        unit="ea",
        weight_kg=Decimal("12000"),
        surface_area_m2=Decimal("1800"),
        finish="galvanized",
        grade="S275JR",
        connection_count=900,
    )
    Estimate.objects.create(
        project=project,
        tonnage=Decimal("68.5"),
        margin_pct=Decimal("12.5"),
        grand_total=Decimal("1850000"),
    )

    captured: Dict[str, Any] = {}

    def fake_generate(prompt: str, **kwargs: Any) -> str:
        captured["prompt"] = prompt
        captured["attachments"] = kwargs.get("attachments", [])
        captured["temperature"] = kwargs.get("temperature")
        captured["response_format"] = kwargs.get("response_format")
        return "AI auto-generated report"

    monkeypatch.setattr("steelquote.estimation.views.generate_estimate", fake_generate)

    url = reverse("estimate-ai-generate")
    payload = {
        "project": project.id,
        "response_format": "text",
        "temperature": 0.25,
    }
    response = client.post(url, data=json.dumps(payload), content_type="application/json", **auth_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["report"] == "AI auto-generated report"

    prompt_text = captured["prompt"]
    assert "Logistics Hub Expansion" in prompt_text
    assert "Sector: Warehouse" in prompt_text
    assert "Surface area referenced in RFQ" in prompt_text
    assert "Structural steel weight" in prompt_text
    assert "Sample BOQ lines" in prompt_text
    assert "Additional instructions" not in prompt_text

    attachments = captured["attachments"]
    assert len(attachments) == 1
    assert attachments[0]["name"].startswith("drawing-set")
    assert "parse status" in attachments[0]["description"]

    assert captured["temperature"] == 0.25
    assert captured["response_format"] is None
