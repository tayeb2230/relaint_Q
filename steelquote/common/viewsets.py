"""Shared DRF viewset utilities."""
from __future__ import annotations

from typing import Optional

from django.db.models import QuerySet
from rest_framework import viewsets


class BusinessUnitScopedMixin:
    """Restrict queryset to the user's business unit when available."""

    def filter_queryset(self, queryset: QuerySet):  # type: ignore[override]
        queryset = super().filter_queryset(queryset)  # type: ignore[misc]
        user = getattr(self.request, "user", None)
        if not user or not user.is_authenticated:
            return queryset.none()
        user_business_unit = getattr(user, "business_unit", None)
        model_fields = {field.name for field in queryset.model._meta.get_fields()}  # type: ignore[attr-defined]
        if user_business_unit and "business_unit" in model_fields:
            return queryset.filter(business_unit=user_business_unit)
        return queryset


class AuditModelViewSet(BusinessUnitScopedMixin, viewsets.ModelViewSet):
    """Base ModelViewSet that enforces business-unit scoping."""

    def get_queryset(self) -> QuerySet:  # type: ignore[override]
        queryset = super().get_queryset()  # type: ignore[misc]
        return self.filter_queryset(queryset)

    def perform_create(self, serializer):  # type: ignore[override]
        serializer.save(created_by=self.request.user, updated_by=self.request.user)

    def perform_update(self, serializer):  # type: ignore[override]
        serializer.save(updated_by=self.request.user)
