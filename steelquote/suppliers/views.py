"""Supplier viewsets."""
from __future__ import annotations

from steelquote.accounts.permissions import ROLE_ADMIN, ROLE_ESTIMATOR, ROLE_FINANCE, RolePermission
from steelquote.common.viewsets import AuditModelViewSet

from .models import PriceUpdate, Supplier
from .serializers import PriceUpdateSerializer, SupplierSerializer


class SupplierViewSet(AuditModelViewSet):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_FINANCE, ROLE_ESTIMATOR}
    search_fields = ("name",)


class PriceUpdateViewSet(AuditModelViewSet):
    queryset = PriceUpdate.objects.select_related("unit_cost")
    serializer_class = PriceUpdateSerializer
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_FINANCE}
    ordering_fields = ("effective_from",)
