from django.urls import path

from . import views

app_name = "notify-api"

urlpatterns = [
    path("notifications/", views.NotificationsView.as_view(), name="list"),
    path("notifications/read/", views.NotificationsReadView.as_view(), name="read"),
]
