"""Pricing endpoints."""
from __future__ import annotations

from rest_framework.response import Response
from rest_framework.views import APIView

from steelquote.accounts.permissions import ROLE_ADMIN, ROLE_ESTIMATOR, ROLE_FINANCE, RolePermission
from steelquote.estimation.models import UnitCost
from steelquote.suppliers.models import PriceUpdate

from .serializers import CurrentPricingSerializer


class CurrentPricingView(APIView):
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_ESTIMATOR, ROLE_FINANCE}

    def get(self, request):  # type: ignore[override]
        entries = []
        for unit_cost in UnitCost.objects.all():
            latest_update = (
                PriceUpdate.objects.filter(unit_cost=unit_cost).order_by("-effective_from").first()
            )
            entries.append(
                {
                    "description": unit_cost.description,
                    "base_price": unit_cost.price,
                    "latest_price": latest_update.new_price if latest_update else unit_cost.price,
                    "effective_from": latest_update.effective_from if latest_update else unit_cost.validity_from,
                    "currency": unit_cost.currency,
                }
            )
        serializer = CurrentPricingSerializer(entries, many=True)
        return Response(serializer.data)
