from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

handler404 = "core.api.errors.not_found"
handler500 = "core.api.errors.server_error"

urlpatterns = [
    path("admin/", admin.site.urls),
    # API (consumed by Flutter)
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="api-docs"),
    path("api/", include("core.api.urls")),
    path("api/registration/", include("registration.api.urls")),
    path("api/auth/", include("accounts.api.urls")),
    path("api/", include("los.api.urls")),
    path("api/", include("market.api.urls")),
    path("api/", include("agreements.api.urls")),
    path("api/", include("payment_accounts.api.urls")),
    path("api/", include("money.api.urls")),
    path("api/", include("loans.api.urls")),
    path("api/", include("notify.api.urls")),
    path("api/", include("reports.api.urls")),
    path("api/", include("complaints.api.urls")),
    # Web (Django templates)
    path("portal/", include("portal.urls")),
    path("", include("core.urls")),
]
