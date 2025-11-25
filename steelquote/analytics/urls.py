from __future__ import annotations

from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import KPIView, WinLossViewSet

router = DefaultRouter()
router.register("analytics/winloss", WinLossViewSet, basename="winloss")

urlpatterns = router.urls + [
    path("analytics/kpis/", KPIView.as_view(), name="analytics-kpis"),
]
