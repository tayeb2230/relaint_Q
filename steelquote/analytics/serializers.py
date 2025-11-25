"""Analytics serializers."""
from __future__ import annotations

from rest_framework import serializers

from .models import WinLossRecord


class WinLossSerializer(serializers.ModelSerializer):
    class Meta:
        model = WinLossRecord
        fields = ("id", "project", "status", "reason", "margin_pct")


class KPIResponseSerializer(serializers.Serializer):
    quote_turnaround_days = serializers.FloatField()
    win_rate = serializers.FloatField()
    margin_accuracy = serializers.FloatField()
    margin_by_job_type = serializers.DictField(child=serializers.FloatField())
