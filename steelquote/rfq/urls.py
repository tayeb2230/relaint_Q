from __future__ import annotations

from rest_framework.routers import DefaultRouter

from .views import BOQItemViewSet, ProjectViewSet, RFQFileViewSet, RFQViewSet

router = DefaultRouter()
router.register("projects", ProjectViewSet, basename="project")
router.register("rfqs", RFQViewSet, basename="rfq")
router.register("rfq-files", RFQFileViewSet, basename="rfq-file")
router.register("boq-items", BOQItemViewSet, basename="boq-item")

urlpatterns = router.urls
