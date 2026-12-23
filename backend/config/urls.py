from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    # API (consumed by Flutter)
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="api-docs"),
    path("api/", include("core.api.urls")),
    path("api/registration/", include("registration.api.urls")),
    path("api/auth/", include("accounts.api.urls")),
    # Web (Django templates)
    path("portal/", include("portal.urls")),
    path("", include("core.urls")),
]
