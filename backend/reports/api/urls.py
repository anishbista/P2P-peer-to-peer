from django.urls import path

from . import views

app_name = "reports-api"

urlpatterns = [
    path("platform-figures/", views.PlatformFiguresView.as_view(), name="figures"),
]
