"""Suppliers serializers."""
from __future__ import annotations

from rest_framework import serializers

from .models import PriceUpdate, Supplier


class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = ("id", "name", "email", "phone")


class PriceUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = PriceUpdate
        fields = (
            "id",
            "unit_cost",
            "new_price",
            "effective_from",
            "source_document",
        )
