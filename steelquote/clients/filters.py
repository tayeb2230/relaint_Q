"""Filtersets for clients."""
from __future__ import annotations

import django_filters

from .models import Client


class ClientFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(lookup_expr="icontains")
    sector = django_filters.CharFilter()

    class Meta:
        model = Client
        fields = ["name", "sector"]
