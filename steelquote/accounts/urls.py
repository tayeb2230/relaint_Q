from __future__ import annotations

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    BusinessUnitViewSet,
    JWTTokenObtainPairView,
    JWTTokenRefreshView,
    RoleViewSet,
    SSOConfigurationViewSet,
    UserViewSet,
)

router = DefaultRouter()
router.register("users", UserViewSet, basename="user")
router.register("roles", RoleViewSet, basename="role")
router.register("business-units", BusinessUnitViewSet, basename="business-unit")
router.register("sso", SSOConfigurationViewSet, basename="sso-configuration")

urlpatterns = [
    path("token/", JWTTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", JWTTokenRefreshView.as_view(), name="token_refresh"),
    path("", include(router.urls)),
]
