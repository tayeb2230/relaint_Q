from __future__ import annotations

import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_schema_endpoint(client):
    url = reverse("schema")
    response = client.get(url)
    assert response.status_code == 200
    assert "SteelQuote API" in response.json()["info"]["title"]
