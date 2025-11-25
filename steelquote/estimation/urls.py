from __future__ import annotations

from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    EstimateItemViewSet,
    EstimateViewSet,
    ReliantEstimateAPIView,
    RateScheduleViewSet,
    RiskViewSet,
    RuleViewSet,
    SimilarJobViewSet,
    UnitCostViewSet,
)

router = DefaultRouter()
router.register("estimates", EstimateViewSet, basename="estimate")
router.register("estimate-items", EstimateItemViewSet, basename="estimate-item")
router.register("unit-costs", UnitCostViewSet, basename="unit-cost")
router.register("rates", RateScheduleViewSet, basename="rate-schedule")
router.register("rules", RuleViewSet, basename="rule")
router.register("risks", RiskViewSet, basename="risk")
router.register("similar-jobs", SimilarJobViewSet, basename="similar-job")

urlpatterns = router.urls + [
    path("estimates/ai/generate/", ReliantEstimateAPIView.as_view(), name="estimate-ai-generate"),
]
