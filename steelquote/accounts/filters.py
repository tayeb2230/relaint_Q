"""Filtersets for accounts app."""
from __future__ import annotations

import django_filters

from .models import User


class UserFilter(django_filters.FilterSet):
    role = django_filters.CharFilter(field_name="roles__code")

    class Meta:
        model = User
        fields = ["role", "business_unit"]
