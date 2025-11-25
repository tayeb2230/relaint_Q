from __future__ import annotations

from rest_framework.routers import DefaultRouter

from .views import PriceUpdateViewSet, SupplierViewSet

router = DefaultRouter()
router.register("suppliers", SupplierViewSet, basename="supplier")
router.register("price-updates", PriceUpdateViewSet, basename="price-update")

urlpatterns = router.urls
