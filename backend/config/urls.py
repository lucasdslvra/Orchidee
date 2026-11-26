"""Root URL configuration: the API lives under /api/v1/."""

from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from config.health import health

api_v1_patterns = [
    path("health/", health, name="health"),
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path("", include("apps.accounts.urls")),
    path("", include("apps.people.urls")),
    path("", include("apps.projects.urls")),
    path("", include("apps.committees.urls")),
    path("", include("apps.expenses.urls")),
    path("", include("apps.documents.urls")),
    path("", include("apps.memberships.urls")),
    path("", include("apps.communication.urls")),
    path("", include("apps.notifications.urls")),
    path("", include("apps.dashboards.urls")),
    path("", include("apps.gdpr.urls")),
]

if settings.DEBUG:
    api_v1_patterns.append(
        path("docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    )

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include(api_v1_patterns)),
]
