from __future__ import annotations

from rest_framework.routers import DefaultRouter

from .views import QuoteRevisionViewSet, QuoteViewSet, TermsTemplateViewSet

router = DefaultRouter()
router.register("quotes", QuoteViewSet, basename="quote")
router.register("quote-revisions", QuoteRevisionViewSet, basename="quote-revision")
router.register("terms-templates", TermsTemplateViewSet, basename="terms-template")

urlpatterns = router.urls
