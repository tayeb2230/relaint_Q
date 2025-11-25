"""ViewSets for accounts."""
from __future__ import annotations

from django.contrib.auth import get_user_model
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from steelquote.common.viewsets import AuditModelViewSet

from .filters import UserFilter
from .models import BusinessUnit, Role, SSOConfiguration
from .permissions import ROLE_ADMIN, RolePermission
from .serializers import (
    BusinessUnitSerializer,
    PasswordUpdateSerializer,
    RoleSerializer,
    SSOConfigurationSerializer,
    UserSerializer,
)

User = get_user_model()


class UserViewSet(AuditModelViewSet):
    queryset = User.objects.all().select_related("business_unit")
    serializer_class = UserSerializer
    required_roles = {ROLE_ADMIN}
    filterset_class = UserFilter
    permission_classes = [RolePermission]

    @action(methods=["get"], detail=False)
    def me(self, request):
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)

    @action(methods=["post"], detail=False)
    def set_password(self, request):
        serializer = PasswordUpdateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


class RoleViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN}


class BusinessUnitViewSet(AuditModelViewSet):
    queryset = BusinessUnit.objects.all()
    serializer_class = BusinessUnitSerializer
    required_roles = {ROLE_ADMIN}
    permission_classes = [RolePermission]


class SSOConfigurationViewSet(AuditModelViewSet):
    queryset = SSOConfiguration.objects.all()
    serializer_class = SSOConfigurationSerializer
    required_roles = {ROLE_ADMIN}
    permission_classes = [RolePermission]


class JWTTokenObtainPairView(TokenObtainPairView):
    permission_classes = [AllowAny]


class JWTTokenRefreshView(TokenRefreshView):
    permission_classes = [AllowAny]
