"""Root URL configuration for the SteelQuote API."""
from __future__ import annotations

from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/swagger/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path(
        "api/docs/redoc/",
        SpectacularRedocView.as_view(url_name="schema"),
        name="redoc",
    ),
    path("", include("steelquote.ui.urls")),
    path("api/auth/", include("steelquote.accounts.urls")),
    path("api/", include("steelquote.clients.urls")),
    path("api/", include("steelquote.rfq.urls")),
    path("api/", include("steelquote.estimation.urls")),
    path("api/", include("steelquote.suppliers.urls")),
    path("api/", include("steelquote.quotations.urls")),
    path("api/", include("steelquote.documents.urls")),
    path("api/", include("steelquote.analytics.urls")),
    path("api/", include("steelquote.pricing.urls")),
]

# Serve static and media files in development
from django.conf import settings
if settings.DEBUG:
    from django.contrib.staticfiles.urls import staticfiles_urlpatterns
    from django.conf.urls.static import static
    urlpatterns += staticfiles_urlpatterns()
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
