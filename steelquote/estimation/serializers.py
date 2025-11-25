"""Serialization for estimation domain."""
from __future__ import annotations

from decimal import Decimal

from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from steelquote.rfq.models import Project
from steelquote.rfq.serializers import ProjectSerializer

from .models import Estimate, EstimateItem, RateSchedule, Risk, Rule, SimilarJob, UnitCost
from .services.calc import EstimationInput, EstimationResult, calculate_estimate
from .services.rules import load_active_rules


class UnitCostSerializer(serializers.ModelSerializer):
    class Meta:
        model = UnitCost
        fields = (
            "id",
            "description",
            "supplier",
            "price",
            "currency",
            "validity_from",
            "validity_to",
        )


class RateScheduleSerializer(serializers.ModelSerializer):
    class Meta:
        model = RateSchedule
        fields = (
            "id",
            "labor_shop_rate",
            "labor_site_rate",
            "crane_class_rate_per_hour",
            "truck_rate_per_km",
            "updated_at_external",
        )


class RuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Rule
        fields = ("id", "key", "value", "effective_date", "notes")


class RiskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Risk
        fields = ("id", "description", "likelihood", "impact", "contingency_pct")


class EstimateItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = EstimateItem
        fields = (
            "id",
            "estimate",
            "category",
            "description",
            "quantity",
            "unit",
            "unit_cost",
            "total_cost",
            "metadata",
        )
        read_only_fields = ("estimate",)


class EstimateSerializer(serializers.ModelSerializer):
    project = ProjectSerializer(read_only=True)
    project_id = serializers.PrimaryKeyRelatedField(queryset=Project.objects.all(), source="project", write_only=True)
    items = EstimateItemSerializer(many=True, read_only=True)

    class Meta:
        model = Estimate
        fields = (
            "id",
            "project",
            "project_id",
            "version",
            "status",
            "prepared_by",
            "approved_by",
            "tonnage",
            "direct_cost",
            "contingency",
            "overheads",
            "margin_pct",
            "sell_price",
            "vat_5pct",
            "grand_total",
            "notes",
            "items",
        )
        read_only_fields = (
            "direct_cost",
            "contingency",
            "overheads",
            "sell_price",
            "vat_5pct",
            "grand_total",
        )


class EstimatePricePreviewSerializer(serializers.Serializer):
    items = EstimateItemSerializer(many=True)
    margin_pct = serializers.DecimalField(max_digits=5, decimal_places=2)
    overhead_pct = serializers.DecimalField(max_digits=5, decimal_places=2)
    contingency_pct = serializers.DecimalField(max_digits=5, decimal_places=2)

    def validate(self, attrs):  # type: ignore[override]
        if not attrs.get("items"):
            raise serializers.ValidationError("At least one estimate item is required")
        return attrs

    def create(self, validated_data):  # type: ignore[override]
        project = self.context["estimate"].project
        rules = load_active_rules()
        rate = RateSchedule.objects.order_by("-updated_at").first()
        if rate is None:
            raise serializers.ValidationError(_("Rate schedule not configured"))
        input_data = EstimationInput.from_serialized(
            validated_data["items"],
            margin_pct=validated_data["margin_pct"],
            overhead_pct=validated_data["overhead_pct"],
            contingency_pct=validated_data["contingency_pct"],
            project=project,
            rules=rules,
            rate=rate,
        )
        result = calculate_estimate(input_data)
        return EstimationResultSerializer(result).data


class EstimationResultSerializer(serializers.Serializer):
    subtotal = serializers.DecimalField(max_digits=15, decimal_places=2)
    contingency = serializers.DecimalField(max_digits=15, decimal_places=2)
    overheads = serializers.DecimalField(max_digits=15, decimal_places=2)
    margin = serializers.DecimalField(max_digits=15, decimal_places=2)
    vat = serializers.DecimalField(max_digits=15, decimal_places=2)
    grand_total = serializers.DecimalField(max_digits=15, decimal_places=2)
    items = EstimateItemSerializer(many=True)


class SimilarJobSerializer(serializers.ModelSerializer):
    class Meta:
        model = SimilarJob
        fields = (
            "id",
            "summary",
            "sector",
            "tonnage",
            "finishes",
            "shop_hours",
            "site_hours",
            "final_cost",
            "embedding",
        )


class GPTEstimateAttachmentSerializer(serializers.Serializer):
    name = serializers.CharField()
    description = serializers.CharField(required=False, allow_blank=True)


class GPTEstimateRequestSerializer(serializers.Serializer):
    project = serializers.PrimaryKeyRelatedField(queryset=Project.objects.all(), required=False, allow_null=True)
    project_name = serializers.CharField(required=False)
    scope = serializers.CharField(required=False, allow_blank=True)
    area = serializers.FloatField(required=False, min_value=0)
    instructions = serializers.CharField(required=False, allow_blank=True)
    response_format = serializers.ChoiceField(choices=[("text", "text"), ("json", "json")], required=False)
    attachments = GPTEstimateAttachmentSerializer(many=True, required=False)
    temperature = serializers.FloatField(required=False, min_value=0, max_value=2)

    def validate(self, attrs):  # type: ignore[override]
        project = attrs.get("project")
        project_name = attrs.get("project_name")
        scope = attrs.get("scope")

        if project is None and not project_name:
            raise serializers.ValidationError("Either project_id or project_name must be provided.")

        if project is None and not scope:
            raise serializers.ValidationError("Scope is required when project context is not supplied.")

        if "attachments" not in attrs or attrs.get("attachments") is None:
            attrs["attachments"] = []

        if "area" not in attrs or attrs.get("area") is None:
            attrs["area"] = 0.0

        if "response_format" not in attrs or attrs.get("response_format") is None:
            attrs["response_format"] = "text"

        if "temperature" not in attrs or attrs.get("temperature") is None:
            attrs["temperature"] = 0.2

        return attrs
