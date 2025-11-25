"""Pricing serializers."""
from __future__ import annotations

from rest_framework import serializers


class CurrentPricingSerializer(serializers.Serializer):
    description = serializers.CharField()
    base_price = serializers.DecimalField(max_digits=12, decimal_places=2)
    latest_price = serializers.DecimalField(max_digits=12, decimal_places=2)
    effective_from = serializers.DateField()
    currency = serializers.CharField()
