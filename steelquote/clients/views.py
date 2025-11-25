"""Clients viewsets."""
from __future__ import annotations

from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from steelquote.accounts.permissions import (
    ROLE_ADMIN,
    ROLE_ESTIMATOR,
    ROLE_SALES,
    RolePermission,
)
from steelquote.common.viewsets import AuditModelViewSet

from .filters import ClientFilter
from .models import Client, Contact
from .serializers import ClientSerializer, ContactSerializer


class ClientViewSet(AuditModelViewSet):
    queryset = Client.objects.all().prefetch_related("contacts")
    serializer_class = ClientSerializer
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_SALES, ROLE_ESTIMATOR}
    filterset_class = ClientFilter
    search_fields = ("name", "code")
    ordering_fields = ("name", "code", "created_at")

    @action(detail=True, methods=["post"], url_path="contacts")
    def add_contact(self, request, pk=None):
        client = self.get_object()
        serializer = ContactSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(client=client)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ContactViewSet(AuditModelViewSet):
    queryset = Contact.objects.select_related("client")
    serializer_class = ContactSerializer
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_SALES, ROLE_ESTIMATOR}
    search_fields = ("first_name", "last_name", "email")
    ordering_fields = ("first_name", "last_name", "email")
