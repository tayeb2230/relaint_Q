"""Quotation serializers."""
from __future__ import annotations

from django.utils import timezone
from rest_framework import serializers

from steelquote.estimation.models import Estimate
from steelquote.estimation.serializers import EstimateSerializer

from .models import Quote, QuoteRevision, TermsTemplate


class TermsTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = TermsTemplate
        fields = ("id", "name", "language", "body_html")


class QuoteRevisionSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuoteRevision
        fields = ("id", "pdf_file", "sent_at", "recipient_emails", "change_log")


class QuoteSerializer(serializers.ModelSerializer):
    estimate = EstimateSerializer(read_only=True)
    estimate_id = serializers.PrimaryKeyRelatedField(queryset=Estimate.objects.all(), write_only=True, source="estimate")
    revisions = QuoteRevisionSerializer(many=True, read_only=True)
    terms_template = TermsTemplateSerializer(read_only=True)
    terms_template_id = serializers.PrimaryKeyRelatedField(
        queryset=TermsTemplate.objects.all(), source="terms_template", write_only=True, required=False
    )

    class Meta:
        model = Quote
        fields = (
            "id",
            "estimate",
            "estimate_id",
            "language",
            "margin_pct",
            "validity_days",
            "status",
            "last_sent_at",
            "revisions",
            "terms_template",
            "terms_template_id",
        )
        read_only_fields = ("status", "last_sent_at")


class QuoteSendSerializer(serializers.Serializer):
    recipients = serializers.ListField(child=serializers.EmailField(), allow_empty=False)
    message = serializers.CharField(allow_blank=True)


class QuotePDFResponseSerializer(serializers.Serializer):
    pdf_url = serializers.CharField()
    generated_at = serializers.DateTimeField(default=timezone.now)
