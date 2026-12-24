from django.urls import path

from . import views

app_name = "complaints-api"

urlpatterns = [
    path("complaints/", views.ComplaintListView.as_view(), name="complaints"),
    path("complaints/<uuid:pk>/", views.ComplaintDetailView.as_view(), name="complaint"),
]
