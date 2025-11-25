from __future__ import annotations

from django.urls import path

from .views import CurrentPricingView

urlpatterns = [
    path("pricing/current/", CurrentPricingView.as_view(), name="current-pricing"),
]
