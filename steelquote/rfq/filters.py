"""Filters for RFQ."""
from __future__ import annotations

import django_filters

from .models import Project, RFQ


class ProjectFilter(django_filters.FilterSet):
    code = django_filters.CharFilter(lookup_expr="icontains")
    status = django_filters.CharFilter()
    client = django_filters.NumberFilter(field_name="client_id")

    class Meta:
        model = Project
        fields = ["code", "status", "client"]


class RFQFilter(django_filters.FilterSet):
    project = django_filters.NumberFilter(field_name="project_id")
    status = django_filters.CharFilter()
    due_before = django_filters.DateFilter(field_name="due_date", lookup_expr="lte")

    class Meta:
        model = RFQ
        fields = ["project", "status", "due_before"]
