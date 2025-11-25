"""Filter sets for estimation."""
from __future__ import annotations

import django_filters

from .models import Estimate


class EstimateFilter(django_filters.FilterSet):
    project = django_filters.NumberFilter(field_name="project_id")
    status = django_filters.CharFilter()

    class Meta:
        model = Estimate
        fields = ["project", "status"]
