"""Clients serializers."""
from __future__ import annotations

from rest_framework import serializers

from .models import Client, Contact


class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contact
        fields = (
            "id",
            "client",
            "first_name",
            "last_name",
            "email",
            "phone",
            "role",
            "is_primary",
        )
        read_only_fields = ("client",)


class ClientSerializer(serializers.ModelSerializer):
    contacts = ContactSerializer(many=True, read_only=True)

    class Meta:
        model = Client
        fields = (
            "id",
            "name",
            "code",
            "sector",
            "website",
            "vat_number",
            "billing_address",
            "shipping_address",
            "payment_terms",
            "contacts",
        )
