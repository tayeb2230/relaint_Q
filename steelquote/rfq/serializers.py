"""RFQ serializers."""
from __future__ import annotations

from rest_framework import serializers

from steelquote.clients.models import Client
from steelquote.clients.serializers import ClientSerializer

from .models import BOQItem, Drawing, Project, RFQ, RFQFile


class ProjectSerializer(serializers.ModelSerializer):
    client = ClientSerializer(read_only=True)
    client_id = serializers.PrimaryKeyRelatedField(queryset=Client.objects.all(), source="client", write_only=True)

    class Meta:
        model = Project
        fields = (
            "id",
            "code",
            "name",
            "client",
            "client_id",
            "site_location",
            "sector",
            "status",
            "currency",
        )


class RFQFileSerializer(serializers.ModelSerializer):
    class Meta:
        model = RFQFile
        fields = (
            "id",
            "file",
            "file_type",
            "pages",
            "parsed_text",
            "parsed_at",
            "parse_status",
        )
        read_only_fields = ("parsed_text", "parsed_at", "parse_status")


class DrawingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Drawing
        fields = ("id", "discipline", "revision", "metadata")


class BOQItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = BOQItem
        fields = (
            "id",
            "code",
            "description",
            "quantity",
            "unit",
            "weight_kg",
            "surface_area_m2",
            "grade",
            "finish",
            "connection_count",
        )


class RFQSerializer(serializers.ModelSerializer):
    project = ProjectSerializer(read_only=True)
    project_id = serializers.PrimaryKeyRelatedField(
        queryset=Project.objects.all(), source="project", write_only=True
    )
    files = RFQFileSerializer(many=True, read_only=True)
    drawings = DrawingSerializer(many=True, read_only=True)
    boq_items = BOQItemSerializer(many=True, read_only=True)

    class Meta:
        model = RFQ
        fields = (
            "id",
            "project",
            "project_id",
            "received_at",
            "due_date",
            "source",
            "notes",
            "status",
            "summary",
            "checklist",
            "files",
            "drawings",
            "boq_items",
        )
