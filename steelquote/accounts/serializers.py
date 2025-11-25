"""Serializers for accounts app."""
from __future__ import annotations

from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from .models import BusinessUnit, Role, SSOConfiguration


User = get_user_model()


class BusinessUnitSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessUnit
        fields = ("id", "name", "code")


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ("id", "name", "code")


class UserSerializer(serializers.ModelSerializer):
    roles = RoleSerializer(many=True, read_only=True)
    role_ids = serializers.PrimaryKeyRelatedField(
        queryset=Role.objects.all(), many=True, write_only=True, required=False
    )
    business_unit = BusinessUnitSerializer(read_only=True)
    business_unit_id = serializers.PrimaryKeyRelatedField(
        queryset=BusinessUnit.objects.all(), source="business_unit", write_only=True, required=False
    )

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "phone",
            "job_title",
            "is_active",
            "roles",
            "role_ids",
            "business_unit",
            "business_unit_id",
        )
        read_only_fields = ("is_active",)

    def update(self, instance, validated_data):  # type: ignore[override]
        role_ids = validated_data.pop("role_ids", None)
        user = super().update(instance, validated_data)
        if role_ids is not None:
            user.roles.set(role_ids)
        return user


class PasswordUpdateSerializer(serializers.Serializer):
    password = serializers.CharField(write_only=True, min_length=10)

    def save(self, **kwargs):  # type: ignore[override]
        user = self.context["request"].user
        user.set_password(self.validated_data["password"])
        user.save(update_fields=["password"])
        return user


class SSOConfigurationSerializer(serializers.ModelSerializer):
    class Meta:
        model = SSOConfiguration
        fields = (
            "id",
            "provider",
            "client_id",
            "metadata_url",
            "is_active",
        )
