from django.urls import path

from . import views

urlpatterns = [
    path("health/", views.health, name="api-health"),
    path("settings/", views.platform_settings, name="api-settings"),
]
